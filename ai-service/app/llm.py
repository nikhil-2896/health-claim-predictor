import hashlib
import json
import re
import time
from pathlib import Path

import httpx
from pydantic import BaseModel

from app import config


class LlmError(Exception):
    """Raised when the LLM provider fails or returns something unusable."""


class LlmBusy(LlmError):
    """Rate limit, quota or overload: a later retry or another model may work."""


def pydantic_schema(model: type[BaseModel]) -> dict:
    """JSON schema of a Pydantic model with $ref/$defs inlined (simplest form for the API)."""
    schema = model.model_json_schema()
    defs = schema.pop("$defs", {})

    def resolve(node):
        if isinstance(node, dict):
            ref = node.get("$ref")
            if isinstance(ref, str) and ref.startswith("#/$defs/"):
                return resolve(defs[ref.split("/")[-1]])
            return {k: resolve(v) for k, v in node.items()}
        if isinstance(node, list):
            return [resolve(v) for v in node]
        return node

    return resolve(schema)


_RETRY_DELAY_RE = re.compile(r'"retryDelay"\s*:\s*"(\d+(?:\.\d+)?)s"')
_MAX_WAIT_SECONDS = 90.0


def _retry_delay(response, attempt: int) -> float:
    """Seconds to wait before retrying: the server's hint if present, else exponential backoff."""
    header = response.headers.get("retry-after")
    if header and header.strip().isdigit():
        return min(float(header), _MAX_WAIT_SECONDS)
    match = _RETRY_DELAY_RE.search(response.text)
    if match:
        return min(float(match.group(1)) + 1, _MAX_WAIT_SECONDS)
    return min(5.0 * 2 ** attempt, 60.0)


def _no_retry_quota(text: str) -> bool:
    """True when waiting a few seconds cannot help (daily quota used up, or a zero limit)."""
    lowered = text.lower()
    return "perday" in lowered or "per day" in lowered or "limit: 0" in lowered


class GeminiClient:
    """Calls Gemini generateContent and returns the JSON text of the answer."""

    def __init__(self, api_key: str | None = None, model: str | None = None,
                 base_url: str | None = None, timeout: float = 90.0, max_retries: int = 2,
                 fallback_models: list[str] | None = None, min_interval: float | None = None,
                 cache_dir: str | None = None):
        self.api_key = api_key or config.GEMINI_API_KEY
        primary = model or config.GEMINI_MODEL
        fallbacks = config.GEMINI_FALLBACK_MODELS if fallback_models is None else fallback_models
        self.models = [primary] + [m for m in fallbacks if m != primary]
        self.base_url = (base_url or config.GEMINI_BASE_URL).rstrip("/")
        self.timeout = timeout
        self.max_retries = max_retries
        self.min_interval = config.LLM_MIN_INTERVAL_SECONDS if min_interval is None else min_interval
        self.cache_dir = config.LLM_CACHE_DIR if cache_dir is None else cache_dir
        self.http_calls = 0
        self.cache_hits = 0
        self._last_call = 0.0

    @property
    def model(self) -> str:
        return self.models[0]

    def generate_json(self, system_prompt: str, user_prompt: str, schema: dict) -> str:
        cache_file = self._cache_file(system_prompt, user_prompt, schema)
        if cache_file is not None and cache_file.exists():
            self.cache_hits += 1
            return cache_file.read_text(encoding="utf-8")

        if not self.api_key:
            raise LlmError("GEMINI_API_KEY is not set")

        body = {
            "systemInstruction": {"parts": [{"text": system_prompt}]},
            "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
            "generationConfig": {
                "responseMimeType": "application/json",
                "responseJsonSchema": schema,
            },
        }

        last_busy: LlmBusy | None = None
        for model in self.models:
            try:
                text = self._generate(model, body)
            except LlmBusy as exc:
                last_busy = exc
                continue
            self._store(cache_file, text)
            return text
        raise last_busy  # type: ignore[misc]  # models is never empty

    def _generate(self, model: str, body: dict) -> str:
        url = f"{self.base_url}/models/{model}:generateContent"
        headers = {"x-goog-api-key": self.api_key}
        problem = "unknown error"
        delay = 5.0

        for attempt in range(self.max_retries + 1):
            self._pace()
            self.http_calls += 1
            try:
                response = httpx.post(url, json=body, headers=headers, timeout=self.timeout)
            except httpx.HTTPError as exc:
                problem = f"network error ({exc.__class__.__name__})"
                delay = 5.0 * 2 ** attempt
            else:
                if response.status_code == 200:
                    return self._text(response.json())
                snippet = " ".join(response.text.split())[:300]
                if response.status_code == 429 and _no_retry_quota(response.text):
                    raise LlmBusy(f"{model}: quota exhausted or unavailable for this key: {snippet}")
                if response.status_code in (429, 500, 502, 503, 504):
                    problem = f"HTTP {response.status_code}: {snippet}"
                    delay = _retry_delay(response, attempt)
                else:
                    raise LlmError(f"{model}: HTTP {response.status_code}: {snippet}")
            if attempt < self.max_retries:
                time.sleep(delay)

        raise LlmBusy(f"{model}: failed after retries ({problem})")

    def _pace(self) -> None:
        wait = self.min_interval - (time.monotonic() - self._last_call)
        if wait > 0:
            time.sleep(wait)
        self._last_call = time.monotonic()

    def _cache_file(self, system_prompt: str, user_prompt: str, schema: dict) -> Path | None:
        if not self.cache_dir:
            return None
        payload = json.dumps([system_prompt, user_prompt, schema], sort_keys=True, ensure_ascii=False)
        digest = hashlib.sha256(payload.encode("utf-8")).hexdigest()
        return Path(self.cache_dir) / f"{digest}.json"

    @staticmethod
    def _store(cache_file: Path | None, text: str) -> None:
        """Only valid JSON is cached, and a cache problem never breaks a request."""
        if cache_file is None:
            return
        try:
            json.loads(text)
            cache_file.parent.mkdir(parents=True, exist_ok=True)
            cache_file.write_text(text, encoding="utf-8")
        except (ValueError, OSError):
            pass

    @staticmethod
    def _text(data: dict) -> str:
        candidates = data.get("candidates") or []
        if not candidates:
            raise LlmError(f"Gemini returned no candidates: {data.get('promptFeedback')}")
        candidate = candidates[0]
        if candidate.get("finishReason") == "MAX_TOKENS":
            raise LlmError("Gemini output was cut off (MAX_TOKENS); use smaller batches")
        parts = (candidate.get("content") or {}).get("parts") or []
        text = "".join(p.get("text", "") for p in parts if not p.get("thought"))
        if not text.strip():
            raise LlmError(f"Gemini returned empty text (finishReason={candidate.get('finishReason')})")
        return text