"""
Builds the IEEE-style conference paper (Word .docx) from the REAL experiment outputs.
Usage:  python tools/build_paper.py            (reads results/, figures/)
Then convert to PDF with Word ("Save as PDF") or LibreOffice:
        soffice --headless --convert-to pdf paper/paper.docx --outdir paper
Every number in the tables is read from results/summary.csv, so the paper stays
consistent with the CSV files. Without real results it produces a DRAFT with placeholders.
"""
import json
import os
import sys

import pandas as pd
from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_COLOR_INDEX
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES, FIG, OUT = (os.path.join(ROOT, d) for d in ("results", "figures", "paper"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paper_text as T   # noqa: E402  (all prose lives in paper_text.py)

# ----------------------------------------------------------------------------
def load_results():
    p = os.path.join(RES, "summary.csv")
    if not os.path.exists(p):
        return None, None, None
    s = pd.read_csv(p)
    info = json.load(open(os.path.join(RES, "system_info.json")))
    ds = json.load(open(os.path.join(RES, "dataset_info.json")))
    if not ds["source"].startswith("OpenML"):
        sys.exit("summary.csv comes from --test mode (synthetic data); refusing to build the paper.")
    return s, info, ds


def gpu_name():
    p = os.path.join(ROOT, "energy_logs", "emissions.csv")
    if os.path.exists(p):
        g = pd.read_csv(p)["gpu_model"].dropna()
        if len(g):
            return str(g.iloc[0]).replace("1 x ", "")
    return "None"


def fmt(m, sd, dec=None):
    """mean±std; decimals follow the first two significant digits of the std."""
    import math
    if pd.isna(m):
        return "n/a"
    if dec is None:
        ref = sd if sd and sd > 0 else abs(m)
        dec = min(4, max(0, 1 - int(math.floor(math.log10(ref))))) if ref > 0 else 3
    return f"{m:.{dec}f}±{sd:.{dec}f}"


# ----------------------------------------------------------------------------
# Low-level formatting helpers (IEEE conference look: Times New Roman, 2 columns)
# ----------------------------------------------------------------------------
def set_cols(section, n, space_in=0.25):
    cols = section._sectPr.xpath("./w:cols")
    c = cols[0] if cols else OxmlElement("w:cols")
    c.set(qn("w:num"), str(n))
    c.set(qn("w:space"), str(int(space_in * 1440)))
    if not cols:
        section._sectPr.append(c)


def para(doc, text="", size=10, bold=False, italic=False, align=WD_ALIGN_PARAGRAPH.JUSTIFY,
         indent=True, space_after=0, highlight=False):
    p = doc.add_paragraph()
    p.alignment = align
    pf = p.paragraph_format
    pf.space_after, pf.space_before = Pt(space_after), Pt(0)
    pf.first_line_indent = Inches(0.14) if indent else None
    pf.line_spacing = 1.0
    if text:
        add_runs(p, text, size, bold, italic, highlight)
    return p


def add_runs(p, text, size=10, bold=False, italic=False, highlight=False):
    """Supports *italic* and **bold** markup inside the text."""
    import re
    for part in re.split(r"(\*\*.+?\*\*|\*.+?\*|\[TO BE FILLED[^\]]*\])", text):
        if not part:
            continue
        b, i = bold, italic
        if part.startswith("**"):
            part, b = part[2:-2], True
        elif part.startswith("*"):
            part, i = part[1:-1], True
        r = p.add_run(part)
        r.font.size, r.bold, r.italic = Pt(size), b, i
        if highlight or part.startswith("[TO BE FILLED"):
            r.font.highlight_color = WD_COLOR_INDEX.YELLOW


ROMAN = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X"]


def h1(doc, idx, text):
    p = para(doc, "", align=WD_ALIGN_PARAGRAPH.CENTER, indent=False)
    p.paragraph_format.space_before, p.paragraph_format.space_after = Pt(8), Pt(4)
    r = p.add_run(f"{ROMAN[idx]}. {text}" if idx is not None else text)
    r.font.size, r.font.small_caps = Pt(10), True
    p.paragraph_format.keep_with_next = True


def h2(doc, letter, text):
    p = para(doc, "", align=WD_ALIGN_PARAGRAPH.LEFT, indent=False)
    p.paragraph_format.space_before, p.paragraph_format.space_after = Pt(4), Pt(2)
    r = p.add_run(f"{letter}. {text}")
    r.font.size, r.italic = Pt(10), True
    p.paragraph_format.keep_with_next = True


def caption(doc, text, above=False):
    p = para(doc, "", size=8, align=WD_ALIGN_PARAGRAPH.CENTER if above else WD_ALIGN_PARAGRAPH.JUSTIFY,
             indent=False)
    p.paragraph_format.space_after = Pt(6)
    if above:
        p.paragraph_format.keep_with_next = True
    add_runs(p, text, size=8)
    if above:
        for r in p.runs:
            r.font.small_caps = True


def table(doc, title, header, rows, widths, size=7):
    caption(doc, title, above=True)
    t = doc.add_table(rows=1 + len(rows), cols=len(header))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for j, h in enumerate(header):
        c = t.rows[0].cells[j]
        c.text = ""
        add_runs(c.paragraphs[0], h, size, bold=True)
    for i, row in enumerate(rows, 1):
        for j, v in enumerate(row):
            c = t.rows[i].cells[j]
            c.text = ""
            add_runs(c.paragraphs[0], str(v), size)
    t.autofit = False
    for j, gc in enumerate(t._tbl.tblGrid.findall(qn("w:gridCol"))):
        gc.set(qn("w:w"), str(int(widths[j] * 1440)))
    for row in t.rows:
        for j, w in enumerate(widths):
            row.cells[j].width = Inches(w)
            for p in row.cells[j].paragraphs:
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                p.paragraph_format.space_after = Pt(0)
                p.paragraph_format.first_line_indent = None
    para(doc, "", size=4, indent=False)


def figure(doc, path, cap):
    if os.path.exists(path):
        p = para(doc, "", align=WD_ALIGN_PARAGRAPH.CENTER, indent=False)
        p.add_run().add_picture(path, width=Inches(3.45))
        p.paragraph_format.keep_with_next = True
    else:
        para(doc, f"[TO BE FILLED: figure {os.path.basename(path)} is created by main.py]",
             align=WD_ALIGN_PARAGRAPH.CENTER, indent=False)
    caption(doc, cap)


# ----------------------------------------------------------------------------
def build():
    s, info, ds = load_results()
    real = s is not None
    os.makedirs(OUT, exist_ok=True)
    doc = Document()
    st = doc.styles["Normal"]
    st.font.name = "Times New Roman"
    st.element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
    st.font.size = Pt(10)

    # US Letter page, margins of the IEEE conference template
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Inches(8.5), Inches(11)
    sec.top_margin, sec.bottom_margin = Inches(0.75), Inches(1.0)
    sec.left_margin = sec.right_margin = Inches(0.625)
    set_cols(sec, 1)

    p = para(doc, "", align=WD_ALIGN_PARAGRAPH.CENTER, indent=False, space_after=10)
    r = p.add_run(T.TITLE)
    r.font.size = Pt(24)

    # Author block: 1 filled author + 2 editable slots for the other group members
    ncol = 2 if len(T.AUTHORS) == 4 else min(3, len(T.AUTHORS))
    nrow = -(-len(T.AUTHORS) // ncol)
    at = doc.add_table(rows=nrow, cols=ncol)
    at.alignment = WD_TABLE_ALIGNMENT.CENTER
    for idx, a in enumerate(T.AUTHORS):
        c = at.rows[idx // ncol].cells[idx % ncol]
        c.width = Inches(3.4 if ncol == 2 else 2.4)
        c.text = ""
        for k, line in enumerate(a):
            pp = c.paragraphs[0] if k == 0 else c.add_paragraph()
            pp.alignment = WD_ALIGN_PARAGRAPH.CENTER
            pp.paragraph_format.space_after = Pt(0)
            rr = pp.add_run(line)
            rr.font.size = Pt(11 if k == 0 else 10)
            rr.italic = k in (1, 2)
        if idx // ncol < nrow - 1:
            c.paragraphs[-1].paragraph_format.space_after = Pt(6)
    para(doc, "", size=6, indent=False, space_after=6)

    sec2 = doc.add_section(WD_SECTION.CONTINUOUS)
    set_cols(sec2, 2, 0.25)

    keys = ["n_samples", "n_features", "features", "class_dist", "missing", "n_train_full", "n_test"]
    nums = T.numbers(s, info, ds) if real else {k: "[TO BE FILLED]" for k in keys}
    sub = lambda txt: txt.format(**nums)

    p = para(doc, "", size=9, indent=True)
    add_runs(p, "*Abstract*—", 9, bold=True)
    add_runs(p, sub(T.ABSTRACT if real else T.ABSTRACT_DRAFT), 9, bold=True)
    p = para(doc, "", size=9, indent=True, space_after=4)
    add_runs(p, "*Keywords*—", 9, bold=True, italic=True)
    add_runs(p, T.KEYWORDS, 9, bold=True)

    # ------------------------------------------------------------------ I
    h1(doc, 0, "Introduction")
    for t in T.INTRO:
        para(doc, t)
    # ------------------------------------------------------------------ II
    h1(doc, 1, "Related Work")
    for t in T.RELATED:
        para(doc, t)
    # ------------------------------------------------------------------ III
    h1(doc, 2, "Theoretical Background and Complexity Analysis")
    for letter, (head, paras) in zip("ABCD", T.THEORY):
        h2(doc, letter, head)
        for t in paras:
            para(doc, t)
    table(doc, "Table I. Asymptotic cost of the scikit-learn implementations used",
          ["Model", "Training time", "Inference time (m queries)", "Model memory"],
          T.COMPLEXITY_ROWS, [0.55, 1.05, 1.05, 0.8])
    para(doc, T.COMPLEXITY_NOTE, size=8)

    # ------------------------------------------------------------------ IV
    h1(doc, 3, "Methodology and Experimental Setup")
    for letter, (head, paras) in zip("ABCD", T.METHOD):
        h2(doc, letter, head)
        for t in paras:
            para(doc, sub(t))
    if real:
        env = [["OS", info["os"].split(" (")[0]], ["CPU", info["cpu"]],
               ["Cores (phys./logical)", f'{info["physical_cores"]} / {info["logical_cores"]}'],
               ["RAM", f'{info["ram_gb"]} GB'], ["GPU", gpu_name() + " (present, not used)"],
               ["Software", f'Python {info["python"]}, scikit-learn {info["scikit-learn"]}, '
                            f'NumPy {info["numpy"]}, pandas {info["pandas"]}, Matplotlib '
                            f'{info["matplotlib"]}, psutil {info["psutil"]}, CodeCarbon {info["codecarbon"]}']]
    else:
        env = [[k, "[TO BE FILLED from results/system_info.json]"] for k in
               ["OS", "CPU", "Cores", "RAM", "GPU", "Python", "scikit-learn", "NumPy / pandas",
                "Matplotlib / psutil", "CodeCarbon"]]
    table(doc, "Table II. Hardware and software environment", ["Item", "Value"], env, [0.9, 2.5])

    # ------------------------------------------------------------------ V
    h1(doc, 4, "Experimental Results and Discussion")
    if real:
        ab = {"Logistic Regression": "LR", "KNN": "KNN", "Random Forest": "RF"}
        rows3, rows4, rows5 = [], [], []
        for _, r in s.iterrows():
            k = [ab[r["model"]], f'{int(round(r["train_fraction"] * 100))}']
            rows3.append(k + [fmt(r["train_time_s_mean"], r["train_time_s_std"]),
                              fmt(r["inference_time_s_mean"], r["inference_time_s_std"]),
                              fmt(r["train_energy_j_mean"], r["train_energy_j_std"]),
                              fmt(r["inference_energy_j_mean"], r["inference_energy_j_std"])])
            rows4.append(k + [fmt(r["train_peak_ram_mb_mean"], r["train_peak_ram_mb_std"]),
                              fmt(r["train_ram_increase_mb_mean"], r["train_ram_increase_mb_std"]),
                              fmt(r["inference_peak_ram_mb_mean"], r["inference_peak_ram_mb_std"]),
                              fmt(r["inference_ram_increase_mb_mean"], r["inference_ram_increase_mb_std"])])
            rows5.append(k + [fmt(r[f"{c}_mean"], r[f"{c}_std"], 3)
                              for c in ("accuracy", "precision", "recall", "f1")])
        table(doc, "Table III. Time and estimated energy (mean±std, 5 runs)",
              ["Alg.", "Data %", "Train time (s)", "Infer. time (s)", "Train E (J)", "Infer. E (J)"],
              rows3, [0.36, 0.4, 0.7, 0.7, 0.7, 0.7], size=6.5)
        table(doc, "Table IV. Peak RAM: absolute peak process RSS and peak increase over the pre-phase "
                   "baseline (ΔRAM), MB (mean±std)",
              ["Alg.", "Data %", "Train peak RSS", "Train ΔRAM", "Infer. peak RSS", "Infer. ΔRAM"],
              rows4, [0.36, 0.4, 0.7, 0.7, 0.7, 0.7], size=6.5)
        table(doc, "Table V. Classification performance on the test set (macro average, mean±std)",
              ["Alg.", "Data %", "Accuracy", "Precision", "Recall", "F1-score"],
              rows5, [0.36, 0.4, 0.7, 0.7, 0.7, 0.7], size=6.5)
        para(doc, "A standard deviation of 0 means identical results in all five runs: with 100% of the "
                  "training data, LR and KNN are deterministic.", size=7.5, indent=False)
    else:
        para(doc, "[TO BE FILLED: Tables III-V are generated automatically from results/summary.csv]",
             highlight=True)
    for (head, paras), (fname, cap) in zip(T.RESULTS, T.FIGURES):
        h2(doc, "ABCDE"[T.RESULTS.index((head, paras))], head)
        for t in paras:
            para(doc, sub(t))
        figure(doc, os.path.join(FIG, fname), cap)
    h2(doc, "F", "Threats to Validity")
    for t in T.THREATS:
        para(doc, t)

    # ------------------------------------------------------------------ VI
    h1(doc, 5, "Conclusion and Future Work")
    for t in (T.CONCLUSION if real else T.CONCLUSION_DRAFT):
        para(doc, sub(t))
    if T.ACK:
        h1(doc, None, "Acknowledgment")
        para(doc, T.ACK)
    h1(doc, None, "References")
    for i, ref in enumerate(T.REFERENCES, 1):
        p = para(doc, "", size=8, indent=False)
        p.paragraph_format.left_indent = Inches(0.25)
        p.paragraph_format.first_line_indent = Inches(-0.25)
        add_runs(p, f"[{i}]\t{ref}", 8)

    out = os.path.join(OUT, "paper.docx" if real else "paper_DRAFT.docx")
    doc.save(out)
    print("written:", out)


if __name__ == "__main__":
    build()
