"""Tests for AI-output validation and error handling. The Groq call is faked,
so these run offline and need no API key."""
import pandas as pd
import pytest

import llm
import scoring


def sample_card():
    rows = [
        ["P1", "Alpha", "2026-01-01", "2026-01-10", "2026-01-10", 100, 2, 10.0],
        ["P2", "Alpha", "2026-01-05", "2026-01-20", "2026-01-23", 200, 4, 10.0],
        ["P3", "Alpha", "2026-01-20", "2026-02-01", "2026-01-31", 100, 0, 12.0],
        ["P4", "Beta", "2026-01-02", "2026-01-15", "2026-01-20", 100, 10, 9.0],
        ["P5", "Beta", "2026-01-20", "2026-02-01", "2026-02-01", 100, 10, 9.0],
        ["P6", "Beta", "2026-01-25", "2026-02-10", "2026-02-12", 100, 8, 9.0],
    ]
    clean, _ = scoring.validate_and_clean(pd.DataFrame(rows, columns=scoring.REQUIRED_COLUMNS))
    card = scoring.compute_scorecard(clean)
    return clean, card, scoring.overall_stats(clean, card)


GOOD_JSON = '{"strengths": ["On-time rate is 66.7%"], "issues": [], "recommendation": "Keep monitoring."}'
GOOD_EMAIL = "Subject: Quarterly performance review\n\n" + "Dear team, " * 30


def test_valid_review_json_parses():
    out = llm.parse_review_json(GOOD_JSON)
    assert out["strengths"] == ["On-time rate is 66.7%"]


def test_review_json_with_code_fences_parses():
    assert llm.parse_review_json("```json\n" + GOOD_JSON + "\n```")["issues"] == []


@pytest.mark.parametrize(
    "bad",
    [
        "not json at all",
        "[1, 2, 3]",
        '{"strengths": "oops", "issues": [], "recommendation": "x"}',
        '{"strengths": [], "issues": [], "recommendation": "x"}',
        '{"strengths": ["a"], "issues": []}',
    ],
)
def test_invalid_review_json_rejected(bad):
    with pytest.raises(llm.InvalidAIOutput):
        llm.parse_review_json(bad)


def test_email_needs_subject_and_neutral_tone():
    assert llm.validate_email(GOOD_EMAIL).startswith("Subject:")
    with pytest.raises(llm.InvalidAIOutput):
        llm.validate_email("Dear supplier, " * 20)
    with pytest.raises(llm.InvalidAIOutput):
        llm.validate_email(GOOD_EMAIL + " This is unacceptable.")


def test_summary_is_collapsed_to_one_paragraph():
    out = llm.validate_summary("First line of the summary.\n\nSecond paragraph that keeps going for a while longer.")
    assert "\n" not in out


def test_payload_contains_only_needed_fields_not_raw_rows():
    _, card, _ = sample_card()
    payload = llm.supplier_payload(card.iloc[0])
    assert "po_id" not in payload and "order_date" not in payload
    assert payload["supplier"] == "Alpha"


def test_bad_output_is_retried_once_then_works(monkeypatch):
    _, card, stats = sample_card()
    replies = iter(["garbage", GOOD_JSON])
    monkeypatch.setattr(llm, "_chat", lambda *a, **k: next(replies))
    assert llm.generate_review_note(card.iloc[0], stats)["recommendation"] == "Keep monitoring."


def test_bad_output_twice_raises_invalid_output(monkeypatch):
    _, card, stats = sample_card()
    monkeypatch.setattr(llm, "_chat", lambda *a, **k: "garbage")
    with pytest.raises(llm.InvalidAIOutput):
        llm.generate_review_note(card.iloc[0], stats)


def test_missing_api_key_is_a_fatal_clear_error(monkeypatch):
    monkeypatch.setattr(llm, "get_api_key", lambda: None)
    with pytest.raises(llm.LLMFatalError, match="GROQ_API_KEY"):
        llm._chat("s", "u")


def test_markdown_download_handles_errors_and_notes():
    _, card, _ = sample_card()
    notes = {"Alpha": llm.parse_review_json(GOOD_JSON), "Beta": "Could not generate a note: rate limit"}
    md = llm.notes_to_markdown(card, notes, "test-model")
    assert "Alpha" in md and "Could not generate a note" in md and "test-model" in md
