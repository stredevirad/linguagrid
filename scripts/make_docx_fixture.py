"""Build tests/fixtures/sample_report.docx: a small SolYield-style weekly report used by the DOCX tests and as a
"Load sample" file for the Documents tab.

It has: a heading, mixed bold/italic runs, a paragraph split into identical runs, one split the way Word does it
(runs differing only in invisible properties), a tab inside a run,
a table with a bold header row, a placeholder, and a footer.
Run: .venv\\Scripts\\python scripts\\make_docx_fixture.py
"""
from __future__ import annotations

from pathlib import Path

from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

OUT = Path(__file__).resolve().parent.parent / "tests" / "fixtures" / "sample_report.docx"


def _el(tag: str, attrs: dict[str, str]):
    el = OxmlElement(tag)
    for name, value in attrs.items():
        el.set(qn(name), value)
    return el


def build(path: Path = OUT) -> Path:
    doc = Document()
    doc.add_heading("Weekly Solar Health Report", level=1)

    p = doc.add_paragraph("Your solar site produced ")
    p.add_run("412.5 kWh").bold = True
    p.add_run(" this week, which is 92% of the expected energy output.")

    p = doc.add_paragraph("Dust on the panels is ")
    p.add_run("reducing output").italic = True
    p.add_run(" at site SY-1042. Cleaning is scheduled for Friday.")

    p = doc.add_paragraph()  # same formatting, split into three runs (Word does this all the time)
    for text in ("Clean the panels ", "before Friday ", "to recover lost energy output."):
        p.add_run(text)

    p = doc.add_paragraph()
    p.add_run("Status:").bold = True
    p.runs[0].add_tab()
    p.add_run("Resolved")

    doc.add_paragraph("Dear {{customer_name}}, thank you for choosing SolYield.")
    doc.add_paragraph("2026-12-05")

    # How Word really saves "Today’s output is normal.": three runs that LOOK the same but differ in invisible
    # properties (a font hint on the apostrophe, a spell-check language).
    p = doc.add_paragraph()
    p.add_run("Today")
    hinted = p.add_run("’")
    hinted._r.get_or_add_rPr().append(_el("w:rFonts", {"w:hint": "eastAsia"}))
    tagged = p.add_run("s output is normal.")
    tagged._r.get_or_add_rPr().append(_el("w:lang", {"w:val": "en-GB"}))

    table = doc.add_table(rows=3, cols=3)
    rows = [("Issue", "Estimated loss", "Status"),
            ("Dust on the panels", "38 kWh", "Cleaning scheduled"),
            ("Inverter INV-02 offline for 6 hours", "21 kWh", "Resolved")]
    for r, values in enumerate(rows):
        for c, value in enumerate(values):
            cell = table.cell(r, c)
            run = cell.paragraphs[0].add_run(value)
            run.bold = r == 0

    doc.sections[0].footer.paragraphs[0].text = "This report was generated automatically."
    path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(path)
    return path


if __name__ == "__main__":
    print(build())
