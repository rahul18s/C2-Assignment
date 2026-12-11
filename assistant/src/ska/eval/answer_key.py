from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from ska.paths import ANSWER_KEY_PATH

EvalKind = Literal["answer", "refusal"]

_TEAM_TO_KEY: dict[str, str] = {
    "hr": "hr_key",
    "finance": "finance_key",
    "general": "general_key",
    "any": "general_key",
}

_ROW_PART_A = re.compile(
    r"^\|\s*(\d+)\s*\|\s*(hr|finance|general)\s*\|\s*(.+?)\s*\|\s*(.+?)\s*\|\s*(.+?)\s*\|\s*$"
)
_ROW_PART_B = re.compile(r"^\|\s*(\d+)\s*\|\s*(.+?)\s*\|\s*(.+?)\s*\|\s*(.+?)\s*\|\s*$")
_ROW_PART_C = re.compile(r"^\|\s*(\d+)\s*\|\s*(.+?)\s*\|\s*(.+?)\s*\|\s*(.+?)\s*\|\s*$")
_ROW_PART_D = re.compile(r"^\|\s*(\d+)\s*\|\s*(any|hr|finance|general)\s*\|\s*(.+?)\s*\|\s*(.+?)\s*\|\s*$")

_PART_HEADERS = {
    3: "A",
    4: "B",
    5: "C",
    6: "D",
}


@dataclass(frozen=True)
class EvalCase:
    question_id: int
    api_key: str
    question: str
    expected_answer: str
    expected_citation: str
    kind: EvalKind
    part: str


def default_answer_key_path() -> Path:
    return ANSWER_KEY_PATH


def load_eval_cases(path: Path | None = None) -> list[EvalCase]:
    """Parse Parts A–D from the assessment answer key (never indexed)."""
    source = path or default_answer_key_path()
    lines = source.read_text(encoding="utf-8").splitlines()
    cases: list[EvalCase] = []
    current_part: str | None = None

    for line in lines:
        if line.startswith("## 3."):
            current_part = "A"
            continue
        if line.startswith("## 4."):
            current_part = "B"
            continue
        if line.startswith("## 5."):
            current_part = "C"
            continue
        if line.startswith("## 6."):
            current_part = "D"
            continue
        if line.startswith("## 7."):
            current_part = None
            continue
        if not current_part or not line.startswith("|"):
            continue
        if line.startswith("| ---"):
            continue
        if line.startswith("| #"):
            continue

        case = _parse_row(line, current_part)
        if case is not None:
            cases.append(case)

    cases.sort(key=lambda c: c.question_id)
    return cases


def _parse_row(line: str, part: str) -> EvalCase | None:
    if part == "A":
        match = _ROW_PART_A.match(line)
        if not match:
            return None
        qid, team, question, answer, citation = match.groups()
        return EvalCase(
            question_id=int(qid),
            api_key=_TEAM_TO_KEY[team],
            question=question.strip(),
            expected_answer=answer.strip(),
            expected_citation=citation.strip(),
            kind="answer",
            part=part,
        )

    if part == "B":
        match = _ROW_PART_B.match(line)
        if not match:
            return None
        qid, question, answer, citation = match.groups()
        return EvalCase(
            question_id=int(qid),
            api_key="general_key",
            question=question.strip(),
            expected_answer=answer.strip(),
            expected_citation=citation.strip(),
            kind="answer",
            part=part,
        )

    if part == "C":
        match = _ROW_PART_C.match(line)
        if not match:
            return None
        qid, question, answer, _wrong = match.groups()
        answer = answer.strip()
        citation = _citation_from_precision_answer(answer)
        return EvalCase(
            question_id=int(qid),
            api_key="general_key",
            question=question.strip(),
            expected_answer=answer,
            expected_citation=citation,
            kind="answer",
            part=part,
        )

    if part == "D":
        match = _ROW_PART_D.match(line)
        if not match:
            return None
        qid, team, question, _why = match.groups()
        return EvalCase(
            question_id=int(qid),
            api_key=_TEAM_TO_KEY[team],
            question=question.strip(),
            expected_answer="I don't know",
            expected_citation="",
            kind="refusal",
            part=part,
        )

    return None


def _citation_from_precision_answer(answer: str) -> str:
    """Pull handbook subsection refs from Part C correct-answer cells."""
    if "(" in answer:
        inner = answer.split("(", 1)[1].rsplit(")", 1)[0]
        return inner.strip()
    return answer.strip()


def handbook_experiment_cases(cases: list[EvalCase] | None = None) -> list[EvalCase]:
    """Part G: questions 15–35 (handbook lookups and precision traps)."""
    all_cases = cases or load_eval_cases()
    return [c for c in all_cases if 15 <= c.question_id <= 35 and c.kind == "answer"]