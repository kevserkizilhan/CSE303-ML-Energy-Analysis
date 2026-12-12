"""
CSE303 Algorithm Analysis - Course Project
Experimental analysis of time, memory, energy and classification performance
of Logistic Regression, K-Nearest Neighbors and Random Forest.

Dataset : OpenML "electricity" (data_id=151), binary classification (UP / DOWN)
Run     : python main.py            (full experiment: 3 models x 3 sizes x 5 repeats = 45 runs)
          python main.py --test     (quick pipeline check on synthetic data, NOT for the report)
Outputs : results/results.csv, results/summary.csv, results/system_info.json,
          results/dataset_info.json, figures/*.png, energy_logs/emissions.csv
"""

import argparse
import gc
import json
import math
import os
import platform
import sys
import threading
import time
import warnings
from datetime import datetime

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import psutil
import sklearn
from sklearn.datasets import fetch_openml, make_classification
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score
from sklearn.model_selection import train_test_split
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

try:
    import codecarbon
    from codecarbon import OfflineEmissionsTracker
    HAS_CODECARBON = True
except ImportError:
    HAS_CODECARBON = False

warnings.filterwarnings("ignore", category=FutureWarning)

# ----------------------------------------------------------------------------
# Experiment configuration
# ----------------------------------------------------------------------------
SEED = 42
TEST_SIZE = 0.20
FRACTIONS = [0.25, 0.50, 1.00]
REPEATS = 5
ENERGY_WINDOW_S = 10.0     # each energy measurement window lasts at least this long
COUNTRY_ISO = "TUR"        # used by CodeCarbon only for the carbon-intensity estimate
OPENML_ID = 151            # electricity

RESULTS_DIR, FIG_DIR, ENERGY_DIR, DATA_DIR = "results", "figures", "energy_logs", "data"


def make_models(seed):
    """Same preprocessing (median imputation + standardisation) for every model.
    n_jobs=1 for every estimator (one scikit-learn worker); BLAS threads are not restricted."""
    return {
        "Logistic Regression": make_pipeline(
            SimpleImputer(strategy="median"), StandardScaler(),
            LogisticRegression(solver="lbfgs", max_iter=1000, random_state=seed)),
        "KNN": make_pipeline(
            SimpleImputer(strategy="median"), StandardScaler(),
            KNeighborsClassifier(n_neighbors=5, algorithm="kd_tree", n_jobs=1)),
        "Random Forest": make_pipeline(
            SimpleImputer(strategy="median"), StandardScaler(),
            RandomForestClassifier(n_estimators=100, random_state=seed, n_jobs=1)),
    }


# ----------------------------------------------------------------------------
# Data
# ----------------------------------------------------------------------------
def load_data(test_mode):
    if test_mode:
        X, y = make_classification(n_samples=6000, n_features=8, random_state=SEED)
        X = pd.DataFrame(X, columns=[f"f{i}" for i in range(8)])
        return X, pd.Series(np.where(y == 1, "UP", "DOWN"), name="class"), "synthetic (test mode)"
    os.makedirs(DATA_DIR, exist_ok=True)
    ds = fetch_openml(data_id=OPENML_ID, as_frame=True, data_home=DATA_DIR, parser="liac-arff")
    X = ds.data.copy()
    for col in X.columns:                     # nominal 'day' column -> integer code
        if not pd.api.types.is_numeric_dtype(X[col]):
            X[col] = X[col].astype(str).astype(float) if X[col].astype(str).str.isnumeric().all() \
                else X[col].astype("category").cat.codes
    return X.astype(float), ds.target.astype(str), f"OpenML electricity (data_id={OPENML_ID})"


# ----------------------------------------------------------------------------
# Measurement helpers
# ----------------------------------------------------------------------------
class PeakRSS:
    """Samples the process resident memory (RSS) in a background thread."""

    def __init__(self, interval=0.002):
        self.proc, self.interval = psutil.Process(os.getpid()), interval

    def __enter__(self):
        gc.collect()
        self.baseline = self.peak = self.proc.memory_info().rss
        self._stop = threading.Event()
        self._t = threading.Thread(target=self._run, daemon=True)
        self._t.start()
        return self

    def _run(self):
        while not self._stop.is_set():
            self.peak = max(self.peak, self.proc.memory_info().rss)
            time.sleep(self.interval)

    def __exit__(self, *exc):
        self._stop.set()
        self._t.join()
        self.peak = max(self.peak, self.proc.memory_info().rss)
        self.peak_mb = self.peak / 2**20
        self.increase_mb = (self.peak - self.baseline) / 2**20


def measure_energy(fn, single_time, label):
    """Runs fn() repeatedly inside one CodeCarbon window of >= ENERGY_WINDOW_S seconds
    and returns the estimated energy per single call (Joules) plus the repeat count.
    CodeCarbon gives a software *estimate*, not a physical power-meter measurement."""
    k = max(1, math.ceil(ENERGY_WINDOW_S / max(single_time, 1e-6)))
    if not HAS_CODECARBON:
        for _ in range(k):
            fn()
        return dict(energy_j=np.nan, cpu_energy_j=np.nan, ram_energy_j=np.nan,
                    gpu_energy_j=np.nan, energy_batch_n=k)
    tracker = OfflineEmissionsTracker(
        country_iso_code=COUNTRY_ISO, project_name=label, output_dir=ENERGY_DIR,
        measure_power_secs=1, log_level="error", save_to_file=True)
    tracker.start()
    for _ in range(k):
        fn()
    tracker.stop()
    d = tracker.final_emissions_data
    kwh_to_j = 3.6e6
    # Reported energy = CPU + RAM. The experiments never use the GPU, so CodeCarbon's GPU
    # term (idle GPU of the machine) is stored separately and NOT added to the total.
    cpu, ram = d.cpu_energy * kwh_to_j / k, d.ram_energy * kwh_to_j / k
    return dict(energy_j=cpu + ram, cpu_energy_j=cpu, ram_energy_j=ram,
                gpu_energy_j=getattr(d, "gpu_energy", 0.0) * kwh_to_j / k, energy_batch_n=k)


# ----------------------------------------------------------------------------
# One experiment = one model, one training-set fraction, one repetition
# ----------------------------------------------------------------------------
def run_one(name, model, X_tr, y_tr, X_te, y_te, frac, rep):
    # --- training: time + peak RAM of a single fit ------------------------
    with PeakRSS() as mem_tr:
        t0 = time.perf_counter()
        model.fit(X_tr, y_tr)
        train_time = time.perf_counter() - t0
    # --- training energy: batched re-fits on the same data ----------------
    e_tr = measure_energy(lambda: model.fit(X_tr, y_tr), train_time,
                          f"train|{name}|{frac}|{rep}")

    # --- inference: time + peak RAM of a single predict on the test set ----
    with PeakRSS() as mem_in:
        t0 = time.perf_counter()
        y_pred = model.predict(X_te)
        infer_time = time.perf_counter() - t0
    e_in = measure_energy(lambda: model.predict(X_te), infer_time,
                          f"infer|{name}|{frac}|{rep}")

    return {
        "model": name, "train_fraction": frac, "repeat": rep, "n_train": len(X_tr),
        "n_test": len(X_te),
        "train_time_s": train_time, "inference_time_s": infer_time,
        "train_peak_ram_mb": mem_tr.peak_mb, "train_ram_increase_mb": mem_tr.increase_mb,
        "inference_peak_ram_mb": mem_in.peak_mb, "inference_ram_increase_mb": mem_in.increase_mb,
        "train_energy_j": e_tr["energy_j"], "train_cpu_energy_j": e_tr["cpu_energy_j"],
        "train_ram_energy_j": e_tr["ram_energy_j"],
        "train_gpu_energy_excluded_j": e_tr["gpu_energy_j"], "train_energy_batch_n": e_tr["energy_batch_n"],
        "inference_energy_j": e_in["energy_j"], "inference_cpu_energy_j": e_in["cpu_energy_j"],
        "inference_ram_energy_j": e_in["ram_energy_j"],
        "inference_gpu_energy_excluded_j": e_in["gpu_energy_j"], "inference_energy_batch_n": e_in["energy_batch_n"],
        "accuracy": accuracy_score(y_te, y_pred),
        "precision": precision_score(y_te, y_pred, average="macro", zero_division=0),
        "recall": recall_score(y_te, y_pred, average="macro", zero_division=0),
        "f1": f1_score(y_te, y_pred, average="macro", zero_division=0),
    }


# ----------------------------------------------------------------------------
# System / dataset information
# ----------------------------------------------------------------------------
def system_info():
    cpu = platform.processor()
    if platform.system() == "Windows":
        try:
            import winreg
            key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                                 r"HARDWARE\DESCRIPTION\System\CentralProcessor\0")
            cpu = winreg.QueryValueEx(key, "ProcessorNameString")[0].strip()
        except OSError:
            pass
    elif os.path.exists("/proc/cpuinfo"):
        for line in open("/proc/cpuinfo"):
            if line.startswith("model name"):
                cpu = line.split(":", 1)[1].strip()
                break
    return {
        "date": datetime.now().isoformat(timespec="seconds"),
        "os": f"{platform.system()} {platform.release()} ({platform.version()})",
        "cpu": cpu, "physical_cores": psutil.cpu_count(logical=False),
        "logical_cores": psutil.cpu_count(logical=True),
        "ram_gb": round(psutil.virtual_memory().total / 2**30, 2),
        "gpu": "not used (CPU-only experiments)",
        "python": sys.version.split()[0], "scikit-learn": sklearn.__version__,
        "numpy": np.__version__, "pandas": pd.__version__,
        "matplotlib": matplotlib.__version__, "psutil": psutil.__version__,
        "codecarbon": codecarbon.__version__ if HAS_CODECARBON else "NOT INSTALLED",
        "seed": SEED, "test_size": TEST_SIZE, "fractions": FRACTIONS, "repeats": REPEATS,
        "energy_window_s": ENERGY_WINDOW_S, "n_jobs": 1,
    }


# ----------------------------------------------------------------------------
# Summary and figures
# ----------------------------------------------------------------------------
METRICS = ["n_train", "train_time_s", "inference_time_s", "train_peak_ram_mb",
           "train_ram_increase_mb", "inference_peak_ram_mb", "inference_ram_increase_mb",
           "train_energy_j", "inference_energy_j", "accuracy", "precision", "recall", "f1",
           "total_time_s", "total_energy_j", "max_ram_increase_mb"]
MODEL_ORDER = ["Logistic Regression", "KNN", "Random Forest"]
STYLE = {"Logistic Regression": ("tab:blue", "o"), "KNN": ("tab:orange", "s"),
         "Random Forest": ("tab:green", "^")}


def summarise(df):
    df = df.copy()   # per-run totals, so that their std comes from the individual runs
    df["total_time_s"] = df["train_time_s"] + df["inference_time_s"]
    df["total_energy_j"] = df["train_energy_j"] + df["inference_energy_j"]
    df["max_ram_increase_mb"] = df[["train_ram_increase_mb", "inference_ram_increase_mb"]].max(axis=1)
    g = df.groupby(["model", "train_fraction"])[METRICS]
    s = g.mean().add_suffix("_mean").join(g.std(ddof=1).add_suffix("_std")).reset_index()
    s["n_runs"] = g.size().values
    s["model"] = pd.Categorical(s["model"], MODEL_ORDER, ordered=True)
    return s.sort_values(["model", "train_fraction"]).reset_index(drop=True)


def _lines(ax, s, col, ylabel, title, logy=False):
    for m in MODEL_ORDER:
        d = s[s["model"] == m]
        c, mk = STYLE[m]
        ax.errorbar(d["n_train_mean"], d[f"{col}_mean"], yerr=d[f"{col}_std"], color=c,
                    marker=mk, markersize=4, capsize=3, linewidth=1.2, label=m)
    ax.set_xlabel("Training set size (samples)")
    ax.set_ylabel(ylabel)
    ax.set_title(title)
    if logy:
        ax.set_yscale("log")
    ax.grid(alpha=0.3)


def make_figures(s):
    """Figures are sized for one IEEE column (3.5 in wide); panels are stacked vertically."""
    os.makedirs(FIG_DIR, exist_ok=True)
    plt.rcParams.update({"font.size": 7, "axes.titlesize": 7.5, "axes.labelsize": 7,
                         "legend.fontsize": 6.5, "xtick.labelsize": 6.5, "ytick.labelsize": 6.5})
    note = f"Mean of {REPEATS} runs; error bars = \u00b11 standard deviation"

    def save(fig, axes, name, title, extra=""):
        handles, labels = axes[0].get_legend_handles_labels()
        fig.suptitle(title, fontsize=8, fontweight="bold")
        h = fig.get_size_inches()[1]
        fig.legend(handles, labels, loc="upper center", ncol=3, frameon=False,
                   bbox_to_anchor=(0.5, 1 - 0.22 / h))
        fig.text(0.5, 0.004, note + extra, ha="center", fontsize=6, style="italic")
        fig.tight_layout(rect=(0, 0.12 / h, 1, 1 - 0.45 / h))
        fig.savefig(os.path.join(FIG_DIR, name), dpi=300)
        plt.close(fig)

    fig, ax = plt.subplots(2, 1, figsize=(3.5, 3.9))
    _lines(ax[0], s, "train_time_s", "Training time (s, log)", "(a) Training (fit)", True)
    _lines(ax[1], s, "inference_time_s", "Inference time (s, log)",
           "(b) Inference (predict on the full test set)", True)
    save(fig, ax, "fig1_dataset_size_vs_time.png", "Dataset Size vs Training and Inference Time")

    fig, ax = plt.subplots(2, 1, figsize=(3.5, 3.9))
    _lines(ax[0], s, "train_ram_increase_mb", "Peak RAM increase (MB)", "(a) Training")
    _lines(ax[1], s, "inference_ram_increase_mb", "Peak RAM increase (MB)", "(b) Inference")
    save(fig, ax, "fig2_dataset_size_vs_peak_ram.png", "Dataset Size vs Peak RAM Usage")

    fig, ax = plt.subplots(2, 1, figsize=(3.5, 3.9))
    _lines(ax[0], s, "train_energy_j", "Energy per fit (J, log)", "(a) Training", True)
    _lines(ax[1], s, "inference_energy_j", "Energy per test-set prediction (J, log)",
           "(b) Inference", True)
    save(fig, ax, "fig3_dataset_size_vs_energy.png",
         "Dataset Size vs Energy Consumption (CodeCarbon estimate)")

    fig, ax = plt.subplots(2, 2, figsize=(3.5, 3.6))
    for a, (col, lab) in zip(ax.ravel(), [("accuracy", "(a) Accuracy"), ("precision", "(b) Precision"),
                                          ("recall", "(c) Recall"), ("f1", "(d) F1-score")]):
        _lines(a, s, col, "Score (0-1)", lab)
        a.set_xlabel("Training samples")
        a.tick_params(axis="x", labelrotation=30)
    save(fig, ax.ravel(), "fig4_dataset_size_vs_performance.png",
         "Dataset Size vs Classification Performance (macro avg.)")

    fig, ax = plt.subplots(3, 1, figsize=(3.5, 5.2))
    for a, (xc, xl, logx) in zip(ax, [("total_energy_j", "(a) Total estimated energy, train + inference (J, log)", True),
                                      ("total_time_s", "(b) Total time, train + inference (s, log)", True),
                                      ("max_ram_increase_mb", "(c) Peak RAM increase, max of train/inference (MB)", False)]):
        for m in MODEL_ORDER:
            d = s[s["model"] == m]
            c, mk = STYLE[m]
            a.errorbar(d[f"{xc}_mean"], d["f1_mean"], xerr=d[f"{xc}_std"], yerr=d["f1_std"],
                       color=c, marker=mk, markersize=4, capsize=2, linewidth=1, linestyle="--", label=m)
            for _, r in d.iterrows():
                a.annotate(f"{int(r['train_fraction'] * 100)}%", (r[f"{xc}_mean"], r["f1_mean"]),
                           textcoords="offset points", xytext=(4, -8), fontsize=5.5)
        if logx:
            a.set_xscale("log")
        a.set_xlabel(xl)
        a.set_ylabel("F1-score (0-1)")
        a.grid(alpha=0.3)
    save(fig, ax, "fig5_performance_vs_cost_tradeoff.png",
         "Performance vs Computational Cost Trade-off",
         extra="; point labels = % of training data")


# ----------------------------------------------------------------------------
def main():
    global REPEATS, ENERGY_WINDOW_S, RESULTS_DIR, FIG_DIR, ENERGY_DIR
    ap = argparse.ArgumentParser()
    ap.add_argument("--test", action="store_true",
                    help="quick pipeline check on synthetic data (results NOT for the report)")
    ap.add_argument("--reanalyze", action="store_true",
                    help="rebuild summary.csv and figures from an existing results/results.csv")
    args = ap.parse_args()
    if args.reanalyze:
        df = pd.read_csv(os.path.join(RESULTS_DIR, "results.csv"))
        for ph in ("train", "inference"):   # total = CPU + RAM (GPU unused, see measure_energy)
            df[f"{ph}_energy_j"] = df[f"{ph}_cpu_energy_j"] + df[f"{ph}_ram_energy_j"]
        df.to_csv(os.path.join(RESULTS_DIR, "results.csv"), index=False)
        s = summarise(df)
        s.to_csv(os.path.join(RESULTS_DIR, "summary.csv"), index=False)
        make_figures(s)
        print("summary.csv and figures rebuilt from results.csv")
        return
    if args.test:
        REPEATS, ENERGY_WINDOW_S = 2, 1.0
        RESULTS_DIR, FIG_DIR, ENERGY_DIR = "test_output/results", "test_output/figures", "test_output/energy_logs"
    for d in (RESULTS_DIR, FIG_DIR, ENERGY_DIR):
        os.makedirs(d, exist_ok=True)
    if not HAS_CODECARBON:
        print("WARNING: codecarbon is not installed -> energy columns will be NaN. "
              "Run: pip install -r requirements.txt")

    info = system_info()
    print(json.dumps(info, indent=2))
    with open(os.path.join(RESULTS_DIR, "system_info.json"), "w") as f:
        json.dump(info, f, indent=2)

    X, y, source = load_data(args.test)
    # Fixed stratified 80/20 split. The test set is never used for fitting anything
    # (imputer/scaler are inside the pipeline and fitted on the training subset only).
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=TEST_SIZE, stratify=y, random_state=SEED)
    ds_info = {
        "source": source, "n_samples": int(len(X)), "n_features": int(X.shape[1]),
        "feature_names": list(map(str, X.columns)), "target": "class",
        "classes": {str(k): int(v) for k, v in y.value_counts().items()},
        "missing_values": int(X.isna().sum().sum()),
        "n_train_full": int(len(X_train)), "n_test": int(len(X_test)),
    }
    print(json.dumps(ds_info, indent=2))
    with open(os.path.join(RESULTS_DIR, "dataset_info.json"), "w") as f:
        json.dump(ds_info, f, indent=2)

    # Warm-up (imports, caches) so that the first measured run is not penalised.
    for m in make_models(SEED).values():
        m.fit(X_train.iloc[:500], y_train.iloc[:500]).predict(X_test.iloc[:100])

    rows, total, done = [], len(FRACTIONS) * len(MODEL_ORDER) * REPEATS, 0
    t_start = time.time()
    for rep in range(1, REPEATS + 1):
        seed = SEED + rep
        for frac in FRACTIONS:
            if frac < 1.0:   # stratified subsample of the TRAINING set only
                X_tr, _, y_tr, _ = train_test_split(X_train, y_train, train_size=frac,
                                                    stratify=y_train, random_state=seed)
            else:
                X_tr, y_tr = X_train, y_train
            for name, model in make_models(seed).items():
                done += 1
                r = run_one(name, model, X_tr, y_tr, X_test, y_test, frac, rep)
                rows.append(r)
                print(f"[{done:2d}/{total}] {name:19s} frac={frac:.2f} rep={rep} "
                      f"train={r['train_time_s']:.4f}s infer={r['inference_time_s']:.4f}s "
                      f"E_train={r['train_energy_j']:.3f}J E_inf={r['inference_energy_j']:.3f}J "
                      f"F1={r['f1']:.4f}  ({time.time() - t_start:.0f}s elapsed)", flush=True)
                pd.DataFrame(rows).to_csv(os.path.join(RESULTS_DIR, "results.csv"), index=False)

    df = pd.DataFrame(rows)
    df.to_csv(os.path.join(RESULTS_DIR, "results.csv"), index=False)
    s = summarise(df)
    s.to_csv(os.path.join(RESULTS_DIR, "summary.csv"), index=False)
    make_figures(s)
    print(f"\nDone: {len(df)} experiments in {time.time() - t_start:.0f}s. "
          f"Results in '{RESULTS_DIR}/', figures in '{FIG_DIR}/', energy logs in '{ENERGY_DIR}/'.")


if __name__ == "__main__":
    main()
