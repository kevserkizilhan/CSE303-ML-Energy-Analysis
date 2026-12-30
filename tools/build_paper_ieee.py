"""
Builds the paper on the official IEEE conference template (US letter).
The template's own styles create the numbering ("I.", "A.", "TABLE I.", "Fig. 1.", "[1]").

Usage:  python tools/build_paper_ieee.py    -> paper/CSE303_Paper_Revised.docx
Text comes from paper_text.py, tables from results/, images from figures/.
"""
import json
import math
import os
import re

import pandas as pd
from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt

import paper_text as text

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
TEMPLATE = os.path.join(HERE, "ieee_conference_template_letter.docx")
OUTPUT = os.path.join(ROOT, "paper", "CSE303_Paper_Revised.docx")
SHORT_NAMES = {"Logistic Regression": "LR", "KNN": "KNN", "Random Forest": "RF"}


# ---------------------------------------------------------------- reading the results
def read_json(name):
    with open(os.path.join(ROOT, "results", name)) as file:
        return json.load(file)


def mean_std(row, metric, decimals=None):
    """'mean±std'; by default the std is shown with two significant digits."""
    mean, std = row[f"{metric}_mean"], row[f"{metric}_std"]
    if decimals is None:
        reference = std if std > 0 else abs(mean)
        decimals = min(4, max(0, 1 - math.floor(math.log10(reference))))
    return f"{mean:.{decimals}f}±{std:.{decimals}f}"


def result_rows(summary, metrics, decimals=None):
    return [[SHORT_NAMES[row["model"]], f"{row['train_fraction']:.0%}".rstrip("%")]
            + [mean_std(row, metric, decimals) for metric in metrics]
            for _, row in summary.iterrows()]


def environment_rows(info):
    gpu = pd.read_csv(os.path.join(ROOT, "energy_logs", "emissions.csv"))["gpu_model"].iloc[0]
    software = [("Python", "python"), ("scikit-learn", "scikit-learn"), ("NumPy", "numpy"),
                ("pandas", "pandas"), ("Matplotlib", "matplotlib"), ("psutil", "psutil"),
                ("CodeCarbon", "codecarbon")]
    return [["OS", info["os"].split(" (")[0]], ["CPU", info["cpu"]],
            ["Cores (phys./logical)", f"{info['physical_cores']} / {info['logical_cores']}"],
            ["RAM", f"{info['ram_gb']} GB"],
            ["GPU", gpu.replace("1 x ", "") + " (present, not used)"],
            ["Software", ", ".join(f"{name} {info[key]}" for name, key in software)]]


# ---------------------------------------------------------------- Word helpers
def add_text(paragraph, content, size=None, bold=None):
    """Adds text; *text* becomes italic."""
    for part in re.split(r"(\*.+?\*)", content):
        if part:
            run = paragraph.add_run(part.strip("*"))
            run.bold = bold
            if part.startswith("*"):
                run.italic = True
            if size:
                run.font.size = Pt(size)


def style(doc, name):
    # doc.styles["Heading 1"] fails: python-docx searches for "heading 1" in lower case,
    # but the template uses the capitalised name.
    return next(s for s in doc.styles if s.name == name)


def add_paragraphs(doc, paragraphs, style_name="Body Text"):
    for content in paragraphs:
        add_text(doc.add_paragraph(style=style(doc, style_name)), content)


def set_columns(section, count, space):
    found = section._sectPr.xpath("./w:cols")
    columns = found[0] if found else OxmlElement("w:cols")
    if not found:
        section._sectPr.append(columns)
    columns.set(qn("w:num"), str(count))
    columns.set(qn("w:space"), str(space))


def add_borders(table):
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        line = OxmlElement(f"w:{edge}")
        line.set(qn("w:val"), "single")
        line.set(qn("w:sz"), "4")
        line.set(qn("w:color"), "000000")
        borders.append(line)
    table._tbl.tblPr.append(borders)


def add_table(doc, title, header, rows, widths, size=7):
    caption = doc.add_paragraph(style=style(doc, "table head"))
    add_text(caption, title)
    caption.paragraph_format.keep_with_next = True
    table = doc.add_table(rows=1 + len(rows), cols=len(header))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    add_borders(table)
    for column, width in zip(table.columns, widths):
        column.width = Inches(width)
    for i, row in enumerate([header] + rows):
        for cell, value, width in zip(table.rows[i].cells, row, widths):
            cell.width = Inches(width)
            paragraph = cell.paragraphs[0]
            paragraph.style = style(doc, "table col head" if i == 0 else "table copy")
            paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
            paragraph.paragraph_format.keep_with_next = i < len(rows)   # do not split the table
            add_text(paragraph, value, size, bold=True if i == 0 else None)
    doc.add_paragraph(style=style(doc, "Body Text")).paragraph_format.space_after = Pt(2)


def add_figure(doc, filename, caption):
    paragraph = doc.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.paragraph_format.keep_with_next = True
    paragraph.add_run().add_picture(os.path.join(ROOT, "figures", filename), width=Inches(3.25))
    add_text(doc.add_paragraph(style=style(doc, "figure caption")), caption)


def add_authors(doc):
    """One column per author, as in the template."""
    for i, (name, *details) in enumerate(text.AUTHORS):
        paragraph = doc.add_paragraph(style=style(doc, "Author"))
        spacing = OxmlElement("w:spacing")   # equal spacing, so that all columns start level
        spacing.set(qn("w:before"), "0")
        spacing.set(qn("w:beforeAutospacing"), "0")
        spacing.set(qn("w:after"), "200")
        paragraph._p.get_or_add_pPr().append(spacing)
        if i > 0:
            paragraph.add_run().add_break(WD_BREAK.COLUMN)
        paragraph.add_run(name).font.size = Pt(10)
        for j, line in enumerate(details):
            paragraph.add_run().add_break()
            run = paragraph.add_run(line)
            run.font.size = Pt(9)
            run.italic = j < 2   # department and university


# ---------------------------------------------------------------- the paper
def build():
    summary = pd.read_csv(os.path.join(ROOT, "results", "summary.csv"))
    info, dataset = read_json("system_info.json"), read_json("dataset_info.json")
    dataset_values = {
        "n_samples": f"{dataset['n_samples']:,}", "n_features": dataset["n_features"],
        "features": ", ".join(dataset["feature_names"]),
        "class_dist": ", ".join(f"{k}: {v:,}" for k, v in dataset["classes"].items()),
        "missing": dataset["missing_values"],
        "n_train_full": f"{dataset['n_train_full']:,}", "n_test": f"{dataset['n_test']:,}"}

    doc = Document(TEMPLATE)
    for element in list(doc.element.body):   # remove the sample text, keep the page settings
        if element.tag != qn("w:sectPr"):
            doc.element.body.remove(element)
    set_columns(doc.sections[-1], 1, 720)
    add_paragraphs(doc, [text.TITLE], "paper title")
    set_columns(doc.add_section(WD_SECTION.CONTINUOUS), len(text.AUTHORS), 216)
    add_authors(doc)
    set_columns(doc.add_section(WD_SECTION.CONTINUOUS), 2, 360)

    add_paragraphs(doc, ["*Abstract*—" + text.ABSTRACT], "Abstract")
    add_paragraphs(doc, ["Keywords—" + text.KEYWORDS], "Keywords")
    add_paragraphs(doc, ["Introduction"], "Heading 1")
    add_paragraphs(doc, text.INTRO)
    add_paragraphs(doc, ["Related Work"], "Heading 1")
    add_paragraphs(doc, text.RELATED)

    add_paragraphs(doc, ["Theoretical Background and Complexity Analysis"], "Heading 1")
    for heading, paragraphs in text.THEORY:
        add_paragraphs(doc, [heading], "Heading 2")
        add_paragraphs(doc, paragraphs)
    add_table(doc, "Asymptotic cost of the scikit-learn implementations used",
              ["Model", "Training time", "Inference time (m queries)", "Model memory"],
              text.COMPLEXITY_ROWS, [0.6, 1.0, 1.1, 0.7])
    add_text(doc.add_paragraph(style=style(doc, "Body Text")), text.COMPLEXITY_NOTE, size=8)

    add_paragraphs(doc, ["Methodology and Experimental Setup"], "Heading 1")
    for heading, paragraphs in text.METHOD:
        add_paragraphs(doc, [heading], "Heading 2")
        add_paragraphs(doc, [p.format(**dataset_values) for p in paragraphs])
    add_table(doc, "Hardware and software environment", ["Item", "Value"],
              environment_rows(info), [0.9, 2.5])

    add_paragraphs(doc, ["Experimental Results and Discussion"], "Heading 1")
    widths = [0.36, 0.4, 0.7, 0.7, 0.7, 0.7]
    add_table(doc, "Time and estimated energy (mean±std, 5 runs)",
              ["Alg.", "Data %", "Train time (s)", "Infer. time (s)", "Train E (J)", "Infer. E (J)"],
              result_rows(summary, ["train_time_s", "inference_time_s",
                                    "train_energy_j", "inference_energy_j"]), widths, 6.5)
    add_table(doc, "Peak RAM: absolute peak process RSS and peak increase over the pre-phase "
                   "baseline (ΔRAM), MB (mean±std)",
              ["Alg.", "Data %", "Train peak RSS", "Train ΔRAM", "Infer. peak RSS", "Infer. ΔRAM"],
              result_rows(summary, ["train_peak_ram_mb", "train_ram_increase_mb",
                                    "inference_peak_ram_mb", "inference_ram_increase_mb"]), widths, 6.5)
    add_table(doc, "Classification performance on the test set (macro average, mean±std; std = 0: "
                   "LR and KNN are deterministic with 100% of the data)",
              ["Alg.", "Data %", "Accuracy", "Precision", "Recall", "F1-score"],
              result_rows(summary, ["accuracy", "precision", "recall", "f1"], decimals=3), widths, 6.5)
    for (heading, paragraphs), (filename, caption) in zip(text.RESULTS, text.FIGURES):
        add_paragraphs(doc, [heading], "Heading 2")
        add_paragraphs(doc, paragraphs)
        add_figure(doc, filename, caption)

    add_paragraphs(doc, ["Limitations"], "Heading 1")
    add_paragraphs(doc, text.LIMITATIONS)
    add_paragraphs(doc, ["Conclusion"], "Heading 1")
    add_paragraphs(doc, text.CONCLUSION)
    add_paragraphs(doc, ["Acknowledgment"], "Heading 5")
    add_paragraphs(doc, [text.ACK])
    add_paragraphs(doc, ["References"], "Heading 5")
    add_paragraphs(doc, text.REFERENCES, "references")

    doc.core_properties.title = text.TITLE
    doc.core_properties.author = ", ".join(author[0] for author in text.AUTHORS)
    doc.save(OUTPUT)
    print("written:", OUTPUT)


if __name__ == "__main__":
    build()
