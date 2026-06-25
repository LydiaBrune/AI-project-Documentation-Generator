"""Prompt templates for AI Project Documentation Generator."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class DocumentationSection:
    """Metadata for one generated documentation section."""

    key: str
    title: str
    filename: str


DOCUMENTATION_SECTIONS: tuple[DocumentationSection, ...] = (
    DocumentationSection("readme", "README", "README.md"),
    DocumentationSection("user_guide", "User Guide", "USER_GUIDE.md"),
    DocumentationSection("test_cases", "Test Cases", "TEST_CASES.md"),
    DocumentationSection("deployment_guide", "Deployment Guide", "DEPLOYMENT_GUIDE.md"),
    DocumentationSection("architecture_overview", "Architecture Overview", "ARCHITECTURE.md"),
)


BASE_INSTRUCTIONS = """
You are a senior software architect and technical writer.
Generate production-quality software documentation for the project described below.

Writing standards:
- Use clear, professional software engineering language.
- Use valid Markdown.
- Be specific and practical; avoid generic filler.
- Include realistic examples where useful.
- Keep assumptions explicit when project details are missing.
- Do not include fenced code blocks unless the section explicitly benefits from commands or examples.
- Do not mention that you are an AI model.
""".strip()


README_PROMPT = """
Create a complete README section for the project.

Required headings:
# {project_name}
## Project Overview
## Features
## Tech Stack
## Installation
## Usage
## Folder Structure
## Future Enhancements

Installation and usage should include practical terminal commands and configuration guidance.
""".strip()


USER_GUIDE_PROMPT = """
Create a user guide for end users and project stakeholders.

Required headings:
# User Guide
## Introduction
## Getting Started
## Feature Usage
## Troubleshooting

Make the guidance actionable and easy to follow.
""".strip()


TEST_CASES_PROMPT = """
Create test cases for the project as a Markdown table.

Required table columns:
| Test Case ID | Scenario | Input | Expected Output |

Include functional, validation, error-handling, and edge-case coverage.
Use concise but meaningful test case IDs such as TC-001.
""".strip()


DEPLOYMENT_GUIDE_PROMPT = """
Create a deployment guide for engineers responsible for running the project in production.

Required headings:
# Deployment Guide
## Environment Setup
## Dependency Installation
## Deployment Steps
## Production Recommendations

Include environment variables, dependency installation, operational checks, logging, security,
and rollback considerations where applicable.
""".strip()


ARCHITECTURE_PROMPT = """
Create an architecture overview for technical stakeholders.

Required headings:
# Architecture Overview
## System Components
## Data Flow
## Design Explanation
## Scalability Considerations

Describe component responsibilities, request/data flow, integration points, and ways to scale
or harden the system.
""".strip()


SECTION_PROMPTS: dict[str, str] = {
    "readme": README_PROMPT,
    "user_guide": USER_GUIDE_PROMPT,
    "test_cases": TEST_CASES_PROMPT,
    "deployment_guide": DEPLOYMENT_GUIDE_PROMPT,
    "architecture_overview": ARCHITECTURE_PROMPT,
}


def build_project_context(
    project_name: str,
    project_description: str,
    features: str,
    tech_stack: str,
    uploaded_context: str = "",
) -> str:
    """Build a consistent context block shared by every documentation prompt."""

    uploaded_block = (
        f"\nUploaded project notes or source documentation:\n{uploaded_context.strip()}"
        if uploaded_context.strip()
        else ""
    )

    return f"""
Project name:
{project_name.strip()}

Project description:
{project_description.strip()}

Project features:
{features.strip()}

Technology stack:
{tech_stack.strip()}
{uploaded_block}
""".strip()


def build_section_prompt(section_key: str, project_context: str) -> str:
    """Return the final prompt for one documentation section."""

    try:
        section_instructions = SECTION_PROMPTS[section_key]
    except KeyError as exc:
        raise ValueError(f"Unknown documentation section: {section_key}") from exc

    return f"""
{BASE_INSTRUCTIONS}

Project context:
{project_context}

Section instructions:
{section_instructions}

Return only the requested Markdown content for this section.
""".strip()
