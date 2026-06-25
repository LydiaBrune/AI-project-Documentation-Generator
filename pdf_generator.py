"""PDF generation for AI-created project documentation."""

from __future__ import annotations

from io import BytesIO
from pathlib import Path
import re

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    ListFlowable,
    ListItem,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)


def generate_documentation_pdf(
    project_name: str,
    sections: dict[str, str],
    output_path: str | Path | None = None,
) -> bytes:
    """Generate a formatted PDF and optionally write it to disk."""

    buffer = BytesIO()
    document = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        rightMargin=0.65 * inch,
        leftMargin=0.65 * inch,
        topMargin=0.7 * inch,
        bottomMargin=0.7 * inch,
        title=f"{project_name} Documentation",
        author="AI Project Documentation Generator",
    )

    styles = _build_styles()
    story = _build_story(project_name, sections, styles)
    document.build(story)

    pdf_bytes = buffer.getvalue()
    if output_path:
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        Path(output_path).write_bytes(pdf_bytes)
    return pdf_bytes


def _build_styles() -> dict[str, ParagraphStyle]:
    base = getSampleStyleSheet()
    styles = {
        "title": ParagraphStyle(
            "CustomTitle",
            parent=base["Title"],
            alignment=TA_CENTER,
            fontSize=22,
            leading=28,
            spaceAfter=18,
            textColor=colors.HexColor("#102030"),
        ),
        "h1": ParagraphStyle(
            "Heading1",
            parent=base["Heading1"],
            fontSize=17,
            leading=22,
            spaceBefore=14,
            spaceAfter=8,
            textColor=colors.HexColor("#1F4E79"),
        ),
        "h2": ParagraphStyle(
            "Heading2",
            parent=base["Heading2"],
            fontSize=13,
            leading=17,
            spaceBefore=10,
            spaceAfter=6,
            textColor=colors.HexColor("#2C3E50"),
        ),
        "body": ParagraphStyle(
            "Body",
            parent=base["BodyText"],
            fontSize=9.5,
            leading=13,
            spaceAfter=6,
        ),
        "bullet": ParagraphStyle(
            "Bullet",
            parent=base["BodyText"],
            fontSize=9.5,
            leading=13,
            leftIndent=10,
        ),
        "code": ParagraphStyle(
            "Code",
            parent=base["Code"],
            fontName="Courier",
            fontSize=8,
            leading=10,
            backColor=colors.HexColor("#F4F6F8"),
            borderColor=colors.HexColor("#D9E0E8"),
            borderWidth=0.5,
            borderPadding=5,
            spaceAfter=7,
        ),
    }
    return styles


def _build_story(
    project_name: str,
    sections: dict[str, str],
    styles: dict[str, ParagraphStyle],
) -> list:
    story: list = [
        Paragraph(_escape(f"{project_name} Documentation"), styles["title"]),
        Paragraph(
            "Generated project documentation containing README, user guide, test cases, "
            "deployment guidance, and architecture overview.",
            styles["body"],
        ),
        Spacer(1, 12),
    ]

    for index, (section_title, markdown) in enumerate(sections.items()):
        if index:
            story.append(PageBreak())
        story.append(Paragraph(_escape(_humanize_section_key(section_title)), styles["h1"]))
        story.extend(_markdown_to_flowables(markdown, styles))

    return story


def _markdown_to_flowables(markdown: str, styles: dict[str, ParagraphStyle]) -> list:
    flowables: list = []
    lines = markdown.splitlines()
    index = 0
    in_code_block = False
    code_lines: list[str] = []

    while index < len(lines):
        line = lines[index].rstrip()

        if line.startswith("```"):
            if in_code_block:
                flowables.append(Paragraph(_escape("\n".join(code_lines)).replace("\n", "<br/>"), styles["code"]))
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

        if not line:
            flowables.append(Spacer(1, 5))
            index += 1
            continue

        if _is_table_start(lines, index):
            table_lines: list[str] = []
            while index < len(lines) and lines[index].strip().startswith("|"):
                table_lines.append(lines[index].strip())
                index += 1
            flowables.append(_build_table(table_lines, styles))
            flowables.append(Spacer(1, 8))
            continue

        if line.startswith("# "):
            flowables.append(Paragraph(_escape(line[2:].strip()), styles["h1"]))
        elif line.startswith("## "):
            flowables.append(Paragraph(_escape(line[3:].strip()), styles["h2"]))
        elif line.startswith(("- ", "* ")):
            items: list[ListItem] = []
            while index < len(lines) and lines[index].strip().startswith(("- ", "* ")):
                item_text = lines[index].strip()[2:].strip()
                items.append(ListItem(Paragraph(_inline_markdown(item_text), styles["bullet"])))
                index += 1
            flowables.append(ListFlowable(items, bulletType="bullet", start="circle"))
            continue
        else:
            flowables.append(Paragraph(_inline_markdown(line), styles["body"]))
        index += 1

    if code_lines:
        flowables.append(Paragraph(_escape("\n".join(code_lines)).replace("\n", "<br/>"), styles["code"]))
    return flowables


def _is_table_start(lines: list[str], index: int) -> bool:
    return (
        index + 1 < len(lines)
        and lines[index].strip().startswith("|")
        and lines[index + 1].strip().startswith("|")
        and set(lines[index + 1].replace("|", "").strip()) <= {"-", ":", " "}
    )


def _build_table(table_lines: list[str], styles: dict[str, ParagraphStyle]) -> Table:
    rows: list[list[Paragraph]] = []
    for line_number, line in enumerate(table_lines):
        if line_number == 1:
            continue
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        rows.append([Paragraph(_inline_markdown(cell), styles["body"]) for cell in cells])

    if not rows:
        rows = [[Paragraph("No table data available.", styles["body"])]]

    page_width = letter[0] - (1.3 * inch)
    column_count = max(len(rows[0]), 1)
    table = Table(
        rows,
        colWidths=[page_width / column_count] * column_count,
        repeatRows=1,
        hAlign="LEFT",
    )
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1F4E79")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#C9D3DF")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ("BACKGROUND", (0, 1), (-1, -1), colors.HexColor("#FAFBFC")),
            ]
        )
    )
    return table


def _inline_markdown(text: str) -> str:
    escaped = _escape(text)
    escaped = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", escaped)
    return escaped.replace("`", "")


def _escape(text: str) -> str:
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )


def _humanize_section_key(key: str) -> str:
    return key.replace("_", " ").title()
