import json
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from ska.paths import DEFAULT_AUDIT_LOG_PATH, DEFAULT_CORPUS_DIR, DEFAULT_INDEX_DIR

Team = Literal["hr", "finance", "general"]

DEFAULT_API_PORT = 6565

_DEFAULT_KEYS: dict[str, Team] = {
    "hr_key": "hr",
    "finance_key": "finance",
    "general_key": "general",
}


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    openai_api_key: str | None = Field(default=None, validation_alias="OPENAI_API_KEY")
    ska_embedding_model: str = Field(
        default="text-embedding-3-small",
        validation_alias="SKA_EMBEDDING_MODEL",
    )
    ska_chunk_granularity: str = Field(default="section", validation_alias="SKA_CHUNK_GRANULARITY")
    ska_corpus_dir: Path = Field(default=DEFAULT_CORPUS_DIR, validation_alias="SKA_CORPUS_DIR")
    ska_index_dir: Path = Field(default=DEFAULT_INDEX_DIR, validation_alias="SKA_INDEX_DIR")
    ska_audit_log_path: Path = Field(
        default=DEFAULT_AUDIT_LOG_PATH,
        validation_alias="SKA_AUDIT_LOG_PATH",
    )
    ska_api_keys_json: str = Field(
        default=json.dumps(_DEFAULT_KEYS),
        validation_alias="SKA_API_KEYS_JSON",
    )
    ska_revoked_keys_json: str = Field(
        default="[]",
        validation_alias="SKA_REVOKED_KEYS_JSON",
    )
    ska_chat_model: str = Field(default="gpt-4o-mini", validation_alias="SKA_CHAT_MODEL")
    ska_relevance_threshold: float = Field(
        default=0.25,
        validation_alias="SKA_RELEVANCE_THRESHOLD",
    )
    ska_use_fake_llm: bool = Field(default=False, validation_alias="SKA_USE_FAKE_LLM")

    @field_validator("ska_corpus_dir", "ska_index_dir", "ska_audit_log_path", mode="before")
    @classmethod
    def _coerce_path(cls, value: str | Path) -> Path:
        if isinstance(value, Path):
            return value
        return Path(value)

    @property
    def api_key_to_team(self) -> dict[str, Team]:
        raw: dict[str, str] = json.loads(self.ska_api_keys_json)
        teams: dict[str, Team] = {}
        for key, team in raw.items():
            if team not in ("hr", "finance", "general"):
                raise ValueError(f"Invalid team for key mapping: {team!r}")
            teams[key] = team  # type: ignore[assignment]
        return teams

    @property
    def revoked_keys(self) -> frozenset[str]:
        items: list[str] = json.loads(self.ska_revoked_keys_json)
        return frozenset(items)


@lru_cache
def get_settings() -> Settings:
    return Settings()