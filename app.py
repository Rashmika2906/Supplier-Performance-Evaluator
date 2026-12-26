"""Supplier Performance Evaluator - Streamlit UI (lively version).

Flow:  upload CSV (or pick a sample) -> validate -> pandas metrics -> coded weighted
       score & rank -> (optional) Groq writes review notes / email / summary.
The AI never decides the ranking. All business logic is in scoring.py / llm.py;
this file is layout only.
"""
from __future__ import annotations

import hashlib
import math
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

import llm
import scoring
import styles

DATA_DIR = Path(__file__).parent / "data"
SAMPLES = sorted(DATA_DIR.glob("purchase_orders*.csv"))
TIER_DOT = {"Excellent": "🟢", "Good": "🟡", "Needs attention": "🔴", "Not scored": "⚪"}
MEDALS = {1: "🥇", 2: "🥈", 3: "🥉"}

st.set_page_config(page_title="Supplier Performance Evaluator", page_icon="📦", layout="wide")
styles.inject()

W = scoring.WEIGHTS
FORMULA_MD = (
    f"**Score (0-100)** = 100 × ( **{W['delivery']:.2f}** × On-time rate "
    f"+ **{W['quality']:.2f}** × (1 − Rejection rate) + **{W['cost']:.2f}** × Cost score )\n\n"
    "- **On-time rate** = received orders delivered on or before the expected date ÷ all received orders\n"
    "- **Rejection rate** = total units rejected ÷ total units ordered (received orders only)\n"
    "- **Cost score** = cheapest supplier's average unit price ÷ this supplier's average unit price"
)


# --------------------------------------------------------------------------
# Helpers
# --------------------------------------------------------------------------
def read_csv_safely(source) -> pd.DataFrame:
    if hasattr(source, "seek"):  # uploaded files are re-read on every rerun
        source.seek(0)
    try:
        return pd.read_csv(source)
    except pd.errors.EmptyDataError as exc:
        raise scoring.DataValidationError("The file is empty. Please upload a CSV with data.") from exc
    except (pd.errors.ParserError, UnicodeDecodeError) as exc:
        raise scoring.DataValidationError(
            "Could not read the file as a CSV. Please upload a valid .csv file."
        ) from exc


def fmt_pct(value) -> str:
    return "n/a" if value is None else f"{float(value):.1f}%"


def scorecard_for_display(card: pd.DataFrame) -> pd.DataFrame:
    """Human-friendly copy of the scorecard (percentages instead of fractions)."""
    return pd.DataFrame(
        {
            "Rank": card["rank"],
            "Supplier": card["supplier"],
            "Score (0-100)": card["score"],
            "Band": card["score"].map(lambda s: styles.tier(s)[0]),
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


def show_footer() -> None:
    styles.render(styles.footer_html())


# --------------------------------------------------------------------------
# Charts (Altair ships with Streamlit, nothing extra to install)
# --------------------------------------------------------------------------
INK = "#475569"


def _band_color(legend: bool):
    return alt.Color(
        "Band:N",
        scale=alt.Scale(domain=styles.TIER_NAMES, range=styles.TIER_COLORS),
        legend=alt.Legend(title=None) if legend else None,
    )


def _style(chart):
    return (
        chart.configure_view(strokeWidth=0)
        .configure_axis(
            labelColor=INK, titleColor=INK, gridColor="#e2e8f0", domainColor="#cbd5e1",
            tickColor="#cbd5e1", labelFontSize=12, titleFontSize=12,
        )
        .configure_legend(labelColor=INK, labelFontSize=12, orient="bottom")
        .configure(background="transparent")
    )


def chart_frame(card: pd.DataFrame) -> pd.DataFrame:
    d = card[card["score"].notna()]
    out = pd.DataFrame(
        {
            "supplier": d["supplier"].astype(str),
            "score": d["score"].astype(float),
            "on_time_pct": (d["on_time_rate"] * 100).astype(float),
            "rejection_pct": (d["rejection_rate"] * 100).astype(float),
            "avg_unit_price": d["avg_unit_price"].astype(float),
            "received_orders": d["received_orders"].astype(int),
        }
    ).reset_index(drop=True)
    out["Band"] = out["score"].map(lambda s: styles.tier(s)[0])
    return out


def _tooltips():
    return [
        alt.Tooltip("supplier:N", title="Supplier"),
        alt.Tooltip("score:Q", title="Score", format=".1f"),
        alt.Tooltip("on_time_pct:Q", title="On-time %", format=".1f"),
        alt.Tooltip("rejection_pct:Q", title="Rejection %", format=".1f"),
        alt.Tooltip("avg_unit_price:Q", title="Avg price", format=".2f"),
        alt.Tooltip("received_orders:Q", title="Received orders"),
    ]


def score_chart(df: pd.DataFrame):
    bars = alt.Chart(df).mark_bar(cornerRadiusEnd=7, size=22).encode(
        x=alt.X("score:Q", title="Weighted score (0-100)", scale=alt.Scale(domain=[0, 100])),
        y=alt.Y("supplier:N", sort="-x", title=None),
        color=_band_color(legend=True),
        tooltip=_tooltips(),
    )
    labels = alt.Chart(df).mark_text(align="left", dx=5, fontWeight="bold", color="#0f172a").encode(
        x="score:Q", y=alt.Y("supplier:N", sort="-x"), text=alt.Text("score:Q", format=".1f")
    )
    return _style(alt.layer(bars, labels).properties(width="container", height=max(240, 38 * len(df))))


def rate_chart(df: pd.DataFrame, col: str, title: str, colour: str, domain_max: float):
    base = alt.Chart(df).encode(
        y=alt.Y("supplier:N", sort="-x", title=None),
        x=alt.X(f"{col}:Q", title=title, scale=alt.Scale(domain=[0, domain_max])),
    )
    bars = base.mark_bar(cornerRadiusEnd=7, size=18, color=colour).encode(tooltip=_tooltips())
    labels = base.mark_text(align="left", dx=5, color="#0f172a").encode(text=alt.Text(f"{col}:Q", format=".1f"))
    return _style(alt.layer(bars, labels).properties(width="container", height=max(220, 34 * len(df))))


def price_score_chart(df: pd.DataFrame):
    points = alt.Chart(df).mark_circle(opacity=0.85, stroke="#ffffff", strokeWidth=2).encode(
        x=alt.X("avg_unit_price:Q", title="Average unit price", scale=alt.Scale(zero=False)),
        y=alt.Y("score:Q", title="Weighted score", scale=alt.Scale(zero=False)),
        size=alt.Size("received_orders:Q", title="Received orders", scale=alt.Scale(range=[250, 1400])),
        color=_band_color(legend=False),
        tooltip=_tooltips(),
    )
    names = alt.Chart(df).mark_text(dy=-20, fontSize=11, color="#334155").encode(
        x="avg_unit_price:Q", y="score:Q", text="supplier:N"
    )
    return _style(alt.layer(points, names).properties(width="container", height=320))


# --------------------------------------------------------------------------
# AI step (unchanged logic: every failure becomes a message, never a crash)
# --------------------------------------------------------------------------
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
# Sidebar
# --------------------------------------------------------------------------
with st.sidebar:
    st.markdown("### 🧮 How a score is made")
    styles.render(styles.weights_html(scoring.WEIGHTS))
    st.markdown(FORMULA_MD)
    st.info(
        "The ranking comes ONLY from this formula, computed in code with pandas. "
        "The AI never ranks suppliers and never calculates numbers; it only writes text."
    )
    st.caption(f"🤖 AI model: `{llm.get_model()}`")
    st.caption("🔑 Groq key found" if llm.get_api_key() else "🔑 No Groq key: AI features are off")

# --------------------------------------------------------------------------
# Hero + input card
# --------------------------------------------------------------------------
styles.render(
    styles.hero(
        "Supplier Performance Evaluator",
        "Upload your purchase-order history and get a ranked supplier scorecard, charts and AI-written quarterly review notes in seconds.",
        ["🧮 Score computed in code", "🤖 AI writes text only", f"⚡ {llm.get_model()}", "📊 Delivery · Quality · Cost"],
    )
)

with st.container(border=True):
    left, right = st.columns([3, 2], gap="large")
    with left:
        uploaded = st.file_uploader(
            "Upload your purchase-order CSV",
            type=["csv"],
            help="Required columns: " + ", ".join(scoring.REQUIRED_COLUMNS),
        )
    with right:
        st.markdown("**No file handy? Try a sample**")
        # On by default, so a visitor sees the full scorecard and the AI button without uploading anything.
        use_sample = st.toggle("Use a bundled sample dataset", value=bool(SAMPLES), disabled=not SAMPLES)
        sample_name = None
        if SAMPLES:
            sample_name = st.selectbox(
                "Sample dataset", [p.name for p in SAMPLES], disabled=not use_sample, label_visibility="collapsed"
            )
        st.caption("An uploaded file always takes priority over a sample.")

if uploaded is not None:
    source, source_label = uploaded, uploaded.name
elif use_sample and sample_name:
    source, source_label = DATA_DIR / sample_name, sample_name
else:
    styles.render(styles.section_title("How it works", "Three steps from raw purchase orders to a supplier review"))
    styles.render(
        styles.steps_html(
            [
                ("📤", "Upload", "Drop in a CSV of purchase orders: dates, units ordered and rejected, price."),
                ("🧮", "Score", "pandas computes on-time rate, rejection rate and cost, then a weighted 0-100 score and rank."),
                ("🤖", "Review", "Groq writes a review note per supplier, a neutral improvement email and a summary."),
            ]
        )
    )
    show_footer()
    st.stop()

try:
    raw = read_csv_safely(source)
    clean, load_warnings = scoring.validate_and_clean(raw)
except scoring.DataValidationError as exc:
    st.error(f"❌ {exc}")
    show_footer()
    st.stop()

for msg in load_warnings:
    st.warning(msg)

with st.spinner("Crunching the numbers..."):
    card = scoring.compute_scorecard(clean)
    stats = scoring.overall_stats(clean, card)

st.success(f"✅ Loaded **{source_label}**: {len(clean)} valid rows from {stats['suppliers']} suppliers.")

styles.render(
    styles.kpi_grid(
        [
            {"icon": "🏭", "label": "Suppliers", "value": stats["suppliers"], "hint": f"{stats['scored_suppliers']} scored", "color": "#2563eb"},
            {"icon": "🧾", "label": "Orders", "value": stats["total_orders"], "hint": "valid rows after cleaning", "color": "#7c3aed"},
            {"icon": "⏳", "label": "Pending", "value": stats["pending_orders"], "hint": "not yet received", "color": "#f59e0b"},
            {"icon": "🚚", "label": "On-time", "value": fmt_pct(stats["overall_on_time_pct"]), "hint": "all received orders", "color": "#16a34a"},
            {"icon": "🔧", "label": "Rejected units", "value": fmt_pct(stats["overall_rejection_pct"]), "hint": "of units received", "color": "#ef4444"},
            {"icon": "⭐", "label": "Average score", "value": "n/a" if stats["average_score"] is None else f"{stats['average_score']:.1f}", "hint": "scored suppliers", "color": "#06b6d4"},
        ]
    )
)

signature = hashlib.md5((source_label + card.to_csv()).encode("utf-8")).hexdigest()

tab_score, tab_charts, tab_how, tab_data = st.tabs(
    ["🏆 Scorecard", "📊 Charts", "🧮 How scoring works", "🗂 Data"]
)

# ---------------------------------------------------------------- Scorecard
with tab_score:
    reliable = card[card["score"].notna() & ~card["low_sample"]]
    pod_rows = [
        {
            "name": r["supplier"], "rank": r["rank"], "score": float(r["score"]),
            "on_time": float(r["on_time_rate"] * 100), "rejection": float(r["rejection_rate"] * 100),
            "price": float(r["avg_unit_price"]),
        }
        for _, r in reliable.head(3).iterrows()
    ]
    worst_row = scoring.lowest_scoring(card)

    styles.render(styles.section_title("Top performers", "Podium of suppliers with at least 3 received orders"))
    pod_col, attn_col = st.columns([3, 1.2], gap="large")
    with pod_col:
        if pod_rows:
            styles.render(styles.podium_html(pod_rows))
        else:
            st.info("No supplier has 3 or more received orders yet, so there is no podium.")
    with attn_col:
        if worst_row is not None:
            note = "Low confidence: very few orders." if bool(worst_row["low_sample"]) else ""
            styles.render(styles.attention_html(str(worst_row["supplier"]), float(worst_row["score"]), note))

    thin = card[card["score"].notna() & card["low_sample"]]["supplier"].tolist()
    unscored = card[card["score"].isna()]["supplier"].tolist()
    if thin:
        st.caption("ℹ️ Not on the podium (fewer than 3 received orders): " + ", ".join(thin))
    if unscored:
        st.caption("ℹ️ Not scored (no received orders yet): " + ", ".join(unscored))

    styles.render(styles.section_title("Full scorecard", "Every supplier, ranked by the coded weighted score"))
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

# ------------------------------------------------------------------ Charts
with tab_charts:
    cdf = chart_frame(card)
    if cdf.empty:
        st.info("Nothing to chart yet: no supplier has a received order.")
    else:
        styles.render(styles.section_title("Score comparison", "Bar colour shows the score band (display only)"))
        st.altair_chart(score_chart(cdf))
        c1, c2 = st.columns(2, gap="large")
        with c1:
            styles.render(styles.section_title("On-time delivery", "% of received orders on or before the expected date"))
            st.altair_chart(rate_chart(cdf, "on_time_pct", "On-time rate (%)", "#2563eb", 100))
        with c2:
            styles.render(styles.section_title("Rejection rate", "% of received units rejected"))
            rej_max = max(5, math.ceil(float(cdf["rejection_pct"].max()) * 1.3))
            st.altair_chart(rate_chart(cdf, "rejection_pct", "Rejection rate (%)", "#ef4444", rej_max))
        styles.render(styles.section_title("Price vs score", "Bubble size = received orders. Cheaper is not always better."))
        st.altair_chart(price_score_chart(cdf))

# ---------------------------------------------------------------- AI review
# Deliberately NOT inside a tab: the Generate button must be visible without clicking anything.
with st.container():
    styles.render(styles.section_title("🤖 AI review notes, email and summary", "The AI only writes text from numbers computed above"))
    api_ok = bool(llm.get_api_key())
    if not api_ok:
        st.warning("No GROQ_API_KEY found, so AI features are disabled. The scorecard still works.")

    if st.button("✨ Generate review notes, email and summary", type="primary", disabled=not api_ok):
        with st.container(border=True):
            st.session_state["ai"] = {"sig": signature, **run_ai(card, stats)}
        if not st.session_state["ai"].get("fatal"):
            st.toast("AI review is ready ✨")

    ai = st.session_state.get("ai")
    if not (ai and ai["sig"] == signature):
        st.caption("Click the button to write a review note for every supplier, an improvement email for the lowest scorer, and a summary.")
    else:
        if ai.get("fatal"):
            st.error(ai["fatal"])

        with st.container(border=True):
            st.markdown("#### 📝 Overall supplier base")
            summary = ai["summary"]
            if summary.startswith(("Could not", "GROQ", "Groq", "No supplier", "The 'groq'")):
                st.warning(summary)
            else:
                st.write(summary)

        styles.render(styles.section_title("Supplier review notes", "One note per supplier, best score first"))
        for _, row in card.iterrows():
            band = styles.tier(row["score"])[0]
            rank = "—" if pd.isna(row["rank"]) else MEDALS.get(int(row["rank"]), f"#{int(row['rank'])}")
            score_txt = "not scored" if pd.isna(row["score"]) else f"{row['score']:.1f}"
            note = ai["notes"].get(row["supplier"])
            with st.expander(f"{TIER_DOT[band]} {rank}  {row['supplier']}  ·  score {score_txt}"):
                if isinstance(note, dict):
                    st.success("**Strengths**\n\n" + "\n".join(f"- {s}" for s in note["strengths"]) if note["strengths"] else "**Strengths**\n\n(none noted)")
                    if note["issues"]:
                        st.warning("**Issues**\n\n" + "\n".join(f"- {s}" for s in note["issues"]))
                    else:
                        st.caption("No issues noted.")
                    st.info(f"**Recommendation:** {note['recommendation']}")
                else:
                    st.warning(note or "No note generated.")

        styles.render(
            styles.section_title(
                f"Improvement email: {ai.get('email_supplier') or 'n/a'}",
                "Drafted for the lowest-scoring supplier. Review and edit before sending.",
            )
        )
        email = ai["email"]
        email_ok = email.lstrip().lower().startswith("subject:")
        if email_ok:
            st.text_area("Email draft (editable)", email, height=320)
        else:
            st.warning(email)

        styles.render(styles.section_title("Downloads"))
        d1, d2, d3 = st.columns(3)
        d1.download_button(
            "⬇️ Scorecard (CSV)", scorecard_for_display(card).to_csv(index=False),
            file_name="supplier_scorecard.csv", mime="text/csv",
        )
        d2.download_button(
            "⬇️ Review notes (Markdown)", llm.notes_to_markdown(card, ai["notes"], ai["model"]),
            file_name="supplier_review_notes.md", mime="text/markdown",
        )
        if email_ok:
            d3.download_button("⬇️ Email draft (TXT)", email, file_name="improvement_email.txt", mime="text/plain")

# -------------------------------------------------------------- How scoring
with tab_how:
    styles.render(styles.section_title("How scoring works", "Fully coded and transparent. No AI involved in any number."))
    h1, h2 = st.columns([3, 2], gap="large")
    with h1:
        st.markdown(FORMULA_MD)
        with st.expander("Show the formula as plain text"):
            st.code(scoring.FORMULA_TEXT, language="text")
    with h2:
        styles.render(styles.weights_html(scoring.WEIGHTS))
    st.markdown(
        "**Rules the code follows**\n"
        "- A received date on or before the expected date counts as **on time**.\n"
        "- Orders with no received date are **pending**: left out of on-time and rejection rates.\n"
        f"- Suppliers with fewer than **{scoring.MIN_ORDERS_FOR_CONFIDENCE} received orders** are still scored but flagged *low confidence* and kept off the podium.\n"
        "- Suppliers with **no received orders** are not scored.\n"
        "- Bad rows (unreadable dates, negative prices, more rejected than ordered, duplicates) are skipped with a warning.\n\n"
        "**Score bands** (colours only, they never change the ranking): "
        "🟢 Excellent ≥ 85 · 🟡 Good 75 to 85 · 🔴 Needs attention < 75"
    )

# --------------------------------------------------------------------- Data
with tab_data:
    styles.render(styles.section_title("Your data", f"{source_label}: first 200 rows as uploaded"))
    st.dataframe(raw.head(200), hide_index=True)
    st.caption(f"{len(clean)} valid rows used (of {len(raw)} in the file).")

show_footer()
