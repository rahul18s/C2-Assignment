"""README deliverable checks (architecture + quick start)."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
README = ROOT / "README.md"


def test_readme_has_architecture_diagrams():
    text = README.read_text(encoding="utf-8")
    assert text.count("```mermaid") >= 2, "expected system + agent Mermaid diagrams"
    assert "search_knowledge" in text
    assert "resolve_team" in text or "API key" in text


def test_readme_quick_start_and_docker():
    text = README.read_text(encoding="utf-8").lower()
    assert "docker compose up" in text
    assert "post /ask" in text or "/ask" in text
    assert "reports/evaluation.md" in text