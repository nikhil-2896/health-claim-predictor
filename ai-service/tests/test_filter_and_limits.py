import json

from app.llm import GeminiClient, LlmBusy, _no_retry_quota, _retry_delay
from app.rule_extractor import extract_rules, is_relevant


def clause(text, section=None, index=1):
    return {"index": index, "label": None, "section": section, "page": 1, "text": text}


def test_definitions_are_skipped_even_with_keywords():
    assert not is_relevant(clause("“Co-Payment” means the agreed share of the claim.", "DEFINITIONS"))


def test_exclusion_section_clauses_are_always_relevant():
    assert is_relevant(clause("Treatment outside India.", "EXCLUSIONS"))


def test_room_rent_clause_is_relevant():
    assert is_relevant(clause("Room rent is limited to 1% of the sum insured per day.", "SCOPE OF COVER"))


def test_sum_insured_percentage_limit_is_relevant():
    assert is_relevant(clause("Ayurvedic treatment is covered up to 15% of Sum Insured.", "SCOPE OF COVER"))


def test_plain_administrative_clause_is_not_relevant():
    assert not is_relevant(clause("The Insurer will communicate with the Proposer by email.", "GENERAL CONDITIONS"))


class FakeResponse:
    def __init__(self, text="", headers=None):
        self.text = text
        self.headers = headers or {}


def test_retry_delay_uses_retry_after_header():
    assert _retry_delay(FakeResponse(headers={"retry-after": "12"}), 0) == 12.0


def test_retry_delay_is_capped():
    assert _retry_delay(FakeResponse(headers={"retry-after": "500"}), 0) == 90.0


def test_retry_delay_reads_google_retry_info_from_body():
    assert _retry_delay(FakeResponse(text='{"retryDelay": "34s"}'), 0) == 35.0


def test_retry_delay_falls_back_to_exponential_backoff():
    assert _retry_delay(FakeResponse(), 0) == 5.0
    assert _retry_delay(FakeResponse(), 1) == 10.0


def test_daily_quota_and_zero_limit_are_not_retried():
    assert _no_retry_quota("GenerateRequestsPerDayPerProjectPerModel-FreeTier")
    assert _no_retry_quota("Quota exceeded for metric ..., limit: 0, model: x")
    assert not _no_retry_quota("GenerateRequestsPerMinutePerProjectPerModel-FreeTier")


class FakeHttp:
    def __init__(self, status_code, text="", data=None):
        self.status_code = status_code
        self.text = text
        self.headers = {}
        self._data = data or {}

    def json(self):
        return self._data


def test_client_falls_back_to_second_model_when_first_is_out_of_quota(monkeypatch):
    calls = []

    def fake_post(url, json, headers, timeout):
        calls.append(url)
        if "model-a" in url:
            return FakeHttp(429, "Quota exceeded GenerateRequestsPerDayPerProjectPerModel-FreeTier")
        return FakeHttp(200, data={"candidates": [{"content": {"parts": [{"text": '{"rules": []}'}]}}]})

    monkeypatch.setattr("app.llm.httpx.post", fake_post)
    client = GeminiClient(api_key="k", model="model-a", fallback_models=["model-b"], min_interval=0)

    assert client.generate_json("s", "u", {}) == '{"rules": []}'
    assert len(calls) == 2


class BusyLlm:
    def __init__(self):
        self.calls = 0

    def generate_json(self, system_prompt, user_prompt, schema):
        self.calls += 1
        raise LlmBusy("quota exhausted")


def test_extraction_stops_early_when_provider_is_busy():
    clauses = [
        clause("17. Co-pay: Insured shall bear 10% of the admissible claim amount in non-network hospitals.", "BENEFITS", 1),
        clause("Room rent is limited to 1% of the sum insured per day for a normal room category.", "BENEFITS", 2),
    ]
    llm = BusyLlm()
    result = extract_rules(clauses, llm, max_batch_chars=100)

    assert result.batches == 2
    assert llm.calls == 1
    assert any("stopped early" in e for e in result.errors)