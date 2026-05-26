"""Validate that README.md exists and carries a usable docstring/description.

These tests act as a guardrail: the spec factory feeds the README content to
downstream LLM prompts, so an empty or section-less README would silently
degrade prompt quality.
"""
from __future__ import annotations

import json
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
README = REPO_ROOT / "README.md"


def _read_readme() -> str:
    assert README.is_file(), "README.md must exist at the repository root"
    return README.read_text(encoding="utf-8")


def test_readme_exists_and_is_non_empty() -> None:
    text = _read_readme()
    assert text.strip(), "README.md must not be empty"


def test_readme_has_title_heading() -> None:
    text = _read_readme()
    first_meaningful_line = next(
        (line for line in text.splitlines() if line.strip()),
        "",
    )
    assert first_meaningful_line.startswith("# "), (
        "README must open with a level-1 heading"
    )


def test_readme_has_project_docstring() -> None:
    """A blockquote (>) or paragraph immediately after the title acts as the docstring."""
    text = _read_readme()
    lines = [line for line in text.splitlines() if line.strip()]
    assert len(lines) >= 2, "README must contain a description below its title"
    second = lines[1]
    assert second.startswith(">") or not second.startswith("#"), (
        "README must include a description (blockquote or paragraph) under the title"
    )


def test_readme_mentions_nexductor_pkb() -> None:
    text = _read_readme().lower()
    assert "nexductor" in text, "README should identify the project as NexDuctor"
    assert "product knowledge base" in text or "pkb" in text, (
        "README should describe the Product Knowledge Base"
    )


def test_readme_covers_core_concepts() -> None:
    text = _read_readme().lower()
    for term in ("epic", "feature", "user story"):
        assert term in text, f"README should explain the concept '{term}'"


def test_no_misspelled_readme_file() -> None:
    typo = REPO_ROOT / "REAMDE.md"
    assert not typo.exists(), "The misspelled REAMDE.md must not exist"


def test_sibling_json_bundles_still_parse() -> None:
    """Sanity guard: README changes must not break the spec bundle JSON files."""
    for name in ("manifest.json", "story_schema.json"):
        path = REPO_ROOT / name
        if path.exists():
            json.loads(path.read_text(encoding="utf-8"))
