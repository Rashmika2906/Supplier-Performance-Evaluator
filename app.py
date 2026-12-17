"""Supplier Performance Evaluator - Streamlit UI.

Flow:  upload CSV -> validate -> pandas metrics -> coded weighted score & rank
       -> (optional) Groq writes review notes / email / summary.
The AI never decides the ranking.
"""
from __future__ import annotations

import hashlib
from pathlib import Path

import pandas as pd
import streamlit as st

import llm
import scoring
import styles

SAMPLE_PATH = Path(__file__).parent / "data" / "purchase_orders.csv"

st.set_page_config(page_title="Supplier Performance Evaluator", page_icon="📦", layout="wide")
styles.inject()

# --------------------------------------------------------------------------
# Helpers
# --------------------------------------------------------------------------
def read_csv_safely(source) -> pd.DataFrame:
    try:
        return pd.read_csv(source)
    except pd.errors.EmptyDataError as exc:
        raise scoring.DataValidationError("The file is empty. Please upload a CSV with data.") from exc
    except (pd.errors.ParserError, UnicodeDecodeError) as exc:
        raise scoring.DataValidationError(
            "Could not read the file as a CSV. Please upload a valid .csv file."
        ) from exc


def scorecard_for_display(card: pd.DataFrame) -> pd.DataFrame:
    """Human-friendly copy of the scorecard (percentages instead of fractions)."""
    return pd.DataFrame(
        {
            "Rank": card["rank"],
            "Supplier": card["supplier"],
            "Score (0-100)": card["score"],
            "On-time rate (%)": card["on_time_rate"] * 100,
            "Rejection rate (%)": card["rejection_rate"] * 100,
            "Avg unit price": card["avg_unit_price"],
            "Cost score": card["cost_score"],
            "Avg days late": card["avg_delay_days"],
            "Received orders": card["received_orders"],
            "Pending orders": card["pending_orders"],
            "Total orders": card["total_orders"],
            "Note": card["data_note"],
        }
    )


def run_ai(card: pd.DataFrame, stats: dict) -> dict:
    """Call Groq for notes, email and summary. Every failure becomes a message."""
    result = {"notes": {}, "email": None, "summary": None, "model": llm.get_model(), "fatal": None}
    total_steps = len(card) + 2
    progress = st.progress(0.0, text="Writing review notes...")
    step = 0

    for _, row in card.iterrows():
        name = row["supplier"]
        if row["received_orders"] == 0:
            result["notes"][name] = "Not scored: no received orders yet, so there is nothing to review."
        elif result["fatal"]:
            result["notes"][name] = result["fatal"]
        else:
            try:
                result["notes"][name] = llm.generate_review_note(row, stats)
            except llm.LLMFatalError as exc:
                result["fatal"] = str(exc)
                result["notes"][name] = str(exc)
            except llm.LLMError as exc:
                result["notes"][name] = f"Could not generate a note: {exc}"
        step += 1
        progress.progress(step / total_steps, text=f"Review notes: {step}/{len(card)}")

    worst = scoring.lowest_scoring(card)
    progress.progress(step / total_steps, text="Drafting improvement email...")
    if worst is None:
        result["email"] = "No supplier could be scored, so no email was drafted."
    elif result["fatal"]:
        result["email"] = result["fatal"]
    else:
        try:
            result["email"] = llm.generate_email(worst)
        except llm.LLMError as exc:
            result["email"] = f"Could not draft the email: {exc}"
    result["email_supplier"] = None if worst is None else str(worst["supplier"])
    step += 1

    progress.progress(step / total_steps, text="Summarising supplier base...")
    if worst is None:
        result["summary"] = "No supplier could be scored, so there is nothing to summarise."
    elif result["fatal"]:
        result["summary"] = result["fatal"]
    else:
        try:
            result["summary"] = llm.generate_summary(card, stats)
        except llm.LLMError as exc:
            result["summary"] = f"Could not write the summary: {exc}"
    progress.progress(1.0, text="Done")
    progress.empty()
    return result


# --------------------------------------------------------------------------
# Sidebar: formula and weights must be visible in the app
# --------------------------------------------------------------------------
with st.sidebar:
    st.header("Scoring formula")
    st.code(scoring.FORMULA_TEXT, language="text")
    st.table(
        pd.DataFrame(
            {
                "Component": ["Delivery (on-time)", "Quality (1 - rejection)", "Cost"],
                "Weight": [f"{v:.0%}" for v in scoring.WEIGHTS.values()],
            }
        )
    )
    st.info(
        "The ranking comes ONLY from this formula, computed in code with pandas. "
        "The AI never ranks suppliers and never calculates numbers; it only writes text."
    )
    st.caption(f"AI model: `{llm.get_model()}`")

# --------------------------------------------------------------------------
# Main page
# --------------------------------------------------------------------------
styles.hero(
    "📦 Supplier Performance Evaluator",
    "Upload your purchase-order history to get a ranked supplier scorecard and AI-written quarterly review notes.",
)

uploaded = st.file_uploader("Upload purchase_orders.csv", type=["csv"])
use_sample = st.checkbox("Use the bundled sample CSV instead (data/purchase_orders.csv)")

if uploaded is None and not use_sample:
    st.info("Upload a CSV, or tick the sample box, to begin.")
    st.stop()

source = uploaded if uploaded is not None else SAMPLE_PATH

try:
    raw = read_csv_safely(source)
    clean, load_warnings = scoring.validate_and_clean(raw)
except scoring.DataValidationError as exc:
    st.error(f"❌ {exc}")
    st.stop()

for msg in load_warnings:
    st.warning(msg)

# ---- 1. Preview ----------------------------------------------------------
st.subheader("1. Data preview")
st.dataframe(raw.head(50), hide_index=True)
st.caption(f"{len(clean)} valid rows used (of {len(raw)} uploaded). Showing the first 50 uploaded rows.")

# ---- 2. Scorecard --------------------------------------------------------
card = scoring.compute_scorecard(clean)
stats = scoring.overall_stats(clean, card)

st.subheader("2. Supplier scorecard")
m1, m2, m3, m4 = st.columns(4)
m1.metric("Suppliers", stats["suppliers"])
m2.metric("Orders", stats["total_orders"])
m3.metric("Pending (not yet received)", stats["pending_orders"])
m4.metric("Overall on-time rate", "n/a" if stats["overall_on_time_pct"] is None else f"{stats['overall_on_time_pct']}%")

reliable = card[card["score"].notna() & ~card["low_sample"]]
worst_row = scoring.lowest_scoring(card)
if not reliable.empty and worst_row is not None:
    best_col, worst_col = st.columns(2)
    best_col.success(f"🏆 Best (3+ received orders): **{reliable.iloc[0]['supplier']}** ({reliable.iloc[0]['score']:.1f})")
    worst_col.error(f"⚠️ Lowest score: **{worst_row['supplier']}** ({worst_row['score']:.1f})")
st.dataframe(
    scorecard_for_display(card),
    hide_index=True,
    column_config={
        "Score (0-100)": st.column_config.ProgressColumn(min_value=0, max_value=100, format="%.1f"),
        "On-time rate (%)": st.column_config.NumberColumn(format="%.1f"),
        "Rejection rate (%)": st.column_config.NumberColumn(format="%.1f"),
        "Avg unit price": st.column_config.NumberColumn(format="%.2f"),
        "Cost score": st.column_config.NumberColumn(format="%.3f"),
        "Avg days late": st.column_config.NumberColumn(format="%.1f"),
    },
)
if card["data_note"].ne("").any():
    st.caption("⚠️ Suppliers with a Note have little data; treat their score with caution.")

# ---- 3. Charts -----------------------------------------------------------
st.subheader("3. Comparison charts")
chart_df = card.set_index("supplier")
c1, c2, c3 = st.columns(3)
c1.caption("Weighted score (0-100)")
c1.bar_chart(chart_df["score"])
c2.caption("On-time rate vs rejection rate (%)")
c2.bar_chart(
    pd.DataFrame(
        {
            "On-time %": chart_df["on_time_rate"] * 100,
            "Rejection %": chart_df["rejection_rate"] * 100,
        }
    )
)
c3.caption("Average unit price")
c3.bar_chart(chart_df["avg_unit_price"])

# ---- 4. AI section -------------------------------------------------------
st.subheader("4. AI review notes, email and summary")
api_ok = bool(llm.get_api_key())
if not api_ok:
    st.warning("No GROQ_API_KEY found, so AI features are disabled. The scorecard above still works.")

signature = hashlib.md5(card.to_csv().encode("utf-8")).hexdigest()

if st.button("✨ Generate review notes, email and summary", type="primary", disabled=not api_ok):
    st.session_state["ai"] = {"sig": signature, **run_ai(card, stats)}

ai = st.session_state.get("ai")
if ai and ai["sig"] == signature:
    if ai.get("fatal"):
        st.error(ai["fatal"])

    st.markdown("#### Overall supplier base")
    summary = ai["summary"]
    (st.warning if summary.startswith(("Could not", "GROQ", "Groq", "No supplier", "The 'groq'")) else st.write)(summary)

    st.markdown("#### Supplier review notes")
    for _, row in card.iterrows():
        label = "not scored" if pd.isna(row["score"]) else f"{row['score']:.1f}"
        rank = "-" if pd.isna(row["rank"]) else f"#{int(row['rank'])}"
        note = ai["notes"].get(row["supplier"])
        with st.expander(f"{rank}  {row['supplier']}  (score {label})"):
            if isinstance(note, dict):
                st.markdown("**Strengths**")
                for s in note["strengths"] or ["(none noted)"]:
                    st.markdown(f"- {s}")
                st.markdown("**Issues**")
                for s in note["issues"] or ["(none noted)"]:
                    st.markdown(f"- {s}")
                st.markdown(f"**Recommendation:** {note['recommendation']}")
            else:
                st.warning(note or "No note generated.")

    st.markdown(f"#### Improvement email for the lowest-scoring supplier ({ai.get('email_supplier') or 'n/a'})")
    email = ai["email"]
    if email.lstrip().lower().startswith("subject:"):
        st.text_area("Email draft (edit before sending)", email, height=300)
    else:
        st.warning(email)

    st.markdown("#### Downloads")
    d1, d2, d3 = st.columns(3)
    d1.download_button(
        "⬇️ Scorecard (CSV)",
        scorecard_for_display(card).to_csv(index=False),
        file_name="supplier_scorecard.csv",
        mime="text/csv",
    )
    d2.download_button(
        "⬇️ Review notes (Markdown)",
        llm.notes_to_markdown(card, ai["notes"], ai["model"]),
        file_name="supplier_review_notes.md",
        mime="text/markdown",
    )
    if email.lstrip().lower().startswith("subject:"):
        d3.download_button(
            "⬇️ Email draft (TXT)",
            email,
            file_name="improvement_email.txt",
            mime="text/plain",
        )

st.divider()
st.caption("Use synthetic or non-confidential data only. AI text is a draft: review it before use.")
