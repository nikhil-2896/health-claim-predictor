from app.llm import GeminiClient


class FakeHttp:
    status_code = 200
    text = ""
    headers: dict = {}

    def __init__(self, answer):
        self._answer = answer

    def json(self):
        return {"candidates": [{"content": {"parts": [{"text": self._answer}]}}]}


def make_client(tmp_path):
    return GeminiClient(api_key="k", model="m", fallback_models=[], min_interval=0, cache_dir=str(tmp_path))


def test_second_identical_call_is_served_from_cache(monkeypatch, tmp_path):
    calls = []

    def fake_post(url, json, headers, timeout):
        calls.append(url)
        return FakeHttp('{"rules": []}')

    monkeypatch.setattr("app.llm.httpx.post", fake_post)
    client = make_client(tmp_path)

    assert client.generate_json("s", "u", {"type": "object"}) == '{"rules": []}'
    assert client.generate_json("s", "u", {"type": "object"}) == '{"rules": []}'
    assert len(calls) == 1
    assert client.cache_hits == 1


def test_different_prompt_is_not_served_from_cache(monkeypatch, tmp_path):
    calls = []

    def fake_post(url, json, headers, timeout):
        calls.append(url)
        return FakeHttp('{"rules": []}')

    monkeypatch.setattr("app.llm.httpx.post", fake_post)
    client = make_client(tmp_path)

    client.generate_json("s", "first prompt", {})
    client.generate_json("s", "second prompt", {})
    assert len(calls) == 2


def test_invalid_json_answer_is_not_cached(monkeypatch, tmp_path):
    calls = []

    def fake_post(url, json, headers, timeout):
        calls.append(url)
        return FakeHttp("this is not json")

    monkeypatch.setattr("app.llm.httpx.post", fake_post)
    client = make_client(tmp_path)

    client.generate_json("s", "u", {})
    client.generate_json("s", "u", {})
    assert len(calls) == 2