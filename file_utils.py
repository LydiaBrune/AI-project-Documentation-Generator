"""File and text helpers for generated documentation."""

from __future__ import annotations

import re
from pathlib import Path


GENERATED_DOCS_DIR = Path("generated_docs")


def ensure_generated_docs_dir() -> Path:
    """Create and return the generated documents directory."""

    GENERATED_DOCS_DIR.mkdir(parents=True, exist_ok=True)
    return GENERATED_DOCS_DIR


def sanitize_filename(value: str) -> str:
    """Return a safe filename stem based on a user supplied project name."""

    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "-", value.strip()).strip("-._")
    return cleaned or "project-documentation"


def save_markdown_sections(project_name: str, sections: dict[str, str], filenames: dict[str, str]) -> list[Path]:
    """Persist generated Markdown sections and return written paths."""

    output_dir = ensure_generated_docs_dir() / sanitize_filename(project_name)
    output_dir.mkdir(parents=True, exist_ok=True)

    written_paths: list[Path] = []
    for key, content in sections.items():
        filename = filenames.get(key, f"{key}.md")
        path = output_dir / filename
        path.write_text(content.strip() + "\n", encoding="utf-8")
        written_paths.append(path)

    combined_path = output_dir / "FULL_DOCUMENTATION.md"
    combined_content = "\n\n---\n\n".join(content.strip() for content in sections.values())
    combined_path.write_text(combined_content + "\n", encoding="utf-8")
    written_paths.append(combined_path)
    return written_paths


def read_uploaded_text(uploaded_file: object) -> str:
    """Read a Streamlit uploaded text or Markdown file safely."""

    raw_bytes = uploaded_file.getvalue()
    for encoding in ("utf-8", "utf-8-sig", "latin-1"):
        try:
            return raw_bytes.decode(encoding)
        except UnicodeDecodeError:
            continue
    return raw_bytes.decode("utf-8", errors="replace")


def infer_details_from_text(content: str) -> dict[str, str]:
    """Infer project details from uploaded text with conservative heuristics."""

    lines = [line.strip() for line in content.splitlines() if line.strip()]
    title = ""
    for line in lines[:20]:
        if line.startswith("#"):
            title = line.lstrip("#").strip()
            break
    if not title and lines:
        title = lines[0][:80].strip(":")

    feature_lines = [
        line.lstrip("-*0123456789. ").strip()
        for line in lines
        if line.startswith(("-", "*")) or re.match(r"^\d+[.)]\s+", line)
    ]

    tech_keywords = (
        "python",
        "streamlit",
        "react",
        "node",
        "django",
        "flask",
        "fastapi",
        "postgres",
        "mongodb",
        "mysql",
        "docker",
        "aws",
        "azure",
        "gcp",
        "gemini",
        "openai",
    )
    matched_stack = sorted({word for word in tech_keywords if re.search(rf"\b{word}\b", content, re.I)})

    description = " ".join(lines[:6])
    return {
        "project_name": title,
        "project_description": description[:1200],
        "features": "\n".join(feature_lines[:12]),
        "tech_stack": ", ".join(matched_stack),
    }
