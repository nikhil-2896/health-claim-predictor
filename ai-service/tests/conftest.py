import pytest


@pytest.fixture(autouse=True)
def _no_llm_cache(monkeypatch):
    monkeypatch.setattr("app.config.LLM_CACHE_DIR", "")