from pathlib import Path

# assistant/ project root (parent of src/)
PROJECT_ROOT = Path(__file__).resolve().parents[2]

DEFAULT_CORPUS_DIR = PROJECT_ROOT / "data" / "corpus"
DEFAULT_INDEX_DIR = PROJECT_ROOT / "data" / "index"
DEFAULT_AUDIT_LOG_PATH = PROJECT_ROOT / "data" / "logs" / "audit.jsonl"

# Assessment answer key — must stay outside corpus and index
ASSESSMENT_ROOT = PROJECT_ROOT.parent / "C2 Level _ Assessment "
ANSWER_KEY_PATH = ASSESSMENT_ROOT / "test_questions_all.md"
SOURCE_SAMPLE_DOCS = ASSESSMENT_ROOT / "sample_docs"