"""Deterministic scoring logic for the Supplier Performance Evaluator.

Everything in this file is plain pandas. The LLM is NEVER used here:
the ranking comes only from the weighted score computed below
(requirement: "ranking must come only from the coded weighted score").
"""
from __future__ import annotations

import warnings as _warnings  # (a local list below is also called `warnings`)

import pandas as pd

# --------------------------------------------------------------------------
# Configuration (shown in the app sidebar so the formula is transparent)
# --------------------------------------------------------------------------
REQUIRED_COLUMNS = [
    "po_id",
    "supplier",
    "order_date",
    "expected_date",
    "received_date",
    "units_ordered",
    "units_rejected",
    "unit_price",
]
DATE_COLUMNS = ["order_date", "expected_date", "received_date"]
NUMERIC_COLUMNS = ["units_ordered", "units_rejected", "unit_price"]

# Weights must add up to 1.0
WEIGHTS = {"delivery": 0.40, "quality": 0.35, "cost": 0.25}

# Suppliers with fewer received orders than this are flagged "low confidence"
MIN_ORDERS_FOR_CONFIDENCE = 3

FORMULA_TEXT = (
    "Score (0-100) = 100 x ( 0.40 x On-time rate\n"
    "                      + 0.35 x (1 - Rejection rate)\n"
    "                      + 0.25 x Cost score )\n"
    "\n"
    "On-time rate   = received orders with received_date <= expected_date\n"
    "                 / all received orders\n"
    "Rejection rate = sum(units_rejected) / sum(units_ordered), received orders only\n"
    "Cost score     = cheapest supplier's avg unit price / this supplier's avg unit price\n"
    "                 (cheapest supplier = 1.00, a supplier 25% dearer = 0.80)"
)


class DataValidationError(ValueError):
    """Raised when the uploaded file cannot be used. Message is user-facing."""


# --------------------------------------------------------------------------
# 1. Validation + cleaning
# --------------------------------------------------------------------------
def validate_and_clean(raw: pd.DataFrame) -> tuple[pd.DataFrame, list[str]]:
    """Check columns, parse types, drop unusable rows.

    Returns (clean_dataframe, list_of_warning_messages).
    Raises DataValidationError for a wrong / empty file.
    """
    if raw is None or raw.empty:
        raise DataValidationError(
            "The file is empty. Please upload a CSV with purchase-order rows."
        )

    df = raw.copy()
    df.columns = [str(c).strip().lower() for c in df.columns]

    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        raise DataValidationError(
            "Missing required column(s): "
            + ", ".join(missing)
            + ". Expected columns: "
            + ", ".join(REQUIRED_COLUMNS)
            + "."
        )

    df = df[REQUIRED_COLUMNS].copy()
    warnings: list[str] = []

    # --- parse types -------------------------------------------------------
    df["po_id"] = df["po_id"].fillna("").astype(str).str.strip()
    df["supplier"] = df["supplier"].fillna("").astype(str).str.strip()
    for col in DATE_COLUMNS:
        with _warnings.catch_warnings():
            _warnings.simplefilter("ignore", UserWarning)  # pandas warns when a column mixes date formats / junk
            df[col] = pd.to_datetime(df[col], errors="coerce")
    for col in NUMERIC_COLUMNS:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    # --- duplicate PO ids --------------------------------------------------
    dup = df["po_id"].ne("") & df["po_id"].duplicated(keep="first")
    if dup.sum() > 0:
        warnings.append(f"{int(dup.sum())} duplicate po_id row(s) were removed.")
        df = df[~dup].copy()

    # --- row-level checks --------------------------------------------------
    received = df["received_date"].notna()
    checks = {
        "missing po_id or supplier": df["po_id"].eq("") | df["supplier"].eq(""),
        "unreadable order_date or expected_date": df["order_date"].isna()
        | df["expected_date"].isna(),
        "units_ordered is not a positive number": ~(df["units_ordered"] > 0),
        "unit_price is not a positive number": ~(df["unit_price"] > 0),
        "received order with missing/negative units_rejected, or more rejected than ordered": received
        & ~(
            (df["units_rejected"] >= 0)
            & (df["units_rejected"] <= df["units_ordered"])
        ),
        "received_date is earlier than order_date": received
        & (df["received_date"] < df["order_date"]),
    }
    bad = pd.Series(False, index=df.index)
    for reason, mask in checks.items():
        mask = mask.fillna(False)
        if mask.sum() > 0:
            warnings.append(f"{int(mask.sum())} row(s) skipped: {reason}.")
        bad |= mask

    df = df[~bad].copy()
    if df.empty:
        raise DataValidationError(
            "No valid rows remain after validation. Check the date and number "
            "formats (dates like 2026-10-31, numbers without symbols)."
        )

    # Orders not yet received have no quality result yet -> treat as 0 rejected
    df["units_rejected"] = df["units_rejected"].fillna(0)
    return df.reset_index(drop=True), warnings


# --------------------------------------------------------------------------
# 2. Metrics + weighted score
# --------------------------------------------------------------------------
def compute_scorecard(df: pd.DataFrame, weights: dict | None = None) -> pd.DataFrame:
    """One row per supplier, ranked by the weighted score (best first).

    Orders with no received_date are counted as 'pending' and are left out of
    the on-time and rejection calculations (we cannot judge them yet).
    Suppliers with NO received orders cannot be scored: score and rank are blank.
    """
    w = weights or WEIGHTS
    if abs(sum(w.values()) - 1.0) > 1e-9:
        raise ValueError("Weights must add up to 1.0")

    d = df.copy()
    d["is_received"] = d["received_date"].notna()
    d["on_time"] = d["is_received"] & (d["received_date"] <= d["expected_date"])
    d["delay_days"] = (d["received_date"] - d["expected_date"]).dt.days.clip(lower=0)

    by_supplier = d.groupby("supplier")
    card = pd.DataFrame(
        {
            "total_orders": by_supplier["po_id"].count(),
            "avg_unit_price": by_supplier["unit_price"].mean(),
        }
    )

    rec = d[d["is_received"]].groupby("supplier")
    card["received_orders"] = rec["po_id"].count()
    card["on_time_orders"] = rec["on_time"].sum()
    card["units_ordered_received"] = rec["units_ordered"].sum()
    card["units_rejected"] = rec["units_rejected"].sum()
    card["avg_delay_days"] = rec["delay_days"].mean()
    card = card.fillna(
        {
            "received_orders": 0,
            "on_time_orders": 0,
            "units_ordered_received": 0,
            "units_rejected": 0,
        }
    )
    for col in ["received_orders", "on_time_orders"]:
        card[col] = card[col].astype(int)

    card["pending_orders"] = card["total_orders"] - card["received_orders"]

    has_received = card["received_orders"] > 0
    card["on_time_rate"] = (card["on_time_orders"] / card["received_orders"]).where(
        has_received
    )
    card["rejection_rate"] = (
        card["units_rejected"] / card["units_ordered_received"]
    ).where(has_received)

    cheapest = card["avg_unit_price"].min()
    card["cost_score"] = cheapest / card["avg_unit_price"]

    card["score"] = 100 * (
        w["delivery"] * card["on_time_rate"]
        + w["quality"] * (1 - card["rejection_rate"])
        + w["cost"] * card["cost_score"]
    )

    card = card.reset_index().sort_values(
        ["score", "supplier"], ascending=[False, True], na_position="last"
    )
    card["rank"] = card["score"].rank(ascending=False, method="min").astype("Int64")

    def _note(r) -> str:
        if r["received_orders"] == 0:
            return "No received orders - not scored"
        if r["received_orders"] < MIN_ORDERS_FOR_CONFIDENCE:
            return f"Only {int(r['received_orders'])} received order(s) - low confidence"
        return ""

    card["data_note"] = card.apply(_note, axis=1)
    card["low_sample"] = card["received_orders"] < MIN_ORDERS_FOR_CONFIDENCE

    columns = [
        "rank",
        "supplier",
        "score",
        "on_time_rate",
        "rejection_rate",
        "avg_unit_price",
        "cost_score",
        "avg_delay_days",
        "received_orders",
        "pending_orders",
        "total_orders",
        "on_time_orders",
        "units_rejected",
        "units_ordered_received",
        "low_sample",
        "data_note",
    ]
    return card[columns].reset_index(drop=True)


def lowest_scoring(card: pd.DataFrame):
    """Row (Series) of the lowest-scoring *scored* supplier, or None."""
    scored = card[card["score"].notna()]
    if scored.empty:
        return None
    return scored.loc[scored["score"].idxmin()]


def overall_stats(df: pd.DataFrame, card: pd.DataFrame) -> dict:
    """Portfolio-level numbers, all computed with pandas (never by the LLM)."""
    received = df[df["received_date"].notna()]
    on_time = (received["received_date"] <= received["expected_date"]).sum()
    scored = card[card["score"].notna()]
    stats = {
        "total_orders": int(len(df)),
        "suppliers": int(card["supplier"].nunique()),
        "scored_suppliers": int(len(scored)),
        "pending_orders": int(len(df) - len(received)),
        "overall_on_time_pct": None,
        "overall_rejection_pct": None,
        "average_score": None,
        "top_supplier": None,
        "lowest_supplier": None,
    }
    if len(received) > 0:
        stats["overall_on_time_pct"] = round(float(100 * on_time / len(received)), 1)
        stats["overall_rejection_pct"] = round(float(
            100 * received["units_rejected"].sum() / received["units_ordered"].sum()), 1
        )
    if not scored.empty:
        stats["average_score"] = round(float(scored["score"].mean()), 1)
        stats["top_supplier"] = str(scored.iloc[0]["supplier"])
        stats["lowest_supplier"] = str(lowest_scoring(card)["supplier"])
    return stats
