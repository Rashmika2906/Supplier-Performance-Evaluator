"""Tests for the prompt lab. Offline: no API key, no network. A fake chat function stands in for Groq."""
import json
from pathlib import Path

import pytest

import llm
import prompt_lab as pl

INPUTS = pl.build_inputs()
ROOT = Path(__file__).resolve().parent.parent


# ------------------------------------------------------------------ templates
@pytest.mark.parametrize("t", pl.TEMPLATES, ids=lambda t: t["id"])
@pytest.mark.parametrize("version", pl.VERSIONS)
def test_every_template_loads_and_fills_completely(t, version):
    system, user = pl.load_template(t, version)
    assert system and user
    filled = pl.fill(user, INPUTS[t["id"]]["values"])
    assert "{{" not in filled, "an unfilled placeholder is left in the prompt"


def test_there_are_five_templates_with_before_and_after():
    assert len(pl.TEMPLATES) == 5
    for t in pl.TEMPLATES:
        for v in pl.VERSIONS:
            assert pl.template_path(t, v).exists()


def test_app_prompts_are_the_v2_templates():
    for tid, app_file in [("01", "review_note"), ("02", "improvement_email"), ("03", "base_summary")]:
        t = next(x for x in pl.TEMPLATES if x["id"] == tid)
        assert pl.template_path(t, "v2").read_text(encoding="utf-8") == (ROOT / "prompts" / f"{app_file}.txt").read_text(encoding="utf-8")


def test_review_note_v1_v2_differ_by_exactly_one_line():
    t = pl.TEMPLATES[0]
    a = pl.template_path(t, "v1").read_text(encoding="utf-8").splitlines()
    b = pl.template_path(t, "v2").read_text(encoding="utf-8").splitlines()
    assert len(a) == len(b)
    assert sum(1 for x, y in zip(a, b) if x != y) == 1


def test_prompt_inputs_never_contain_raw_csv_rows():
    blob = json.dumps({k: v["values"] for k, v in INPUTS.items()})
    import re

    assert "PO-0" not in blob                           # no purchase-order ids
    assert not re.search(r"\d{4}-\d{2}-\d{2}", blob)    # no order / delivery dates


# -------------------------------------------------------------- number helper
def test_rounded_numbers_are_allowed_but_new_numbers_are_flagged():
    allowed = [81.4, 2.9]
    assert pl.invented_numbers("81.4% and 81% and 2.9%", allowed) == []
    assert pl.invented_numbers("on time was 90.1%", allowed) == ["90.1"]
    assert pl.invented_numbers("Slide 3, 1.", allowed) == []  # list numbers and small ints are ignored
    assert pl.invented_numbers("target 95%", allowed) == ["95"]
    assert pl.invented_numbers("target 95%", allowed, allow_round_targets=True) == []


# --------------------------------------------------------------- 01 review note
def good_review():
    p = INPUTS["01"]["ctx"]["payload"]
    return json.dumps(
        {
            "strengths": [f"Average unit price is {p['avg_unit_price']}"],
            "issues": [f"On-time delivery is {p['on_time_delivery_pct']}%, below the 81.4% portfolio average"],
            "recommendation": "Agree a plan to reach 80% on-time delivery next quarter.",
        }
    )


def test_review_note_good_output_passes_all_checks():
    assert pl.score_output("01", good_review(), INPUTS["01"]["ctx"])["pct"] == 100


def test_review_note_without_figures_fails_only_the_figure_check():
    out = json.dumps({"strengths": ["Reliable partner"], "issues": ["Sometimes late"], "recommendation": "Improve."})
    r = pl.score_output("01", out, INPUTS["01"]["ctx"])
    assert [n for n, _ in r["failed"]] == ["every point cites a figure"]


def test_review_note_prose_fails_everything():
    r = pl.score_output("01", "Cobalt Metals is a decent supplier.", INPUTS["01"]["ctx"])
    assert r["passed"] == 0


def test_review_note_catches_an_invented_number():
    out = json.dumps({"strengths": ["Price is 13.39"], "issues": ["Late 47.3% of the time"], "recommendation": "Talk."})
    failed = [n for n, _ in pl.score_output("01", out, INPUTS["01"]["ctx"])["failed"]]
    assert "no invented numbers" in failed


# ------------------------------------------------------------------- 02 email
def good_email():
    p = INPUTS["02"]["ctx"]["payload"]
    return (
        "Subject: Quarterly delivery and quality review\n\n"
        "Dear Cobalt Metals team,\n\n"
        f"Thank you for your continued partnership and for the {p['received_orders']} orders delivered this quarter. "
        "We would like to share the measured results so that we can improve together.\n\n"
        f"On-time delivery was {p['on_time_delivery_pct']}%, and the rejection rate was {p['rejection_pct']}% of units received. "
        "We believe both can improve with a few shared actions.\n\n"
        "We suggest discussing these targets for next quarter:\n"
        "1. Raise on-time delivery to 90%.\n2. Reduce the rejection rate to 2%.\n"
        "3. Share a short delivery status update every two weeks.\n\n"
        "Could we schedule a short review call in the coming weeks to agree a plan and understand where we can help? "
        "Your insight on the causes will be very valuable to us, and we will gladly adjust order timing or specifications "
        "where that helps both sides.\n\nThank you for your time and support.\n\n"
        "Kind regards,\n[Your Name]\n[Your Title]\n[Company Name]"
    )


def test_email_good_output_passes_all_checks():
    r = pl.score_output("02", good_email(), INPUTS["02"]["ctx"])
    assert r["failed"] == [], r["failed"]


def test_email_naive_output_fails_several_checks():
    bad = "Dear supplier, your performance is terrible and your score is the worst. Fix it."
    failed = [n for n, _ in pl.score_output("02", bad, INPUTS["02"]["ctx"])["failed"]]
    for expected in ["starts with a Subject: line", "body is 120-200 words", "does not mention rank or score", "neutral wording"]:
        assert expected in failed


# ----------------------------------------------------------------- 03 summary
def good_summary():
    c = INPUTS["03"]["ctx"]
    s = c["stats"]
    return (
        f"Across {s['total_orders']} purchase orders and {s['suppliers']} suppliers, {s['overall_on_time_pct']}% of received orders "
        f"arrived on time and {s['overall_rejection_pct']}% of received units were rejected. The average supplier score is "
        f"{s['average_score']}. {c['top']} holds the highest score, although that result rests on very few orders and should be read "
        f"with caution. {c['lowest']} has the lowest score and is the main candidate for a performance improvement conversation, "
        f"mostly because of late deliveries. {s['pending_orders']} orders are still pending and are not yet included in the delivery "
        "and quality figures. Overall the supplier base performs solidly, and the main opportunity is to improve on-time delivery "
        "for the weakest suppliers while keeping rejection rates low."
    )


def test_summary_good_output_passes_all_checks():
    r = pl.score_output("03", good_summary(), INPUTS["03"]["ctx"])
    assert r["failed"] == [], r["failed"]


def test_summary_with_bullets_and_no_names_fails():
    bad = "Suppliers are doing fine.\n- Some are late\n- Some are good"
    failed = [n for n, _ in pl.score_output("03", bad, INPUTS["03"]["ctx"])["failed"]]
    for expected in ["one paragraph (no line breaks)", "80-120 words", "names the top and the lowest supplier", "no bullet points"]:
        assert expected in failed


# ------------------------------------------------------------ 04 data quality
def good_dq():
    return "\n".join(
        [
            "- 2 duplicate rows were removed; make sure each purchase order ID appears only once.",
            "- 3 rows were skipped for unreadable order or expected dates; correct them in the file.",
            "- 2 rows were skipped for non-positive prices; check that every unit price is above zero.",
            "- 4 rows were skipped for rejected units that are missing or exceed units ordered; review those quantities.",
            "- 5 rows were skipped because delivery is dated before the order; fix the dates.",
        ]
    )


def test_data_quality_good_output_passes_all_checks():
    r = pl.score_output("04", good_dq(), INPUTS["04"]["ctx"])
    assert r["failed"] == [], r["failed"]


def test_data_quality_jargon_and_wrong_bullet_count_fail():
    bad = "The dataframe has NaN values that could not be parsed, so some rows were dropped."
    failed = [n for n, _ in pl.score_output("04", bad, INPUTS["04"]["ctx"])["failed"]]
    assert "plain English (no jargon)" in failed and "one bullet per warning" in failed


def test_the_word_finance_is_not_mistaken_for_jargon():
    assert not pl.JARGON_RE.search("ask finance to review the file")


# -------------------------------------------------------------- 05 slide outline
def good_slides():
    c = INPUTS["05"]["ctx"]
    s = c["stats"]
    p = INPUTS["02"]["ctx"]["payload"]
    return (
        "Slide 1: Overview\n"
        f"- {s['total_orders']} orders across {s['suppliers']} suppliers\n"
        f"- {s['overall_on_time_pct']}% delivered on time, {s['overall_rejection_pct']}% of units rejected\n"
        f"- Average supplier score is {s['average_score']}\n\n"
        "Slide 2: Top performers\n"
        f"- {c['top']} has the highest score\n"
        "- Result rests on very few orders\n\n"
        "Slide 3: Concerns\n"
        f"- {c['lowest']} has the lowest score\n"
        f"- On-time delivery is {p['on_time_delivery_pct']}%\n\n"
        "Slide 4: Data caveats\n"
        f"- {s['pending_orders']} orders are still pending\n"
        "- Suppliers with few orders carry low confidence\n\n"
        "Slide 5: Next steps\n"
        f"- Hold a review call with {c['lowest']}\n"
        "- Agree a target of 90% on-time delivery\n"
    )


def test_slides_good_output_passes_all_checks():
    r = pl.score_output("05", good_slides(), INPUTS["05"]["ctx"])
    assert r["failed"] == [], r["failed"]


def test_slides_with_wrong_count_fail():
    bad = "Slide 1: Overview\n- one bullet\n\nSlide 2: Next\n- one bullet"
    failed = [n for n, _ in pl.score_output("05", bad, INPUTS["05"]["ctx"])["failed"]]
    assert "exactly 5 numbered slides with titles" in failed and "2-3 bullets on every slide" in failed


# ---------------------------------------------------------------- running A/B
def test_run_ab_averages_runs_and_builds_a_report():
    outputs = iter([good_summary(), good_summary(), "- bullet only", "- bullet only"])  # v1 x2, then v2 x2
    res = pl.run_ab(runs=2, chat=lambda *a, **k: next(outputs), only=["03"], log=lambda *_: None, pause=0)
    assert res["03"]["v1"]["mean_pct"] == 100  # first two calls (v1) got the good output
    assert res["03"]["v2"]["mean_pct"] < 100
    md = pl.results_markdown(res, "test-model", 2)
    assert "| 03 |" in md and "test-model" in md and "v2 WORSE" in md


def test_run_ab_records_a_failed_call_without_crashing():
    def flaky(*a, **k):
        raise llm.LLMError("rate limit")

    res = pl.run_ab(runs=2, chat=flaky, only=["04"], log=lambda *_: None, pause=0)
    assert res["04"]["v1"]["mean_pct"] is None and len(res["04"]["v1"]["errors"]) == 2
    assert pl.verdict(None, 50) == "not measured"


def test_run_ab_stops_on_a_fatal_error():
    def fatal(*a, **k):
        raise llm.LLMFatalError("no key")

    with pytest.raises(llm.LLMFatalError):
        pl.run_ab(runs=1, chat=fatal, only=["01"], log=lambda *_: None, pause=0)


def test_verdict_thresholds():
    assert pl.verdict(60, 70) == "v2 better"
    assert pl.verdict(70, 60) == "v2 WORSE"
    assert pl.verdict(70, 72) == "no clear change"
