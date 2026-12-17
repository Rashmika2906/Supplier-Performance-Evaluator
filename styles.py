"""Look and feel for the app (CSS only; no business logic here)."""
import streamlit as st

CSS = """
<style>
/* page width and spacing */
.block-container { padding-top: 2rem; max-width: 1250px; }

/* hero banner */
.hero {
    background: linear-gradient(120deg, #1e3a8a 0%, #2563eb 55%, #0ea5e9 100%);
    border-radius: 16px; padding: 1.6rem 2rem; margin-bottom: 1.2rem; color: #fff;
    box-shadow: 0 6px 18px rgba(37, 99, 235, 0.25);
}
.hero h1 { color: #fff !important; margin: 0; padding: 0; font-size: 2.1rem; }
.hero p  { color: #dbeafe; margin: .4rem 0 0 0; font-size: 1.02rem; }

/* metric cards */
[data-testid="stMetric"] {
    background: #ffffff; border: 1px solid #e2e8f0; border-radius: 14px;
    padding: 14px 18px; box-shadow: 0 2px 8px rgba(15, 23, 42, 0.06);
}
[data-testid="stMetricLabel"] p { color: #64748b; font-size: .85rem; }
[data-testid="stMetricValue"]   { color: #1e3a8a; font-weight: 700; }

/* section headings */
h2, h3 { color: #1e3a8a; }

/* buttons */
.stButton > button, .stDownloadButton > button {
    border-radius: 10px; font-weight: 600; padding: .55rem 1.1rem;
}
.stButton > button[kind="primary"] {
    background: linear-gradient(120deg, #2563eb, #0ea5e9); border: none; color: #fff;
}
.stButton > button[kind="primary"]:hover { filter: brightness(1.08); }

/* expanders (review notes) */
[data-testid="stExpander"] {
    border: 1px solid #e2e8f0; border-radius: 12px; background: #ffffff;
    box-shadow: 0 1px 4px rgba(15, 23, 42, 0.05);
}

/* tables / dataframes */
[data-testid="stDataFrame"] { border-radius: 12px; overflow: hidden; border: 1px solid #e2e8f0; }

/* sidebar */
section[data-testid="stSidebar"] { background: #f1f5f9; }
section[data-testid="stSidebar"] pre { white-space: pre-wrap; word-break: break-word; }

/* hide Streamlit footer */
footer { visibility: hidden; }
</style>
"""


def inject() -> None:
    """Call once, right after st.set_page_config()."""
    st.markdown(CSS, unsafe_allow_html=True)


def hero(title: str, subtitle: str) -> None:
    st.markdown(
        f'<div class="hero"><h1>{title}</h1><p>{subtitle}</p></div>',
        unsafe_allow_html=True,
    )
