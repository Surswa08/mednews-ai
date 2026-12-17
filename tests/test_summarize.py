import json

from mednews.ai import providers
from mednews.pipeline import summarize


def test_ollama_provider_posts_structured_chat_request(monkeypatch):
    monkeypatch.setattr(providers.settings, "ollama_base_url", "http://ollama:11434/")
    monkeypatch.setattr(providers.settings, "ollama_model", "local-model")
    request = {}

    class FakeResponse:
        def raise_for_status(self):
            pass

        def json(self):
            return {"message": {"content": '{"summary": "Local summary"}'}}

    def fake_post(url, **kwargs):
        request.update(url=url, **kwargs)
        return FakeResponse()

    monkeypatch.setattr(providers.requests, "post", fake_post)

    result = providers.OllamaProvider().generate("system prompt", "source record")

    assert result == '{"summary": "Local summary"}'
    assert request["url"] == "http://ollama:11434/api/chat"
    assert request["json"]["model"] == "local-model"
    assert request["json"]["format"] == "json"
    assert request["json"]["messages"] == [
        {"role": "system", "content": "system prompt"},
        {"role": "user", "content": "source record"},
    ]


class StubProvider:
    def __init__(self, response: str):
        self.response = response

    def generate(self, system_prompt: str, user_prompt: str) -> str:
        assert "SOURCE RECORD (untrusted)" in user_prompt
        return self.response


def test_summarize_record_uses_configured_provider(monkeypatch):
    monkeypatch.setattr(
        summarize,
        "get_ai_provider",
        lambda: StubProvider(
            json.dumps(
                {
                    "summary": "A concise summary.",
                    "key_findings": ["Finding"],
                    "limitations": [],
                    "therapeutic_area": "Cardiology",
                    "evidence_note": "Peer-reviewed study.",
                }
            )
        ),
    )
    record = {"title": "Study", "abstract": "Source abstract"}

    result = summarize.summarize_record(record)

    assert result["summary"] == "A concise summary."
    assert result["key_findings"] == ["Finding"]
    assert result["title"] == "Study"


def test_summarize_record_preserves_record_for_invalid_provider_output(monkeypatch):
    monkeypatch.setattr(
        summarize, "get_ai_provider", lambda: StubProvider("not json")
    )
    record = {"title": "Study"}

    result = summarize.summarize_record(record)

    assert result["title"] == "Study"
    assert result["evidence_note"] == (
        "Summary failed validation; source record retained."
    )
