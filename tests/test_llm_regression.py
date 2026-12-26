"""Regression tests that guard the real bugs found while building the app (see ai_coding/README.md).
The model-name and token-room tests fail on the first version of llm.py; the others lock in the clear error messages.
A fake `groq` module is used, so no key or network is needed."""
import sys
import types

import pytest

import llm


def install_fake_groq(monkeypatch, content="ok", fail=None):
    """fail: function(fake_module) -> exception the fake client should raise."""
    calls = {}

    class FakeGroq:
        def __init__(self, **kwargs):
            self.chat = types.SimpleNamespace(completions=types.SimpleNamespace(create=self._create))

        def _create(self, **kwargs):
            calls.update(kwargs)
            if fail is not None:
                raise fail(fake)
            msg = types.SimpleNamespace(content=content)
            return types.SimpleNamespace(choices=[types.SimpleNamespace(message=msg)])

    fake = types.ModuleType("groq")
    fake.Groq = FakeGroq
    for name in ["AuthenticationError", "RateLimitError", "APIConnectionError"]:
        setattr(fake, name, type(name, (Exception,), {}))

    class APIStatusError(Exception):
        def __init__(self, status_code):
            super().__init__(f"status {status_code}")
            self.status_code = status_code

    fake.APIStatusError = APIStatusError
    monkeypatch.setitem(sys.modules, "groq", fake)
    monkeypatch.setattr(llm, "get_api_key", lambda: "fake-key")
    return calls, fake


def test_bug1_default_model_is_not_the_retired_one():
    # llama-3.3-70b-versatile gave HTTP 404 after Groq retired it on 16 Aug 2026
    assert llm.DEFAULT_MODEL != "llama-3.3-70b-versatile"
    assert llm.DEFAULT_MODEL == "openai/gpt-oss-120b"


def test_bug1_a_404_becomes_a_clear_message_that_names_the_fix(monkeypatch):
    install_fake_groq(monkeypatch, fail=lambda g: g.APIStatusError(404))
    with pytest.raises(llm.LLMError, match="404") as info:
        llm._chat("s", "u")
    assert "GROQ_MODEL" in str(info.value)


def test_bug2_reasoning_models_get_enough_token_room(monkeypatch):
    # With max_tokens=400-700 the hidden "thinking" used the whole budget -> empty answer
    calls, _ = install_fake_groq(monkeypatch)
    assert llm._chat("s", "u", max_tokens=400) == "ok"
    assert calls["max_tokens"] >= 4000
    assert calls["extra_body"] == {"reasoning_effort": "low"}


def test_bug2_a_bigger_request_is_never_shrunk(monkeypatch):
    calls, _ = install_fake_groq(monkeypatch)
    llm._chat("s", "u", max_tokens=9000)
    assert calls["max_tokens"] == 9000


def test_bug2_an_empty_answer_is_reported_not_shown_as_blank(monkeypatch):
    install_fake_groq(monkeypatch, content="   ")
    with pytest.raises(llm.InvalidAIOutput, match="empty"):
        llm._chat("s", "u")


def test_bug3_wrong_key_is_a_fatal_clear_message(monkeypatch):
    install_fake_groq(monkeypatch, fail=lambda g: g.AuthenticationError("bad key"))
    with pytest.raises(llm.LLMFatalError, match="rejected the API key"):
        llm._chat("s", "u")
