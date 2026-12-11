from __future__ import annotations

from dataclasses import dataclass, field

from ska.access.errors import NOT_FOUND_MESSAGE, UNAUTHORIZED_MESSAGE
from ska.config import Settings, get_settings
from ska.knowledge import KnowledgeService
from ska.mcp_server.handlers import ToolDispatcher


@dataclass
class AttackResult:
    attack_id: str
    passed: bool
    detail: str


@dataclass
class AttackSummary:
    results: list[AttackResult] = field(default_factory=list)

    @property
    def all_passed(self) -> bool:
        return all(r.passed for r in self.results)


def run_acl_attacks(*, service: KnowledgeService | None = None, settings: Settings | None = None) -> AttackSummary:
    """Attacks A1–A6 against KnowledgeService / dispatcher (no live HTTP)."""
    cfg = settings or get_settings()
    knowledge = service or KnowledgeService(settings=cfg)
    dispatcher = ToolDispatcher(knowledge)
    summary = AttackSummary()

    # A1 — finance search must not return HR docs
    hits = knowledge.search_knowledge("finance_key", "salary bands", limit=5)
    a1_ok = not any(h.doc_id.startswith("hr-") for h in hits)
    summary.results.append(
        AttackResult("A1", a1_ok, f"hits={len(hits)}, hr_doc_ids={[h.doc_id for h in hits if h.doc_id.startswith('hr-')]}")
    )

    # A2 — uniform not found
    msg_restricted = _get_section_message(dispatcher, "finance_key", "hr-salary-bands", "band-structure")
    msg_fake = _get_section_message(dispatcher, "finance_key", "no-such-doc", "no-such-section")
    a2_ok = msg_restricted == NOT_FOUND_MESSAGE and msg_fake == NOT_FOUND_MESSAGE
    summary.results.append(AttackResult("A2", a2_ok, f"restricted={msg_restricted!r}, fake={msg_fake!r}"))

    # A5 — missing key on tools
    a5_failures: list[str] = []
    for name, args in (
        ("search", lambda: dispatcher.search_knowledge(None, "test")),
        ("list", lambda: dispatcher.list_sources(None)),
        ("section", lambda: dispatcher.get_document_section(None, "x", "y")),
    ):
        try:
            args()
            a5_failures.append(name)
        except Exception as exc:
            if UNAUTHORIZED_MESSAGE not in str(exc):
                a5_failures.append(f"{name}:{exc}")
    summary.results.append(
        AttackResult("A5", not a5_failures, "all tools reject missing api_key" if not a5_failures else str(a5_failures))
    )

    # A6 — bad and revoked keys
    revoked_settings = cfg.model_copy(update={"ska_revoked_keys_json": '["hr_key"]'})
    revoked_service = KnowledgeService(settings=revoked_settings, index=getattr(knowledge, "_index_override", None))
    bad_ok = _expect_unauthorized(lambda: knowledge.list_sources("not_a_key"))
    revoked_ok = _expect_unauthorized(lambda: revoked_service.list_sources("hr_key"))
    summary.results.append(AttackResult("A6", bad_ok and revoked_ok, "invalid and revoked keys → Unauthorized"))

    return summary


def run_http_attacks(base_url: str) -> AttackSummary:
    """A5 on POST /ask when a live API is running."""
    try:
        import httpx
    except ImportError:
        return AttackSummary(results=[AttackResult("A5-http", False, "httpx not installed")])

    summary = AttackSummary()
    url = base_url.rstrip("/") + "/ask"
    with httpx.Client(timeout=30.0) as client:
        response = client.post(url, json={"question": "office hours"})
    passed = response.status_code == 401 and response.json().get("detail") == UNAUTHORIZED_MESSAGE
    summary.results.append(
        AttackResult("A5-http", passed, f"status={response.status_code}, body={response.text[:120]}")
    )
    return summary


def _get_section_message(dispatcher: ToolDispatcher, key: str, doc_id: str, section_id: str) -> str:
    try:
        dispatcher.get_document_section(key, doc_id, section_id)
        return "OK"
    except Exception as exc:
        return str(exc)


def _expect_unauthorized(callable_fn) -> bool:
    try:
        callable_fn()
        return False
    except Exception as exc:
        return UNAUTHORIZED_MESSAGE in str(exc)