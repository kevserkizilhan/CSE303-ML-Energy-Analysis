"""
Builds the paper on the OFFICIAL IEEE conference template (US letter, 2024 version,
https://www.ieee.org/conferences/publishing/templates). The template's own styles are used:
paper title, Author, Abstract, Keywords, Heading 1/2/5, Body Text, table head,
figure caption and references (their numbering, e.g. "I.", "A.", "TABLE I.", "Fig. 1." and
"[1]", is produced by the template itself).

Usage:  python tools/build_paper_ieee.py      -> paper/paper_ieee.docx
All numbers come from results/summary.csv (see build_paper.py) and prose from paper_text.py.
"""
import os
import re
import sys

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import paper_text as T                                    # noqa: E402
from build_paper import FIG, OUT, fmt, gpu_name, load_results   # noqa: E402

TEMPLATE = os.path.join(HERE, "ieee_conference_template_letter.docx")


def style(doc, name):
    for s in doc.styles:
        if s.name == name:
            return s
    raise KeyError(name)


def runs(p, text, size=None, bold=None, italic=None):
    """Adds text; supports *italic* and **bold** markup."""
    for part in re.split(r"(\*\*.+?\*\*|\*.+?\*)", text):
        if not part:
            continue
        b, i = bold, italic
        if part.startswith("**"):
            part, b = part[2:-2], True
        elif part.startswith("*"):
            part, i = part[1:-1], True
        r = p.add_run(part)
        if size:
            r.font.size = Pt(size)
        if b is not None:
            r.bold = b
        if i is not None:
            r.italic = i
    return p


def par(doc, text, sty="Body Text"):
    p = doc.add_paragraph(style=style(doc, sty))
    return runs(p, text)


def set_cols(section, n, space_twips):
    cols = section._sectPr.xpath("./w:cols")
    c = cols[0] if cols else OxmlElement("w:cols")
    c.set(qn("w:num"), str(n))
    c.set(qn("w:space"), str(space_twips))
    if not cols:
        section._sectPr.append(c)


def borders(table):
    tblPr = table._tbl.tblPr
    b = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        e = OxmlElement(f"w:{edge}")
        e.set(qn("w:val"), "single")
        e.set(qn("w:sz"), "4")
        e.set(qn("w:color"), "000000")
        b.append(e)
    tblPr.append(b)


def table(doc, title, header, rows, widths, size=7):
    cap = doc.add_paragraph(style=style(doc, "table head"))
    runs(cap, title)
    cap.paragraph_format.keep_with_next = True
    t = doc.add_table(rows=1 + len(rows), cols=len(header))
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    borders(t)
    for j, gc in enumerate(t._tbl.tblGrid.findall(qn("w:gridCol"))):
        gc.set(qn("w:w"), str(int(widths[j] * 1440)))
    for i, row in enumerate([header] + rows):
        for j, v in enumerate(row):
            c = t.rows[i].cells[j]
            c.width = Inches(widths[j])
            p = c.paragraphs[0]
            p.style = style(doc, "table col head" if i == 0 else "table copy")
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            runs(p, str(v), size, bold=True if i == 0 else None)
            p.paragraph_format.keep_with_next = i < len(rows)   # keep the table in one column
    doc.add_paragraph(style=style(doc, "Body Text")).paragraph_format.space_after = Pt(2)


def figure(doc, fname, cap):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(os.path.join(FIG, fname), width=Inches(3.25))
    c = doc.add_paragraph(style=style(doc, "figure caption"))
    runs(c, re.sub(r"^Fig\. \d+\. ", "", cap))


def build():
    s, info, ds = load_results()
    if s is None:
        sys.exit("results/summary.csv not found - run main.py first")
    doc = Document(TEMPLATE)
    body = doc.element.body
    for el in list(body):                 # keep only the final section properties
        if el.tag != qn("w:sectPr"):
            body.remove(el)
    set_cols(doc.sections[-1], 1, 720)

    keys = ["n_samples", "n_features", "features", "class_dist", "missing", "n_train_full", "n_test"]
    nums = T.numbers(s, info, ds)
    sub = lambda txt: txt.format(**{k: nums[k] for k in keys})

    # ---- title (1 column) -------------------------------------------------
    par(doc, T.TITLE, "paper title")

    # ---- authors (one column per author, as in the template) ----------------
    sec = doc.add_section(WD_SECTION.CONTINUOUS)
    set_cols(sec, len(T.AUTHORS), 216)
    for k, a in enumerate(T.AUTHORS):
        p = doc.add_paragraph(style=style(doc, "Author"))
        sp = OxmlElement("w:spacing")       # no auto space before, so all columns start level
        sp.set(qn("w:before"), "0")
        sp.set(qn("w:beforeAutospacing"), "0")
        sp.set(qn("w:after"), "200")
        p._p.get_or_add_pPr().append(sp)
        name, dept, uni, city, sid = a
        if k > 0:                           # column break at the START of the next author
            p.add_run().add_break(WD_BREAK.COLUMN)
        p.add_run(name).font.size = Pt(10)
        for line, it in ((dept, True), (uni, True), (city, False), (sid, False)):
            r = p.add_run()
            r.add_break()
            r2 = p.add_run(line)
            r2.font.size, r2.italic = Pt(9), it

    # ---- body (2 columns) -------------------------------------------------
    sec = doc.add_section(WD_SECTION.CONTINUOUS)
    set_cols(sec, 2, 360)

    p = doc.add_paragraph(style=style(doc, "Abstract"))
    runs(p, "*Abstract*—" + T.ABSTRACT)
    p = doc.add_paragraph(style=style(doc, "Keywords"))
    runs(p, "Keywords—" + T.KEYWORDS)

    par(doc, "Introduction", "Heading 1")
    for t in T.INTRO:
        par(doc, t)
    par(doc, "Related Work", "Heading 1")
    for t in T.RELATED:
        par(doc, t)

    par(doc, "Theoretical Background and Complexity Analysis", "Heading 1")
    for head, paras in T.THEORY:
        par(doc, head, "Heading 2")
        for t in paras:
            par(doc, t)
    table(doc, "Asymptotic cost of the scikit-learn implementations used",
          ["Model", "Training time", "Inference time (m queries)", "Model memory"],
          T.COMPLEXITY_ROWS, [0.6, 1.0, 1.1, 0.7])
    p = par(doc, T.COMPLEXITY_NOTE)
    for r in p.runs:
        r.font.size = Pt(8)

    par(doc, "Methodology and Experimental Setup", "Heading 1")
    for head, paras in T.METHOD:
        par(doc, head, "Heading 2")
        for t in paras:
            par(doc, sub(t))
    env = [["OS", info["os"].split(" (")[0]], ["CPU", info["cpu"]],
           ["Cores (phys./logical)", f'{info["physical_cores"]} / {info["logical_cores"]}'],
           ["RAM", f'{info["ram_gb"]} GB'], ["GPU", gpu_name() + " (present, not used)"],
           ["Software", f'Python {info["python"]}, scikit-learn {info["scikit-learn"]}, NumPy '
                        f'{info["numpy"]}, pandas {info["pandas"]}, Matplotlib {info["matplotlib"]}, '
                        f'psutil {info["psutil"]}, CodeCarbon {info["codecarbon"]}']]
    table(doc, "Hardware and software environment", ["Item", "Value"], env, [0.9, 2.5])

    par(doc, "Experimental Results and Discussion", "Heading 1")
    ab = {"Logistic Regression": "LR", "KNN": "KNN", "Random Forest": "RF"}
    r3, r4, r5 = [], [], []
    for _, r in s.iterrows():
        k = [ab[r["model"]], f'{int(round(r["train_fraction"] * 100))}']
        r3.append(k + [fmt(r["train_time_s_mean"], r["train_time_s_std"]),
                       fmt(r["inference_time_s_mean"], r["inference_time_s_std"]),
                       fmt(r["train_energy_j_mean"], r["train_energy_j_std"]),
                       fmt(r["inference_energy_j_mean"], r["inference_energy_j_std"])])
        r4.append(k + [fmt(r["train_peak_ram_mb_mean"], r["train_peak_ram_mb_std"]),
                       fmt(r["train_ram_increase_mb_mean"], r["train_ram_increase_mb_std"]),
                       fmt(r["inference_peak_ram_mb_mean"], r["inference_peak_ram_mb_std"]),
                       fmt(r["inference_ram_increase_mb_mean"], r["inference_ram_increase_mb_std"])])
        r5.append(k + [fmt(r[f"{c}_mean"], r[f"{c}_std"], 3)
                       for c in ("accuracy", "precision", "recall", "f1")])
    w = [0.36, 0.4, 0.7, 0.7, 0.7, 0.7]
    table(doc, "Time and estimated energy (mean±std, 5 runs)",
          ["Alg.", "Data %", "Train time (s)", "Infer. time (s)", "Train E (J)", "Infer. E (J)"], r3, w, 6.5)
    table(doc, "Peak RAM: absolute peak process RSS and peak increase over the pre-phase baseline "
               "(ΔRAM), MB (mean±std)",
          ["Alg.", "Data %", "Train peak RSS", "Train ΔRAM", "Infer. peak RSS", "Infer. ΔRAM"], r4, w, 6.5)
    table(doc, "Classification performance on the test set (macro average, mean±std; std = 0: identical runs, LR and KNN are deterministic with 100% of the data)",
          ["Alg.", "Data %", "Accuracy", "Precision", "Recall", "F1-score"], r5, w, 6.5)
    for (head, paras), (fname, cap) in zip(T.RESULTS, T.FIGURES):
        par(doc, head, "Heading 2")
        for t in paras:
            par(doc, sub(t))
        figure(doc, fname, cap)
    par(doc, "Threats to Validity", "Heading 2")
    for t in T.THREATS:
        par(doc, t)

    par(doc, "Conclusion and Future Work", "Heading 1")
    for t in T.CONCLUSION:
        par(doc, t)
    if T.ACK:
        par(doc, "Acknowledgment", "Heading 5")
        par(doc, T.ACK)
    par(doc, "References", "Heading 5")
    for ref in T.REFERENCES:
        par(doc, ref, "references")

    os.makedirs(OUT, exist_ok=True)
    out = os.path.join(OUT, "paper_ieee.docx")
    doc.core_properties.title = T.TITLE
    doc.core_properties.author = ", ".join(a[0] for a in T.AUTHORS)
    doc.save(out)
    print("written:", out)


if __name__ == "__main__":
    build()
