"""DOCX generation for AI-created project documentation."""

from __future__ import annotations

from io import BytesIO
from pathlib import Path
import re

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor


def generate_documentation_docx(
    project_name: str,
    sections: dict[str, str],
    output_path: str | Path | None = None,
) -> bytes:
    """Generate a formatted DOCX and optionally write it to disk."""

    document = Document()
    _configure_document(document)

    title = document.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    title_run = title.add_run(f"{project_name} Documentation")
    title_run.bold = True
    title_run.font.name = "Arial"
    title_run.font.size = Pt(22)
    title_run.font.color.rgb = RGBColor(16, 32, 48)

    subtitle = document.add_paragraph()
    subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER
    subtitle_run = subtitle.add_run(
        "Generated project documentation containing professional project sections."
    )
    subtitle_run.font.name = "Arial"
    subtitle_run.font.size = Pt(10)
    subtitle_run.font.color.rgb = RGBColor(82, 97, 111)

    for index, (section_title, markdown) in enumerate(sections.items()):
        if index:
            document.add_section(WD_SECTION.NEW_PAGE)
        heading = document.add_heading(_humanize_section_key(section_title), level=1)
        heading.runs[0].font.color.rgb = RGBColor(31, 78, 121)
        _add_markdown(document, markdown)

    buffer = BytesIO()
    document.save(buffer)
    docx_bytes = buffer.getvalue()
    if output_path:
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        Path(output_path).write_bytes(docx_bytes)
    return docx_bytes


def _configure_document(document: Document) -> None:
    section = document.sections[0]
    section.top_margin = Inches(0.75)
    section.bottom_margin = Inches(0.75)
    section.left_margin = Inches(0.75)
    section.right_margin = Inches(0.75)

    styles = document.styles
    normal = styles["Normal"]
    normal.font.name = "Arial"
    normal.font.size = Pt(10)
    normal.paragraph_format.space_after = Pt(6)
    normal.paragraph_format.line_spacing = 1.12

    for style_name, size, color in (
        ("Heading 1", 17, RGBColor(31, 78, 121)),
        ("Heading 2", 13, RGBColor(44, 62, 80)),
        ("Heading 3", 11, RGBColor(44, 62, 80)),
    ):
        style = styles[style_name]
        style.font.name = "Arial"
        style.font.size = Pt(size)
        style.font.bold = True
        style.font.color.rgb = color
        style.paragraph_format.space_before = Pt(10)
        style.paragraph_format.space_after = Pt(5)


def _add_markdown(document: Document, markdown: str) -> None:
    lines = markdown.splitlines()
    index = 0
    in_code_block = False
    code_lines: list[str] = []

    while index < len(lines):
        line = lines[index].rstrip()

        if line.startswith("```"):
            if in_code_block:
                _add_code_block(document, code_lines)
                code_lines = []
                in_code_block = False
            else:
                in_code_block = True
            index += 1
            continue

        if in_code_block:
            code_lines.append(line)
            index += 1
            continue

        if not line.strip():
            document.add_paragraph()
            index += 1
            continue

        if _is_table_start(lines, index):
            table_lines: list[str] = []
            while index < len(lines) and lines[index].strip().startswith("|"):
                table_lines.append(lines[index].strip())
                index += 1
            _add_table(document, table_lines)
            continue

        if line.startswith("# "):
            document.add_heading(line[2:].strip(), level=1)
        elif line.startswith("## "):
            document.add_heading(line[3:].strip(), level=2)
        elif line.startswith("### "):
            document.add_heading(line[4:].strip(), level=3)
        elif line.startswith(("- ", "* ")):
            while index < len(lines) and lines[index].strip().startswith(("- ", "* ")):
                text = lines[index].strip()[2:].strip()
                paragraph = document.add_paragraph(style="List Bullet")
                _add_inline_runs(paragraph, text)
                index += 1
            continue
        elif re.match(r"^\d+[.)]\s+", line.strip()):
            paragraph = document.add_paragraph(style="List Number")
            _add_inline_runs(paragraph, re.sub(r"^\d+[.)]\s+", "", line.strip()))
        else:
            paragraph = document.add_paragraph()
            _add_inline_runs(paragraph, line)

        index += 1

    if code_lines:
        _add_code_block(document, code_lines)


def _add_inline_runs(paragraph, text: str) -> None:
    parts = re.split(r"(\*\*.+?\*\*|`.+?`)", text)
    for part in parts:
        if not part:
            continue
        run = paragraph.add_run(part.strip("`*"))
        run.font.name = "Arial"
        run.font.size = Pt(10)
        if part.startswith("**") and part.endswith("**"):
            run.bold = True
        if part.startswith("`") and part.endswith("`"):
            run.font.name = "Courier New"
            run.font.size = Pt(9)


def _add_code_block(document: Document, code_lines: list[str]) -> None:
    paragraph = document.add_paragraph()
    paragraph.paragraph_format.left_indent = Inches(0.18)
    paragraph.paragraph_format.right_indent = Inches(0.18)
    paragraph.paragraph_format.space_before = Pt(4)
    paragraph.paragraph_format.space_after = Pt(8)
    _shade_paragraph(paragraph, "F4F6F8")
    run = paragraph.add_run("\n".join(code_lines))
    run.font.name = "Courier New"
    run.font.size = Pt(8.5)
    run.font.color.rgb = RGBColor(24, 34, 48)


def _add_table(document: Document, table_lines: list[str]) -> None:
    rows: list[list[str]] = []
    for line_number, line in enumerate(table_lines):
        if line_number == 1:
            continue
        rows.append([cell.strip() for cell in line.strip("|").split("|")])

    if not rows:
        return

    table = document.add_table(rows=len(rows), cols=max(len(rows[0]), 1))
    table.alignment = WD_TABLE_ALIGNMENT.LEFT
    table.style = "Table Grid"
    table.autofit = True

    for row_index, row in enumerate(rows):
        for col_index, value in enumerate(row):
            cell = table.cell(row_index, col_index)
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            cell.text = ""
            paragraph = cell.paragraphs[0]
            _add_inline_runs(paragraph, value)
            if row_index == 0:
                _shade_cell(cell, "1F4E79")
                for run in paragraph.runs:
                    run.bold = True
                    run.font.color.rgb = RGBColor(255, 255, 255)
            else:
                _shade_cell(cell, "FAFBFC")

    document.add_paragraph()


def _is_table_start(lines: list[str], index: int) -> bool:
    return (
        index + 1 < len(lines)
        and lines[index].strip().startswith("|")
        and lines[index + 1].strip().startswith("|")
        and set(lines[index + 1].replace("|", "").strip()) <= {"-", ":", " "}
    )


def _shade_cell(cell, fill: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    shading = OxmlElement("w:shd")
    shading.set(qn("w:fill"), fill)
    tc_pr.append(shading)


def _shade_paragraph(paragraph, fill: str) -> None:
    p_pr = paragraph._p.get_or_add_pPr()
    shading = OxmlElement("w:shd")
    shading.set(qn("w:fill"), fill)
    p_pr.append(shading)


def _humanize_section_key(key: str) -> str:
    return key.replace("_", " ").title()
