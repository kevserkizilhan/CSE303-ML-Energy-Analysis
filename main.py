"""
CSE303 Algorithm Analysis - Course Project
Time, memory, energy and classification performance of Logistic Regression,
K-Nearest Neighbors and Random Forest on the OpenML "electricity" dataset.

python main.py --out new_run   full experiment (3 models x 3 sizes x 5 repeats = 45 runs)
python main.py --test          quick check on synthetic data, written to test_output/
python main.py --reanalyze     rebuild summary.csv and the figures from results.csv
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
from datetime import datetime

import codecarbon
import cpuinfo
import matplotlib
matplotlib.use("Agg")   # figures are only saved to files, so no display is needed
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

SEED = 42
TEST_SIZE = 0.20
FRACTIONS = [0.25, 0.50, 1.00]   # share of the training set that is used
REPEATS = 5
ENERGY_WINDOW_S = 10.0           # target (not guaranteed) length of one energy window
OPENML_ID = 151
JOULES_PER_KWH = 3.6e6

MODEL_STYLE = {   # colour and marker in the figures; also fixes the model order
    "Logistic Regression": ("tab:blue", "o"),
    "KNN": ("tab:orange", "s"),
    "Random Forest": ("tab:green", "^"),
}


# ---------------------------------------------------------------- data and models
def load_electricity():
    data = fetch_openml(data_id=OPENML_ID, as_frame=True, data_home="data", parser="liac-arff")
    X = data.data.copy()
    X["day"] = X["day"].astype(str)   # 'day' is stored as a category with labels "1".."7"
    return X.astype(float), data.target.astype(str)


def make_test_data():
    X, y = make_classification(n_samples=6000, n_features=8, random_state=SEED)
    X = pd.DataFrame(X, columns=[f"f{i}" for i in range(8)])
    return X, pd.Series(np.where(y == 1, "UP", "DOWN"), name="class")


def make_models(seed):
    """All models share the same preprocessing, so only the classifier differs.

    n_jobs=1 stops KNN and Random Forest from using several scikit-learn workers.
    Logistic Regression gets no n_jobs: the parameter has no effect on it.
    Threads inside the numerical libraries (BLAS) are not limited."""
    classifiers = {
        "Logistic Regression": LogisticRegression(solver="lbfgs", max_iter=1000, random_state=seed),
        "KNN": KNeighborsClassifier(n_neighbors=5, algorithm="kd_tree", n_jobs=1),
        "Random Forest": RandomForestClassifier(n_estimators=100, random_state=seed, n_jobs=1),
    }
    return {name: make_pipeline(SimpleImputer(strategy="median"), StandardScaler(), classifier)
            for name, classifier in classifiers.items()}


# ---------------------------------------------------------------- measurement
def measure_time_and_ram(function):
    """Calls function() once. Returns its result, the time (s), the peak RAM of the
    process (MB) and the increase over the RAM used just before the call (MB)."""
    process = psutil.Process()
    gc.collect()   # leftovers of the previous run must not count as this run's memory
    baseline = peak = process.memory_info().rss
    finished = threading.Event()

    def sample_ram():   # the peak occurs during the call, so a second thread must watch it
        nonlocal peak
        while not finished.is_set():
            peak = max(peak, process.memory_info().rss)
            time.sleep(0.002)

    sampler = threading.Thread(target=sample_ram, daemon=True)
    sampler.start()
    start = time.perf_counter()
    result = function()
    seconds = time.perf_counter() - start
    finished.set()
    sampler.join()
    peak = max(peak, process.memory_info().rss)
    return result, seconds, peak / 2**20, (peak - baseline) / 2**20


def measure_energy(function, single_time, label, window_s, energy_dir):
    """Estimates the energy (J) of one function() call with CodeCarbon.

    One call can be shorter than CodeCarbon's 1 s sampling interval, so the call is
    repeated k times and the energy of the whole window is divided by k. k comes from
    the first timed call; later calls are often faster, so the real window can be
    shorter than window_s (1.8-15.5 s in our experiment)."""
    k = max(1, math.ceil(window_s / max(single_time, 1e-6)))
    tracker = codecarbon.OfflineEmissionsTracker(
        country_iso_code="TUR", project_name=label, output_dir=energy_dir,
        measure_power_secs=1, log_level="error")
    tracker.start()
    for _ in range(k):
        function()
    tracker.stop()
    window = tracker.final_emissions_data
    cpu = window.cpu_energy * JOULES_PER_KWH / k
    ram = window.ram_energy * JOULES_PER_KWH / k
    gpu = window.gpu_energy * JOULES_PER_KWH / k
    # Our models never use the GPU, so its energy is stored but not added to the total.
    return {"energy_j": cpu + ram, "cpu_energy_j": cpu, "ram_energy_j": ram,
            "gpu_energy_excluded_j": gpu, "energy_batch_n": k}


def run_one(name, model, X_train, y_train, X_test, y_test, fraction, repeat, window_s, energy_dir):
    """One experiment: one model, one training-set size, one repetition."""
    def fit():
        return model.fit(X_train, y_train)

    def predict():
        return model.predict(X_test)

    label = f"{name}|{fraction}|{repeat}"
    _, train_time, train_peak, train_increase = measure_time_and_ram(fit)
    train_energy = measure_energy(fit, train_time, f"train|{label}", window_s, energy_dir)
    y_pred, test_time, test_peak, test_increase = measure_time_and_ram(predict)
    test_energy = measure_energy(predict, test_time, f"infer|{label}", window_s, energy_dir)

    row = {
        "model": name, "train_fraction": fraction, "repeat": repeat,
        "n_train": len(X_train), "n_test": len(X_test),
        "train_time_s": train_time, "inference_time_s": test_time,
        "train_peak_ram_mb": train_peak, "train_ram_increase_mb": train_increase,
        "inference_peak_ram_mb": test_peak, "inference_ram_increase_mb": test_increase,
    }
    row.update({f"train_{key}": value for key, value in train_energy.items()})
    row.update({f"inference_{key}": value for key, value in test_energy.items()})
    # Macro average: both classes count equally although DOWN is more frequent than UP.
    row["accuracy"] = accuracy_score(y_test, y_pred)
    row["precision"] = precision_score(y_test, y_pred, average="macro", zero_division=0)
    row["recall"] = recall_score(y_test, y_pred, average="macro", zero_division=0)
    row["f1"] = f1_score(y_test, y_pred, average="macro", zero_division=0)
    return row


def run_experiments(X, y, repeats, window_s, results_csv, energy_dir):
    # The test set is fixed for all runs. It is never used in fit(): the imputer and the
    # scaler are inside the pipeline and learn from the training samples only.
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=TEST_SIZE, stratify=y, random_state=SEED)

    # Warm-up, so that the first measured run does not pay for one-time initialisation.
    for model in make_models(SEED).values():
        model.fit(X_train.iloc[:500], y_train.iloc[:500]).predict(X_test.iloc[:100])

    rows = []
    total = repeats * len(FRACTIONS) * len(MODEL_STYLE)
    start = time.time()
    for repeat in range(1, repeats + 1):
        seed = SEED + repeat
        for fraction in FRACTIONS:
            X_part, y_part = X_train, y_train
            if fraction < 1.0:
                X_part, _, y_part, _ = train_test_split(
                    X_train, y_train, train_size=fraction, stratify=y_train, random_state=seed)
            for name, model in make_models(seed).items():
                row = run_one(name, model, X_part, y_part, X_test, y_test,
                              fraction, repeat, window_s, energy_dir)
                rows.append(row)
                # Saved after every run, so an interruption does not lose finished runs.
                pd.DataFrame(rows).to_csv(results_csv, index=False)
                print(f"[{len(rows):2d}/{total}] {name:19s} frac={fraction:.2f} rep={repeat} "
                      f"train={row['train_time_s']:.4f}s infer={row['inference_time_s']:.4f}s "
                      f"E_train={row['train_energy_j']:.3f}J E_inf={row['inference_energy_j']:.3f}J "
                      f"F1={row['f1']:.4f}  ({time.time() - start:.0f}s elapsed)", flush=True)


# ---------------------------------------------------------------- run information
def system_info(repeats, window_s):
    return {
        "date": datetime.now().isoformat(timespec="seconds"),
        "os": f"{platform.system()} {platform.release()} ({platform.version()})",
        "cpu": cpuinfo.get_cpu_info().get("brand_raw", platform.processor()),
        "physical_cores": psutil.cpu_count(logical=False),
        "logical_cores": psutil.cpu_count(logical=True),
        "ram_gb": round(psutil.virtual_memory().total / 2**30, 2),
        "gpu": "not used (CPU-only experiments)",
        "python": sys.version.split()[0], "scikit-learn": sklearn.__version__,
        "numpy": np.__version__, "pandas": pd.__version__,
        "matplotlib": matplotlib.__version__, "psutil": psutil.__version__,
        "codecarbon": codecarbon.__version__,
        "seed": SEED, "test_size": TEST_SIZE, "fractions": FRACTIONS, "repeats": repeats,
        "energy_window_s": window_s, "n_jobs": 1,
    }


def dataset_info(X, y, source):
    n_test = math.ceil(len(X) * TEST_SIZE)   # same rounding as train_test_split
    return {
        "source": source, "n_samples": len(X), "n_features": X.shape[1],
        "feature_names": list(X.columns), "target": "class",
        "classes": {label: int(count) for label, count in y.value_counts().items()},
        "missing_values": int(X.isna().sum().sum()),
        "n_train_full": len(X) - n_test, "n_test": n_test,
    }


def save_json(data, path):
    print(json.dumps(data, indent=2))
    with open(path, "w") as file:
        json.dump(data, file, indent=2)


# ---------------------------------------------------------------- summary and figures
def summarise(results):
    """Mean and sample standard deviation of every metric per model and training size."""
    df = results.copy()
    # Totals are computed per run, so that their standard deviation is also a real one.
    df["total_time_s"] = df["train_time_s"] + df["inference_time_s"]
    df["total_energy_j"] = df["train_energy_j"] + df["inference_energy_j"]
    df["max_ram_increase_mb"] = df[["train_ram_increase_mb", "inference_ram_increase_mb"]].max(axis=1)
    metrics = ["n_train", "train_time_s", "inference_time_s", "train_peak_ram_mb",
               "train_ram_increase_mb", "inference_peak_ram_mb", "inference_ram_increase_mb",
               "train_energy_j", "inference_energy_j", "accuracy", "precision", "recall", "f1",
               "total_time_s", "total_energy_j", "max_ram_increase_mb"]
    groups = df.groupby(["model", "train_fraction"])[metrics]
    summary = groups.mean().add_suffix("_mean").join(groups.std().add_suffix("_std"))
    summary["n_runs"] = groups.size()
    return summary.reindex(list(MODEL_STYLE), level="model").reset_index()


def plot_vs_size(ax, summary, metric, ylabel, title, log=False):
    for name, (color, marker) in MODEL_STYLE.items():
        rows = summary[summary["model"] == name]
        ax.errorbar(rows["n_train_mean"], rows[f"{metric}_mean"], yerr=rows[f"{metric}_std"],
                    color=color, marker=marker, markersize=4, capsize=3, linewidth=1.2, label=name)
    ax.set_xlabel("Training set size (samples)")
    ax.set_ylabel(ylabel)
    ax.set_title(title)
    ax.grid(alpha=0.3)
    if log:   # the models differ by a factor of 100, which a linear axis would hide
        ax.set_yscale("log")


def plot_f1_vs_cost(ax, summary, cost, xlabel, log):
    for name, (color, marker) in MODEL_STYLE.items():
        rows = summary[summary["model"] == name]
        ax.errorbar(rows[f"{cost}_mean"], rows["f1_mean"], xerr=rows[f"{cost}_std"],
                    yerr=rows["f1_std"], color=color, marker=marker, markersize=4,
                    capsize=2, linewidth=1, linestyle="--", label=name)
        for _, row in rows.iterrows():
            ax.annotate(f"{int(row['train_fraction'] * 100)}%", (row[f"{cost}_mean"], row["f1_mean"]),
                        textcoords="offset points", xytext=(4, -8), fontsize=5.5)
    if log:
        ax.set_xscale("log")
    ax.set_xlabel(xlabel)
    ax.set_ylabel("F1-score (0-1)")
    ax.grid(alpha=0.3)


def save_figure(fig, path, title, note):
    """Adds the title, one shared legend and a note, then saves the figure."""
    handles, labels = fig.axes[0].get_legend_handles_labels()
    height = fig.get_size_inches()[1]
    fig.suptitle(title, fontsize=8, fontweight="bold")
    fig.legend(handles, labels, loc="upper center", ncol=3, frameon=False,
               bbox_to_anchor=(0.5, 1 - 0.22 / height))
    fig.text(0.5, 0.004, note, ha="center", fontsize=6, style="italic")
    fig.tight_layout(rect=(0, 0.12 / height, 1, 1 - 0.45 / height))
    fig.savefig(path, dpi=300)
    plt.close(fig)


def make_figures(summary, folder):
    """Draws the five figures; 3.5 inches is the width of one IEEE column."""
    plt.rcParams.update({"font.size": 7, "axes.titlesize": 7.5, "axes.labelsize": 7,
                         "legend.fontsize": 6.5, "xtick.labelsize": 6.5, "ytick.labelsize": 6.5})
    note = f"Mean of {summary['n_runs'].iloc[0]} runs; error bars = \u00b11 standard deviation"

    fig, (top, bottom) = plt.subplots(2, 1, figsize=(3.5, 3.9))
    plot_vs_size(top, summary, "train_time_s", "Training time (s, log)", "(a) Training (fit)", log=True)
    plot_vs_size(bottom, summary, "inference_time_s", "Inference time (s, log)",
                 "(b) Inference (predict on the full test set)", log=True)
    save_figure(fig, os.path.join(folder, "fig1_dataset_size_vs_time.png"),
                "Dataset Size vs Training and Inference Time", note)

    fig, (top, bottom) = plt.subplots(2, 1, figsize=(3.5, 3.9))
    plot_vs_size(top, summary, "train_ram_increase_mb", "Peak RAM increase (MB)", "(a) Training")
    plot_vs_size(bottom, summary, "inference_ram_increase_mb", "Peak RAM increase (MB)", "(b) Inference")
    save_figure(fig, os.path.join(folder, "fig2_dataset_size_vs_peak_ram.png"),
                "Dataset Size vs Peak RAM Usage", note)

    fig, (top, bottom) = plt.subplots(2, 1, figsize=(3.5, 3.9))
    plot_vs_size(top, summary, "train_energy_j", "Energy per fit (J, log)", "(a) Training", log=True)
    plot_vs_size(bottom, summary, "inference_energy_j", "Energy per test-set prediction (J, log)",
                 "(b) Inference", log=True)
    save_figure(fig, os.path.join(folder, "fig3_dataset_size_vs_energy.png"),
                "Dataset Size vs Energy Consumption (CodeCarbon estimate)", note)

    fig, axes = plt.subplots(2, 2, figsize=(3.5, 3.6))
    panels = [("accuracy", "(a) Accuracy"), ("precision", "(b) Precision"),
              ("recall", "(c) Recall"), ("f1", "(d) F1-score")]
    for ax, (metric, title) in zip(axes.ravel(), panels):
        plot_vs_size(ax, summary, metric, "Score (0-1)", title)
        ax.set_xlabel("Training samples")
        ax.tick_params(axis="x", labelrotation=30)
    save_figure(fig, os.path.join(folder, "fig4_dataset_size_vs_performance.png"),
                "Dataset Size vs Classification Performance (macro avg.)", note)

    fig, (top, middle, bottom) = plt.subplots(3, 1, figsize=(3.5, 5.2))
    plot_f1_vs_cost(top, summary, "total_energy_j",
                    "(a) Total estimated energy, train + inference (J, log)", log=True)
    plot_f1_vs_cost(middle, summary, "total_time_s",
                    "(b) Total time, train + inference (s, log)", log=True)
    plot_f1_vs_cost(bottom, summary, "max_ram_increase_mb",
                    "(c) Peak RAM increase, max of train/inference (MB)", log=False)
    save_figure(fig, os.path.join(folder, "fig5_performance_vs_cost_tradeoff.png"),
                "Performance vs Computational Cost Trade-off",
                note + "; point labels = % of training data")


# ---------------------------------------------------------------- program
def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--test", action="store_true",
                        help="quick check on synthetic data (results are NOT for the report)")
    parser.add_argument("--reanalyze", action="store_true",
                        help="rebuild summary.csv and the figures from an existing results.csv")
    parser.add_argument("--out", default=".", help="folder that contains results/ and figures/")
    args = parser.parse_args()

    out = "test_output" if args.test else args.out
    results_dir, figures_dir, energy_dir = (
        os.path.join(out, name) for name in ("results", "figures", "energy_logs"))
    results_csv = os.path.join(results_dir, "results.csv")

    if not args.reanalyze:
        if not args.test and os.path.exists(results_csv):
            sys.exit(f"{results_csv} already holds experiment results and will not be overwritten.\n"
                     "Use another folder, for example: python main.py --out new_run")
        for folder in (results_dir, figures_dir, energy_dir):
            os.makedirs(folder, exist_ok=True)
        if args.test:
            X, y = make_test_data()
            source, repeats, window_s = "synthetic (test mode)", 2, 1.0
        else:
            X, y = load_electricity()
            source, repeats, window_s = f"OpenML electricity (data_id={OPENML_ID})", REPEATS, ENERGY_WINDOW_S
        save_json(system_info(repeats, window_s), os.path.join(results_dir, "system_info.json"))
        save_json(dataset_info(X, y, source), os.path.join(results_dir, "dataset_info.json"))
        run_experiments(X, y, repeats, window_s, results_csv, energy_dir)

    summary = summarise(pd.read_csv(results_csv))
    summary.to_csv(os.path.join(results_dir, "summary.csv"), index=False)
    make_figures(summary, figures_dir)
    print(f"Done. summary.csv is in {results_dir}, the figures are in {figures_dir}.")


if __name__ == "__main__":
    main()
