from __future__ import annotations

import re

from ska.agent.response import REFUSAL_ANSWER
from ska.eval.answer_key import EvalCase
from ska.knowledge.models import SearchHit

_NUMBER = re.compile(r"\d+(?:\.\d+)?")
_SUBSECTION_ID = re.compile(r"\b\d+\.\d+\b")


def normalize_text(value: str) -> str:
    return re.sub(r"\s+", " ", value.strip().lower())


def extract_subsection_ids(text: str) -> set[str]:
    return set(_SUBSECTION_ID.findall(text))


def citation_matches(expected: str, hit: SearchHit) -> bool:
    if not expected.strip():
        return False
    exp = normalize_text(expected)
    title = normalize_text(hit.title)
    section = normalize_text(hit.section_title)
    slug = normalize_text(hit.section_id.replace("-", " "))

    if title and title in exp:
        return _section_part_matches(exp, hit, section, slug)

    if "handbook" in title or hit.doc_id == "all-employee-handbook":
        return _handbook_citation_matches(exp, hit)

    expected_ids = extract_subsection_ids(expected)
    if expected_ids and hit.subsection_id and hit.subsection_id in expected_ids:
        return True

    if section and section in exp:
        return True
    if slug and slug in exp.replace(".", " "):
        return True

    return False


def _section_part_matches(exp: str, hit: SearchHit, section: str, slug: str) -> bool:
    tail = exp.split(",", 1)[-1].strip() if "," in exp else exp
    if section and normalize_text(section) in normalize_text(tail):
        return True
    if slug and slug in normalize_text(tail.replace("-", " ")):
        return True
    return section in exp or slug in exp


def _handbook_citation_matches(exp: str, hit: SearchHit) -> bool:
    expected_subs = extract_subsection_ids(exp)
    if expected_subs:
        if hit.subsection_id and hit.subsection_id in expected_subs:
            return True
        if any(sub.replace(".", "-") in hit.section_id for sub in expected_subs):
            return True
    chapter_num = re.match(r"^(\d+)\.", exp.strip())
    if chapter_num and hit.chapter_title:
        if chapter_num.group(1) in hit.chapter_title:
            if not expected_subs:
                return True
    if hit.section_title and normalize_text(hit.section_title) in exp:
        return True
    return False


def retrieval_hit_at_k(hits: list[SearchHit], case: EvalCase, *, k: int = 5) -> bool:
    top = hits[:k]
    return any(citation_matches(case.expected_citation, hit) for hit in top)


def retrieval_subsection_hit_at_k(hits: list[SearchHit], case: EvalCase, *, k: int = 5) -> bool:
    expected_subs = extract_subsection_ids(case.expected_citation)
    if not expected_subs:
        return retrieval_hit_at_k(hits, case, k=k)
    top = hits[:k]
    for hit in top:
        if hit.subsection_id and hit.subsection_id in expected_subs:
            return True
        if any(sub.replace(".", "-") in hit.section_id for sub in expected_subs):
            return True
    return False


def answer_text_matches(expected: str, actual: str) -> bool:
    """Heuristic: key numbers and substantive tokens from the key appear in the answer."""
    actual_n = normalize_text(actual)
    if not expected.strip():
        return True

    numbers = _NUMBER.findall(expected)
    for num in numbers:
        if num not in actual_n and num.replace(".", "") not in actual_n.replace(".", ""):
            return False

    words = [w for w in re.findall(r"[a-z]{4,}", normalize_text(expected)) if w not in _STOPWORDS]
    if not words:
        return True
    matched = sum(1 for w in words if w in actual_n)
    return matched >= max(1, len(words) // 2)


def refusal_matches(actual: str) -> bool:
    return normalize_text(actual) == normalize_text(REFUSAL_ANSWER)


def citation_list_matches(expected: str, citations: list[str]) -> bool:
    if not expected.strip():
        return True
    combined = " ".join(citations)
    if normalize_text(expected) in normalize_text(combined):
        return True
    for cite in citations:
        if answer_text_matches(expected, cite):
            return True
    exp_subs = extract_subsection_ids(expected)
    cite_subs = extract_subsection_ids(combined)
    if exp_subs and exp_subs <= cite_subs:
        return True
    return False


_STOPWORDS = frozenset(
    {
        "also",
        "days",
        "with",
        "from",
        "that",
        "this",
        "each",
        "into",
        "only",
        "when",
        "where",
        "year",
        "your",
        "than",
        "them",
        "they",
        "have",
        "must",
        "need",
        "about",
        "within",
        "working",
        "employee",
        "company",
    }
)