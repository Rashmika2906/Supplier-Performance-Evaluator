"""Look and feel for the app: CSS + small HTML builders. No business logic here.

Rules followed so the HTML renders correctly inside st.markdown:
 * every builder returns ONE line of HTML (no blank lines, no indentation),
 * any text that comes from the CSV (supplier names) is passed through html.escape.
"""
from __future__ import annotations

import html as _html

# --------------------------------------------------------------------------
# Score bands (display only - they never affect the ranking)
# --------------------------------------------------------------------------
TIERS = [
    ("Excellent", 85.0, "#16a34a"),
    ("Good", 75.0, "#f59e0b"),
    ("Needs attention", float("-inf"), "#ef4444"),
]
TIER_NAMES = [t[0] for t in TIERS]
TIER_COLORS = [t[2] for t in TIERS]
NOT_SCORED = ("Not scored", "#94a3b8")


def tier(score) -> tuple[str, str]:
    """(band name, colour) for a 0-100 score. NaN / None -> 'Not scored'."""
    try:
        s = float(score)
    except (TypeError, ValueError):
        return NOT_SCORED
    if s != s:  # NaN
        return NOT_SCORED
    for name, cutoff, colour in TIERS:
        if s >= cutoff:
            return name, colour
    return NOT_SCORED


def esc(value) -> str:
    return _html.escape(str(value), quote=True)


# --------------------------------------------------------------------------
# CSS
# --------------------------------------------------------------------------
CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Poppins:wght@400;500;600;700;800&display=swap');

/* ---------- page ---------- */
.stApp {
    background:
        radial-gradient(circle at 8% 2%, #dbeafe 0, transparent 32%),
        radial-gradient(circle at 92% 8%, #ede9fe 0, transparent 30%),
        radial-gradient(circle at 50% 100%, #cffafe 0, transparent 35%),
        #f8fafc;
}
[data-testid="stHeader"] { background: transparent; }
.stAppDeployButton, [data-testid="stAppDeployButton"], .stDeployButton { display: none; }
footer { visibility: hidden; }
.block-container { max-width: 1280px; padding-top: 1.4rem; padding-bottom: 3rem; }

/* ---------- animations ---------- */
@keyframes gradientShift { 0% {background-position: 0% 50%} 50% {background-position: 100% 50%} 100% {background-position: 0% 50%} }
@keyframes fadeUp   { from {opacity: 0; transform: translateY(16px)} to {opacity: 1; transform: none} }
@keyframes floaty   { 0%,100% {transform: translateY(0) rotate(-4deg)} 50% {transform: translateY(-10px) rotate(4deg)} }
@keyframes drift    { 0%,100% {transform: translate(0,0) scale(1)} 50% {transform: translate(24px,-14px) scale(1.12)} }
@keyframes grow     { from {width: 0} }
@keyframes pulseGlow{ 0%,100% {box-shadow: 0 0 0 0 rgba(37,99,235,.35)} 50% {box-shadow: 0 0 0 10px rgba(37,99,235,0)} }
.reveal { animation: fadeUp .65s ease both; }

/* ---------- hero ---------- */
.hero {
    position: relative; overflow: hidden; display: flex; align-items: center; gap: 1.8rem;
    background: linear-gradient(120deg, #1e3a8a, #2563eb, #06b6d4, #7c3aed);
    background-size: 320% 320%;
    animation: gradientShift 14s ease infinite, fadeUp .7s ease both;
    border-radius: 24px; padding: 2.2rem 2.6rem; margin-bottom: 1.5rem; color: #fff;
    box-shadow: 0 20px 44px rgba(37,99,235,.30);
    font-family: 'Poppins', sans-serif;
}
.hero .blob { position: absolute; border-radius: 50%; background: rgba(255,255,255,.12); animation: drift 9s ease-in-out infinite; }
.hero .b1 { width: 220px; height: 220px; right: -50px; top: -80px; }
.hero .b2 { width: 130px; height: 130px; right: 160px; bottom: -60px; animation-delay: -3s; }
.hero .b3 { width: 70px; height: 70px; left: 42%; top: 12px; animation-delay: -6s; }
.hero-emoji {
    position: relative; z-index: 1; flex: 0 0 auto; width: 104px; height: 104px; border-radius: 28px;
    display: grid; place-items: center; font-size: 3.4rem;
    background: rgba(255,255,255,.18); border: 1px solid rgba(255,255,255,.35);
    backdrop-filter: blur(6px); animation: floaty 5s ease-in-out infinite;
}
.hero-body { position: relative; z-index: 1; }
.hero-title { font-size: 2.35rem; font-weight: 800; line-height: 1.15; letter-spacing: -.5px; color: #fff; }
.hero-sub { margin-top: .5rem; color: #e0f2fe; font-size: 1.05rem; max-width: 760px; }
.chips { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 1rem; }
.chip {
    background: rgba(255,255,255,.16); border: 1px solid rgba(255,255,255,.32);
    padding: .3rem .85rem; border-radius: 999px; font-size: .82rem; font-weight: 500; color: #fff;
}

/* ---------- section titles ---------- */
.section-title { margin: 1.3rem 0 .8rem; font-family: 'Poppins', sans-serif; animation: fadeUp .6s ease both; }
.section-title .st-h { font-size: 1.35rem; font-weight: 700; color: #1e3a8a; }
.section-title .st-sub { color: #64748b; font-size: .92rem; margin-top: .15rem; }
.section-title .st-bar { width: 54px; height: 4px; border-radius: 99px; margin-top: .5rem; background: linear-gradient(90deg, #2563eb, #06b6d4); }

/* ---------- how-it-works steps ---------- */
.steps { display: grid; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); gap: 16px; margin: .6rem 0 1.4rem; }
.step {
    position: relative; background: #fff; border: 1px solid #e2e8f0; border-radius: 18px; padding: 1.3rem 1.3rem 1.2rem;
    box-shadow: 0 4px 14px rgba(15,23,42,.06); transition: transform .25s ease, box-shadow .25s ease;
    animation: fadeUp .65s ease both; font-family: 'Poppins', sans-serif;
}
.step:hover { transform: translateY(-6px); box-shadow: 0 14px 28px rgba(37,99,235,.16); }
.step .num {
    width: 34px; height: 34px; border-radius: 50%; display: grid; place-items: center; color: #fff; font-weight: 700;
    background: linear-gradient(135deg, #2563eb, #06b6d4); margin-bottom: .7rem; animation: pulseGlow 2.6s ease-in-out infinite;
}
.step .s-icon { position: absolute; right: 16px; top: 12px; font-size: 2rem; opacity: .9; }
.step .s-title { font-weight: 700; color: #0f172a; font-size: 1.02rem; }
.step .s-text { color: #64748b; font-size: .9rem; margin-top: .25rem; }

/* ---------- KPI cards ---------- */
.kpis { display: grid; grid-template-columns: repeat(auto-fit, minmax(175px, 1fr)); gap: 14px; margin: .4rem 0 1.2rem; }
.kpi {
    background: #fff; border: 1px solid #e2e8f0; border-top: 4px solid var(--accent); border-radius: 16px;
    padding: 14px 16px 12px; box-shadow: 0 3px 12px rgba(15,23,42,.06);
    transition: transform .25s ease, box-shadow .25s ease; font-family: 'Poppins', sans-serif;
}
.kpi:hover { transform: translateY(-5px); box-shadow: 0 14px 26px rgba(15,23,42,.13); }
.kpi-top { display: flex; align-items: center; justify-content: space-between; }
.kpi-icon { font-size: 1.5rem; }
.kpi-val { font-size: 1.9rem; font-weight: 700; color: #0f172a; line-height: 1.1; }
.kpi-label { color: #475569; font-weight: 600; font-size: .85rem; margin-top: .15rem; }
.kpi-hint { color: #94a3b8; font-size: .75rem; margin-top: .1rem; }

/* ---------- podium ---------- */
.podium { display: flex; align-items: flex-end; gap: 14px; font-family: 'Poppins', sans-serif; }
.pod {
    flex: 1; min-width: 0; background: #fff; border: 1px solid #e2e8f0; border-radius: 20px; padding: 16px 12px 14px; text-align: center;
    box-shadow: 0 4px 14px rgba(15,23,42,.07); transition: transform .25s ease, box-shadow .25s ease; animation: fadeUp .7s ease both;
}
.pod:hover { transform: translateY(-6px); box-shadow: 0 16px 30px rgba(15,23,42,.14); }
.pod.first { padding-top: 30px; padding-bottom: 22px; background: linear-gradient(180deg, #fffbeb, #ffffff 60%); border-color: #fcd34d; }
.pod .medal { font-size: 2.1rem; line-height: 1; }
.pod .rk { color: #94a3b8; font-size: .72rem; margin-top: .15rem; }
.pod .pname { font-weight: 700; color: #0f172a; font-size: .98rem; margin: .45rem 0 .7rem; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.pod .stats { display: flex; justify-content: center; gap: 12px; margin-top: .8rem; color: #64748b; font-size: .72rem; }
.pod .stats b { display: block; color: #0f172a; font-size: .92rem; }
.ring {
    --size: 78px; width: var(--size); height: var(--size); margin: 0 auto; border-radius: 50%;
    background: conic-gradient(var(--c) calc(var(--p) * 1%), #e2e8f0 0); display: grid; place-items: center;
}
.ring.big { --size: 96px; }
.ring span {
    width: calc(100% - 14px); height: calc(100% - 14px); border-radius: 50%; background: #fff;
    display: grid; place-items: center; font-weight: 700; font-size: 1.05rem; color: #0f172a;
}
.ring.big span { font-size: 1.3rem; }

/* ---------- attention card ---------- */
.attn {
    background: linear-gradient(180deg, #fef2f2, #ffffff 70%); border: 1px solid #fecaca; border-radius: 20px;
    padding: 18px 16px; text-align: center; box-shadow: 0 4px 14px rgba(239,68,68,.10); animation: fadeUp .7s ease both;
    font-family: 'Poppins', sans-serif;
}
.attn .a-badge { display: inline-block; background: #fee2e2; color: #b91c1c; font-weight: 600; font-size: .75rem; padding: .2rem .7rem; border-radius: 99px; margin-bottom: .7rem; }
.attn .pname { font-weight: 700; color: #0f172a; margin: .6rem 0 .2rem; }
.attn .a-note { color: #64748b; font-size: .78rem; }

/* ---------- sidebar ---------- */
section[data-testid="stSidebar"] { background: linear-gradient(180deg, #eff6ff, #f1f5f9); border-right: 1px solid #e2e8f0; }
section[data-testid="stSidebar"] pre { white-space: pre-wrap; word-break: break-word; }
.wrow { margin: .6rem 0; font-family: 'Poppins', sans-serif; }
.wlabel { display: flex; justify-content: space-between; font-size: .84rem; color: #334155; font-weight: 500; }
.wbar { height: 9px; border-radius: 99px; background: #e2e8f0; overflow: hidden; margin-top: .25rem; }
.wbar i { display: block; height: 100%; border-radius: 99px; background: linear-gradient(90deg, #2563eb, #06b6d4); animation: grow 1.1s ease both; }

/* ---------- native widgets ---------- */
h1, h2, h3, h4 { font-family: 'Poppins', sans-serif !important; color: #1e3a8a; }

.stTabs [data-baseweb="tab-list"] {
    gap: 6px; background: #ffffff; border: 1px solid #e2e8f0; border-radius: 16px; padding: 6px; box-shadow: 0 3px 12px rgba(15,23,42,.06);
}
.stTabs [data-baseweb="tab"] { border-radius: 11px; padding: 9px 18px; height: auto; font-weight: 600; transition: background .2s ease; }
.stTabs [data-baseweb="tab"]:hover { background: #eff6ff; }
.stTabs [aria-selected="true"] { background: linear-gradient(120deg, #2563eb, #06b6d4); }
.stTabs [aria-selected="true"] p { color: #ffffff !important; }
.stTabs [data-baseweb="tab-highlight"], .stTabs [data-baseweb="tab-border"] { display: none; }

[data-testid="stFileUploaderDropzone"] {
    border: 2px dashed #93c5fd; border-radius: 16px; background: #eff6ff; transition: all .25s ease;
}
[data-testid="stFileUploaderDropzone"]:hover { border-color: #2563eb; background: #dbeafe; transform: scale(1.01); }

.stButton > button, .stDownloadButton > button {
    border-radius: 12px; font-weight: 600; padding: .6rem 1.2rem; transition: transform .2s ease, box-shadow .2s ease;
}
.stButton > button:hover, .stDownloadButton > button:hover { transform: translateY(-2px); box-shadow: 0 8px 18px rgba(37,99,235,.22); }
.stButton > button[kind="primary"] {
    background: linear-gradient(120deg, #2563eb, #06b6d4); border: none; color: #fff; animation: pulseGlow 2.4s ease-in-out infinite;
}
.stButton > button[kind="primary"]:disabled { animation: none; opacity: .5; }

[data-testid="stExpander"] {
    border: 1px solid #e2e8f0; border-radius: 14px; background: #ffffff; box-shadow: 0 2px 8px rgba(15,23,42,.05);
    transition: box-shadow .2s ease;
}
[data-testid="stExpander"]:hover { box-shadow: 0 8px 18px rgba(15,23,42,.10); }
[data-testid="stAlert"] { border-radius: 14px; }
[data-testid="stDataFrame"] { border-radius: 14px; overflow: hidden; border: 1px solid #e2e8f0; box-shadow: 0 2px 8px rgba(15,23,42,.05); }
[data-testid="stVegaLiteChart"], .stVegaLiteChart { background: #ffffff; border: 1px solid #e2e8f0; border-radius: 16px; padding: 10px; box-shadow: 0 3px 12px rgba(15,23,42,.05); }

.app-footer { text-align: center; color: #94a3b8; font-size: .82rem; margin-top: 2.4rem; padding-top: 1rem; border-top: 1px solid #e2e8f0; font-family: 'Poppins', sans-serif; }

@media (prefers-reduced-motion: reduce) { * { animation: none !important; transition: none !important; } }
@media (max-width: 700px) {
    .hero { flex-direction: column; text-align: center; padding: 1.6rem 1.2rem; }
    .hero-title { font-size: 1.7rem; }
    .podium { flex-direction: column; align-items: stretch; }
}
</style>
"""


# --------------------------------------------------------------------------
# HTML builders (each returns a single line)
# --------------------------------------------------------------------------
def hero(title: str, subtitle: str, chips: list[str]) -> str:
    chips_html = "".join(f'<span class="chip">{esc(c)}</span>' for c in chips)
    return (
        '<div class="hero">'
        '<span class="blob b1"></span><span class="blob b2"></span><span class="blob b3"></span>'
        '<div class="hero-emoji">📦</div>'
        f'<div class="hero-body"><div class="hero-title">{esc(title)}</div>'
        f'<div class="hero-sub">{esc(subtitle)}</div><div class="chips">{chips_html}</div></div>'
        "</div>"
    )


def section_title(title: str, sub: str = "") -> str:
    sub_html = f'<div class="st-sub">{esc(sub)}</div>' if sub else ""
    return f'<div class="section-title"><div class="st-h">{esc(title)}</div>{sub_html}<div class="st-bar"></div></div>'


def steps_html(steps: list[tuple[str, str, str]]) -> str:
    """steps = [(icon, title, text), ...]"""
    cards = "".join(
        f'<div class="step" style="animation-delay:{i * 0.12:.2f}s"><div class="num">{i + 1}</div>'
        f'<div class="s-icon">{esc(icon)}</div><div class="s-title">{esc(t)}</div><div class="s-text">{esc(text)}</div></div>'
        for i, (icon, t, text) in enumerate(steps)
    )
    return f'<div class="steps">{cards}</div>'


def kpi_grid(items: list[dict]) -> str:
    """items = [{icon, label, value, hint, color}, ...]"""
    cards = "".join(
        f'<div class="kpi reveal" style="--accent:{esc(it.get("color", "#2563eb"))};animation-delay:{i * 0.07:.2f}s">'
        f'<div class="kpi-top"><div class="kpi-val">{esc(it["value"])}</div><div class="kpi-icon">{esc(it["icon"])}</div></div>'
        f'<div class="kpi-label">{esc(it["label"])}</div><div class="kpi-hint">{esc(it.get("hint", ""))}</div></div>'
        for i, it in enumerate(items)
    )
    return f'<div class="kpis">{cards}</div>'


def _ring(score: float, big: bool = False) -> str:
    _, colour = tier(score)
    pct = max(0.0, min(100.0, float(score)))
    cls = "ring big" if big else "ring"
    return f'<div class="{cls}" style="--p:{pct:.1f};--c:{colour}"><span>{pct:.0f}</span></div>'


def podium_html(rows: list[dict]) -> str:
    """rows = best first. Each: name, rank, score, on_time (%), rejection (%), price, orders."""
    medals = ["🥇", "🥈", "🥉"]
    cards = {}
    for pos, r in enumerate(rows[:3]):
        first = pos == 0
        cards[pos] = (
            f'<div class="pod{" first" if first else ""}" style="animation-delay:{pos * 0.12:.2f}s">'
            f'<div class="medal">{medals[pos]}</div><div class="rk">Overall rank #{int(r["rank"])}</div>'
            f'<div class="pname" title="{esc(r["name"])}">{esc(r["name"])}</div>'
            f'{_ring(r["score"], big=first)}'
            f'<div class="stats"><span><b>{r["on_time"]:.0f}%</b>on time</span>'
            f'<span><b>{r["rejection"]:.1f}%</b>rejected</span><span><b>{r["price"]:.2f}</b>avg price</span></div>'
            "</div>"
        )
    # classic podium order: 2nd, 1st, 3rd
    order = [1, 0, 2] if len(cards) == 3 else list(range(len(cards)))
    return '<div class="podium">' + "".join(cards[i] for i in order) + "</div>"


def attention_html(name: str, score: float, note: str = "") -> str:
    note_html = f'<div class="a-note">{esc(note)}</div>' if note else ""
    return (
        '<div class="attn"><span class="a-badge">⚠️ Lowest score</span>'
        f'{_ring(score)}<div class="pname">{esc(name)}</div>'
        '<div class="a-note">Improvement email is drafted for this supplier in the AI tab.</div>'
        f"{note_html}</div>"
    )


def weights_html(weights: dict) -> str:
    labels = {"delivery": "🚚 Delivery (on-time)", "quality": "🔧 Quality (1 − rejection)", "cost": "💰 Cost"}
    rows = "".join(
        f'<div class="wrow"><div class="wlabel"><span>{labels.get(k, k)}</span><b>{v:.0%}</b></div>'
        f'<div class="wbar"><i style="width:{v * 100:.0f}%"></i></div></div>'
        for k, v in weights.items()
    )
    return rows


def footer_html() -> str:
    return (
        '<div class="app-footer">Built with Streamlit · pandas · Groq &nbsp;|&nbsp; '
        "Ranking = coded formula, AI only writes text &nbsp;|&nbsp; Use synthetic or non-confidential data only</div>"
    )


# --------------------------------------------------------------------------
# Streamlit glue (imported lazily so the builders above can be previewed without Streamlit)
# --------------------------------------------------------------------------
def inject() -> None:
    """Call once, right after st.set_page_config()."""
    import streamlit as st

    st.markdown(CSS, unsafe_allow_html=True)


def render(html_str: str) -> None:
    import streamlit as st

    st.markdown(html_str, unsafe_allow_html=True)
