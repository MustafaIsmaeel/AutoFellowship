"""Provider-agnostic LLM REST client (Gemini, OpenAI, Anthropic, Ollama)."""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from typing import Any

from autofellowship.config import AppConfig


class LLMError(RuntimeError):
    """Raised when an LLM request fails or is misconfigured."""


def _post_json(url: str, payload: dict[str, Any], headers: dict[str, str] | None = None) -> dict[str, Any]:
    body = json.dumps(payload).encode("utf-8")
    req_headers = {
        "User-Agent": "AutoFellowship/0.1 (https://github.com/MustafaIsmaeel/AutoFellowship)",
        "Content-Type": "application/json",
        "Accept": "application/json",
    }
    if headers:
        req_headers.update(headers)
    req = urllib.request.Request(url, data=body, headers=req_headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=60.0) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
            parsed = json.loads(raw)
            return parsed if isinstance(parsed, dict) else {"data": parsed}
    except urllib.error.HTTPError as exc:
        detail = ""
        try:
            detail = exc.read().decode("utf-8", errors="replace")[:400]
        except Exception:
            pass
        raise LLMError(f"HTTP {exc.code} from {url}: {detail}") from exc
    except (urllib.error.URLError, TimeoutError, OSError, json.JSONDecodeError) as exc:
        raise LLMError(f"Request failed for {url}: {exc}") from exc


class LLMClient:
    """Zero-SDK REST client supporting Gemini, OpenAI, Anthropic, and Ollama."""

    def __init__(self, config: AppConfig, post_fn: Any | None = None) -> None:
        self.config = config
        self._post = post_fn or _post_json

    @property
    def provider(self) -> str:
        return self.config.llm_provider.lower()

    @property
    def model(self) -> str:
        return self.config.resolved_model

    def generate(self, system_prompt: str, user_prompt: str, *, temperature: float = 0.35) -> str:
        p = self.provider
        if p == "gemini":
            if not self.config.gemini_api_key:
                raise LLMError("GEMINI_API_KEY is not set.")
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent"
            resp = self._post(
                url,
                {
                    "system_instruction": {"parts": [{"text": system_prompt}]},
                    "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
                    "generationConfig": {"temperature": temperature},
                },
                {"x-goog-api-key": self.config.gemini_api_key},
            )
            candidates = resp.get("candidates") or []
            parts = ((candidates[0].get("content") or {}).get("parts") or []) if candidates else []
            text = "".join(str(x.get("text") or "") for x in parts).strip()
            if not text:
                raise LLMError("Gemini returned an empty response.")
            return text

        if p == "openai":
            if not self.config.openai_api_key:
                raise LLMError("OPENAI_API_KEY is not set.")
            resp = self._post(
                "https://api.openai.com/v1/chat/completions",
                {
                    "model": self.model,
                    "temperature": temperature,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                },
                {"Authorization": f"Bearer {self.config.openai_api_key}"},
            )
            choices = resp.get("choices") or []
            text = str((choices[0].get("message") or {}).get("content") or "").strip() if choices else ""
            if not text:
                raise LLMError("OpenAI returned an empty response.")
            return text

        if p == "anthropic":
            if not self.config.anthropic_api_key:
                raise LLMError("ANTHROPIC_API_KEY is not set.")
            resp = self._post(
                "https://api.anthropic.com/v1/messages",
                {
                    "model": self.model,
                    "max_tokens": 2048,
                    "temperature": temperature,
                    "system": system_prompt,
                    "messages": [{"role": "user", "content": user_prompt}],
                },
                {"x-api-key": self.config.anthropic_api_key, "anthropic-version": "2023-06-01"},
            )
            content = resp.get("content") or []
            text = "".join(
                str(b.get("text") or "")
                for b in content
                if isinstance(b, dict) and b.get("type") == "text"
            ).strip()
            if not text:
                raise LLMError("Anthropic returned an empty response.")
            return text

        if p == "ollama":
            url = f"{self.config.ollama_base_url.rstrip('/')}/api/chat"
            resp = self._post(
                url,
                {
                    "model": self.model,
                    "stream": False,
                    "options": {"temperature": temperature},
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                },
                {},
            )
            text = str((resp.get("message") or {}).get("content") or "").strip()
            if not text:
                raise LLMError("Ollama returned an empty response.")
            return text

        raise LLMError(
            f"Unsupported or offline provider '{p}'. "
            "Set AUTOFELLOWSHIP_LLM_PROVIDER to gemini, openai, anthropic, or ollama."
        )
