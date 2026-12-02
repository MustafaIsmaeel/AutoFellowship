"""Environment configuration loader (zero external dependencies)."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

DEFAULT_MODELS: dict[str, str] = {
    "gemini": "gemini-2.5-flash",
    "openai": "gpt-4o-mini",
    "anthropic": "claude-3-5-sonnet-latest",
    "ollama": "llama3.1",
    "offline": "deterministic-blueprint",
}


def load_dotenv(env_path: Path | None = None) -> dict[str, str]:
    loaded: dict[str, str] = {}
    candidate = env_path or (Path.cwd() / ".env")
    if not candidate.is_file():
        return loaded
    for raw_line in candidate.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        value = value.strip()
        if (value.startswith('"') and value.endswith('"')) or (
            value.startswith("'") and value.endswith("'")
        ):
            value = value[1:-1]
        if key and key not in os.environ:
            os.environ[key] = value
            loaded[key] = value
    return loaded


@dataclass(slots=True)
class AppConfig:
    llm_provider: str = "offline"
    llm_model: str = ""
    gemini_api_key: str = ""
    openai_api_key: str = ""
    anthropic_api_key: str = ""
    ollama_base_url: str = "http://localhost:11434"
    recommender_lead_days: int = 28

    @property
    def resolved_model(self) -> str:
        if self.llm_model:
            return self.llm_model
        return DEFAULT_MODELS.get(self.llm_provider.lower(), "deterministic-blueprint")

    @classmethod
    def from_env(cls, env_path: Path | None = None) -> "AppConfig":
        load_dotenv(env_path)
        provider = os.environ.get("AUTOFELLOWSHIP_LLM_PROVIDER", "").strip().lower()
        if not provider:
            if os.environ.get("GEMINI_API_KEY"):
                provider = "gemini"
            elif os.environ.get("OPENAI_API_KEY"):
                provider = "openai"
            elif os.environ.get("ANTHROPIC_API_KEY"):
                provider = "anthropic"
            else:
                provider = "offline"

        raw_days = os.environ.get("AUTOFELLOWSHIP_RECOMMENDER_LEAD_DAYS", "").strip()
        try:
            lead_days = int(raw_days) if raw_days else 28
        except ValueError:
            lead_days = 28

        return cls(
            llm_provider=provider,
            llm_model=os.environ.get("AUTOFELLOWSHIP_LLM_MODEL", "").strip(),
            gemini_api_key=os.environ.get("GEMINI_API_KEY", "").strip(),
            openai_api_key=os.environ.get("OPENAI_API_KEY", "").strip(),
            anthropic_api_key=os.environ.get("ANTHROPIC_API_KEY", "").strip(),
            ollama_base_url=os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434").strip(),
            recommender_lead_days=lead_days,
        )
