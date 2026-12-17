"""Automated tests for scoring.py (no network, no API key needed)."""
import io
from pathlib import Path

import pandas as pd
import pytest

import scoring

COLS = scoring.REQUIRED_COLUMNS
SAMPLE = Path(__file__).resolve().parent.parent / "data" / "purchase_orders.csv"


def make_df(rows):
    return pd.DataFrame(rows, columns=COLS)


# Tiny fixture used for the hand-verified checks (see README "Hand verification")
HAND_ROWS = [
    # Alpha: 4 received orders
    ["PO1", "Alpha", "2026-01-01", "2026-01-10", "2026-01-10", 100, 2, 10.0],  # on time (same day)
    ["PO2", "Alpha", "2026-01-05", "2026-01-20", "2026-01-23", 200, 4, 10.0],  # 3 days late
    ["PO3", "Alpha", "2026-01-20", "2026-02-01", "2026-01-31", 100, 0, 12.0],  # early
    ["PO4", "Alpha", "2026-01-30", "2026-02-10", "2026-02-10", 100, 4, 10.0],  # on time
    # Beta: 2 received + 1 pending
    ["PO5", "Beta", "2026-01-02", "2026-01-15", "2026-01-20", 100, 10, 9.0],  # late
    ["PO6", "Beta", "2026-01-20", "2026-02-01", "2026-02-01", 100, 10, 9.0],  # on time
    ["PO7", "Beta", "2026-02-10", "2026-03-01", None, 50, None, 9.0],  # not yet received
]


def card_for(rows):
    clean, _ = scoring.validate_and_clean(make_df(rows))
    return scoring.compute_scorecard(clean), clean


# ---------------------------------------------------------------- validation
def test_missing_column_gives_clear_error():
    bad = make_df(HAND_ROWS).drop(columns=["unit_price"])
    with pytest.raises(scoring.DataValidationError, match="unit_price"):
        scoring.validate_and_clean(bad)


def test_empty_file_gives_clear_error():
    with pytest.raises(scoring.DataValidationError, match="empty"):
        scoring.validate_and_clean(pd.DataFrame(columns=COLS))


def test_bad_rows_are_skipped_with_warning():
    rows = HAND_ROWS + [
        ["PO8", "Alpha", "2026-02-01", "2026-02-10", "2026-02-10", 100, 150, 10.0],  # rejected > ordered
        ["PO9", "Alpha", "not-a-date", "2026-02-10", "2026-02-10", 100, 1, 10.0],  # bad date
    ]
    clean, warnings = scoring.validate_and_clean(make_df(rows))
    assert len(clean) == len(HAND_ROWS)
    assert len(warnings) == 2


def test_duplicate_po_removed():
    rows = HAND_ROWS + [HAND_ROWS[0]]
    clean, warnings = scoring.validate_and_clean(make_df(rows))
    assert len(clean) == len(HAND_ROWS)
    assert any("duplicate" in w for w in warnings)


# ------------------------------------------------------ hand-verified scores
def test_hand_verified_alpha():
    # on-time 3/4 = 0.75 ; rejection 10/500 = 0.02 ; avg price 10.5 ; cheapest 9.0
    # cost = 9/10.5 = 0.857142857 ; score = 100*(0.4*0.75+0.35*0.98+0.25*0.857142857) = 85.7286
    card, _ = card_for(HAND_ROWS)
    a = card.set_index("supplier").loc["Alpha"]
    assert a["on_time_rate"] == pytest.approx(0.75)
    assert a["rejection_rate"] == pytest.approx(0.02)
    assert a["avg_unit_price"] == pytest.approx(10.5)
    assert a["score"] == pytest.approx(85.7285714, abs=1e-4)


def test_hand_verified_beta_pending_excluded():
    # received 2 (1 on time) -> 0.5 ; rejection 20/200 = 0.10 ; price 9.0 (cheapest -> cost 1.0)
    # score = 100*(0.4*0.5 + 0.35*0.9 + 0.25*1.0) = 76.5
    card, _ = card_for(HAND_ROWS)
    b = card.set_index("supplier").loc["Beta"]
    assert b["received_orders"] == 2
    assert b["pending_orders"] == 1
    assert b["on_time_rate"] == pytest.approx(0.5)
    assert b["rejection_rate"] == pytest.approx(0.10)
    assert b["score"] == pytest.approx(76.5)


def test_ranking_follows_score_only():
    card, _ = card_for(HAND_ROWS)
    assert list(card["supplier"]) == ["Alpha", "Beta"]
    assert list(card["rank"]) == [1, 2]
    assert scoring.lowest_scoring(card)["supplier"] == "Beta"


def test_weights_sum_to_one():
    assert sum(scoring.WEIGHTS.values()) == pytest.approx(1.0)


# ----------------------------------------------------------------- edge cases
def test_on_time_boundary_received_equals_expected_is_on_time():
    card, _ = card_for([["P1", "S", "2026-01-01", "2026-01-10", "2026-01-10", 10, 0, 5.0]])
    assert card.iloc[0]["on_time_rate"] == 1.0


def test_supplier_with_one_order_is_scored_but_flagged():
    rows = HAND_ROWS + [["PO10", "Solo", "2026-01-01", "2026-01-10", "2026-01-10", 100, 0, 9.0]]
    card, _ = card_for(rows)
    solo = card.set_index("supplier").loc["Solo"]
    assert solo["received_orders"] == 1
    assert bool(solo["low_sample"]) is True
    assert "low confidence" in solo["data_note"]
    assert pd.notna(solo["score"])


def test_supplier_with_only_unreceived_orders_is_not_scored():
    rows = HAND_ROWS + [["PO11", "Ghost", "2026-02-01", "2026-03-01", None, 100, None, 8.0]]
    card, _ = card_for(rows)
    ghost = card.set_index("supplier").loc["Ghost"]
    assert pd.isna(ghost["score"])
    assert pd.isna(ghost["rank"])
    assert list(card["supplier"])[-1] == "Ghost"  # sorted last
    assert scoring.lowest_scoring(card)["supplier"] != "Ghost"  # never picked as "lowest"


def test_all_orders_unreceived_gives_no_lowest_supplier():
    rows = [["P1", "S", "2026-01-01", "2026-03-01", None, 10, None, 5.0]]
    card, _ = card_for(rows)
    assert scoring.lowest_scoring(card) is None


def test_single_supplier_cost_score_is_one():
    card, _ = card_for([["P1", "S", "2026-01-01", "2026-01-10", "2026-01-10", 10, 0, 5.0]])
    assert card.iloc[0]["cost_score"] == 1.0


# --------------------------------------------------------------- sample file
def test_sample_csv_meets_assignment_and_runs_end_to_end():
    raw = pd.read_csv(SAMPLE)
    assert len(raw) >= 150
    assert list(raw.columns) == COLS
    clean, warnings = scoring.validate_and_clean(raw)
    assert warnings == []
    card = scoring.compute_scorecard(clean)
    stats = scoring.overall_stats(clean, card)
    assert card["supplier"].nunique() >= 5
    assert stats["pending_orders"] >= 1  # contains not-yet-received orders
    assert (card["received_orders"] == 1).any()  # contains a one-order supplier
    scored = card["score"].dropna()
    assert scored.is_monotonic_decreasing
    assert ((scored >= 0) & (scored <= 100)).all()
