"""All Groq / LLM calls live here. The LLM only WRITES TEXT.

It never ranks suppliers and never computes numbers: every figure it sees was
already computed by pandas in scoring.py, and we send it only the few fields a
prompt needs (never the whole CSV).
"""
from __future__ import annotations

import datetime as _dt
import json
import math
import os
import re
from pathlib import Path

PROMPT_DIR = Path(__file__).parent / "prompts"
# llama-3.3-70b-versatile was retired by Groq on 16 Aug 2026 (HTTP 404), so the default is its replacement.
DEFAULT_MODEL = "openai/gpt-oss-120b"
# Reasoning models "think" before they answer and the thinking counts against max_tokens.
# A small limit leaves nothing for the answer ("empty response"), so every call gets at least this much room.
MIN_OUTPUT_TOKENS = 4000
REASONING_EFFORT = "low"
PROMPT_SPLIT = "=====USER====="

# Words that do not belong in a neutral, professional supplier email.
BANNED_PHRASES = [
    "unacceptable",
    "incompetent",
    "lawsuit",
    "legal action",
    "blacklist",
    "pathetic",
    "terrible",
    "useless",
]


class LLMError(Exception):
    """Something went wrong with ONE AI call. Message is user-facing."""


class InvalidAIOutput(LLMError):
    """The model answered, but not in a usable format."""


class LLMFatalError(LLMError):
    """No point trying more calls (missing key, bad key, no network)."""


# --------------------------------------------------------------------------
# Config helpers
# --------------------------------------------------------------------------
def _load_env() -> None:
    try:
        from dotenv import load_dotenv

        load_dotenv(override=True)  # a changed .env must win over a value loaded earlier
    except ImportError:
        pass


def _secret(name: str) -> str | None:
    """Look in st.secrets first (Streamlit Cloud), then environment / .env."""
    try:
        import streamlit as st

        value = st.secrets.get(name)
        if value:
            return str(value)
    except Exception:  # no secrets file, or not running inside Streamlit
        pass
    _load_env()
    return os.getenv(name)


def get_api_key() -> str | None:
    return _secret("GROQ_API_KEY")


def get_model() -> str:
    return _secret("GROQ_MODEL") or DEFAULT_MODEL


# --------------------------------------------------------------------------
# Prompt loading
# --------------------------------------------------------------------------
def load_prompt(name: str) -> tuple[str, str]:
    """Returns (system_prompt, user_template) from prompts/<name>.txt"""
    text = (PROMPT_DIR / f"{name}.txt").read_text(encoding="utf-8")
    if PROMPT_SPLIT not in text:
        raise LLMError(f"Prompt file {name}.txt is missing the {PROMPT_SPLIT} divider.")
    system, user = text.split(PROMPT_SPLIT, 1)
    return system.strip(), user.strip()


# --------------------------------------------------------------------------
# The one place that talks to Groq
# --------------------------------------------------------------------------
def _chat(system: str, user: str, *, json_mode: bool = False, max_tokens: int = 600) -> str:
    key = get_api_key()
    if not key:
        raise LLMFatalError(
            "GROQ_API_KEY not found. Add it to .env (local) or to the app Secrets "
            "(Streamlit Cloud). The scorecard still works without it."
        )
    try:
        import groq
        from groq import Groq
    except ImportError as exc:
        raise LLMFatalError("The 'groq' package is not installed (pip install groq).") from exc

    client = Groq(api_key=key, timeout=30.0, max_retries=1)
    kwargs = dict(
        model=get_model(),
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        temperature=0.3,
        max_tokens=max(max_tokens, MIN_OUTPUT_TOKENS),
        extra_body={"reasoning_effort": REASONING_EFFORT},
    )
    if json_mode:
        kwargs["response_format"] = {"type": "json_object"}

    try:
        resp = client.chat.completions.create(**kwargs)
    except groq.AuthenticationError as exc:
        raise LLMFatalError("Groq rejected the API key. Check GROQ_API_KEY.") from exc
    except groq.RateLimitError as exc:
        raise LLMError("Groq rate limit reached. Wait a minute and try again.") from exc
    except groq.APIConnectionError as exc:
        raise LLMFatalError("Could not reach the Groq API. Check your internet connection.") from exc
    except groq.APIStatusError as exc:
        raise LLMError(
            f"Groq API error {exc.status_code}. If this mentions the model, "
            f"set GROQ_MODEL to a model listed on console.groq.com/docs/models."
        ) from exc

    text = resp.choices[0].message.content if resp.choices else None
    if not text or not text.strip():
        raise InvalidAIOutput("The AI returned an empty response.")
    return text.strip()


# --------------------------------------------------------------------------
# Payload builders: only the fields each prompt needs
# --------------------------------------------------------------------------
def _num(x, nd: int = 1):
    if x is None:
        return None
    try:
        if math.isnan(float(x)):
            return None
    except (TypeError, ValueError):
        return None
    return round(float(x), nd)


def supplier_payload(row) -> dict:
    """Facts about ONE supplier. All values were computed by pandas."""
    on_time = _num(row["on_time_rate"] * 100) if _num(row["on_time_rate"]) is not None else None
    rej = _num(row["rejection_rate"] * 100) if _num(row["rejection_rate"]) is not None else None
    cost = _num(row["cost_score"], 4)
    premium = _num((1 / cost - 1) * 100) if cost else None
    return {
        "supplier": str(row["supplier"]),
        "rank": int(row["rank"]) if _num(row["rank"]) is not None else None,
        "score_out_of_100": _num(row["score"]),
        "on_time_delivery_pct": on_time,
        "rejection_pct": rej,
        "avg_unit_price": _num(row["avg_unit_price"], 2),
        "price_premium_over_cheapest_supplier_pct": premium,
        "avg_days_late_when_late_or_on_time": _num(row["avg_delay_days"]),
        "received_orders": int(row["received_orders"]),
        "pending_orders": int(row["pending_orders"]),
        "low_sample_warning": bool(row["low_sample"]),
    }


def _fill(template: str, **values) -> str:
    for key, val in values.items():
        template = template.replace("{{" + key + "}}", val)
    return template


# --------------------------------------------------------------------------
# Output validation
# --------------------------------------------------------------------------
def _strip_fences(text: str) -> str:
    text = text.strip()
    text = re.sub(r"^```(?:json)?\s*", "", text)
    text = re.sub(r"\s*```$", "", text)
    return text.strip()


def parse_review_json(text: str) -> dict:
    """Validate the review-note JSON. Raises InvalidAIOutput if unusable."""
    try:
        data = json.loads(_strip_fences(text))
    except json.JSONDecodeError as exc:
        raise InvalidAIOutput("The AI did not return valid JSON.") from exc
    if not isinstance(data, dict):
        raise InvalidAIOutput("The AI JSON was not an object.")
    strengths, issues, rec = data.get("strengths"), data.get("issues"), data.get("recommendation")
    if not isinstance(strengths, list) or not all(isinstance(s, str) for s in strengths):
        raise InvalidAIOutput("The AI JSON had no valid 'strengths' list.")
    if not isinstance(issues, list) or not all(isinstance(s, str) for s in issues):
        raise InvalidAIOutput("The AI JSON had no valid 'issues' list.")
    if not isinstance(rec, str) or not rec.strip():
        raise InvalidAIOutput("The AI JSON had no 'recommendation'.")
    if not strengths and not issues:
        raise InvalidAIOutput("The AI review had neither strengths nor issues.")
    return {
        "strengths": [s.strip() for s in strengths if s.strip()],
        "issues": [s.strip() for s in issues if s.strip()],
        "recommendation": rec.strip(),
    }


def validate_email(text: str) -> str:
    text = text.strip()
    if not text.lower().startswith("subject:"):
        raise InvalidAIOutput("The email draft has no 'Subject:' line.")
    if len(text) < 200:
        raise InvalidAIOutput("The email draft is too short to be usable.")
    lowered = text.lower()
    for phrase in BANNED_PHRASES:
        if phrase in lowered:
            raise InvalidAIOutput(f"The email draft used non-neutral wording ('{phrase}').")
    return text


def validate_summary(text: str) -> str:
    one_paragraph = " ".join(text.split())
    if len(one_paragraph) < 60:
        raise InvalidAIOutput("The summary was too short to be usable.")
    return one_paragraph


def _retry_once(fn):
    """Run fn(); if the model's output is unusable, try one more time."""
    try:
        return fn()
    except InvalidAIOutput:
        return fn()


# --------------------------------------------------------------------------
# The three AI features
# --------------------------------------------------------------------------
def generate_review_note(row, stats: dict) -> dict:
    system, user_t = load_prompt("review_note")
    user = _fill(
        user_t,
        metrics_json=json.dumps(supplier_payload(row), indent=2),
        benchmarks_json=json.dumps(
            {
                "overall_on_time_pct": stats.get("overall_on_time_pct"),
                "overall_rejection_pct": stats.get("overall_rejection_pct"),
                "average_score": stats.get("average_score"),
            },
            indent=2,
        ),
    )
    return _retry_once(lambda: parse_review_json(_chat(system, user, json_mode=True)))


def generate_email(row) -> str:
    system, user_t = load_prompt("improvement_email")
    user = _fill(user_t, metrics_json=json.dumps(supplier_payload(row), indent=2))
    return _retry_once(lambda: validate_email(_chat(system, user, max_tokens=700)))


def generate_summary(card, stats: dict) -> str:
    system, user_t = load_prompt("base_summary")
    table = [
        {
            "supplier": str(r["supplier"]),
            "rank": int(r["rank"]),
            "score": _num(r["score"]),
            "on_time_pct": _num(r["on_time_rate"] * 100),
            "rejection_pct": _num(r["rejection_rate"] * 100),
            "avg_unit_price": _num(r["avg_unit_price"], 2),
        }
        for _, r in card[card["score"].notna()].iterrows()
    ]
    user = _fill(
        user_t,
        stats_json=json.dumps(stats, indent=2),
        table_json=json.dumps(table, indent=2),
    )
    return _retry_once(lambda: validate_summary(_chat(system, user, max_tokens=400)))


# --------------------------------------------------------------------------
# Download text
# --------------------------------------------------------------------------
def notes_to_markdown(card, notes: dict, model: str) -> str:
    lines = [
        "# Quarterly Supplier Review Notes",
        "",
        f"_Generated {_dt.date.today().isoformat()} with model `{model}`. "
        "Ranks and scores come from the coded formula; the AI only wrote the text._",
        "",
    ]
    for _, row in card.iterrows():
        score = "not scored" if _num(row["score"]) is None else f"{row['score']:.1f}/100"
        rank = "-" if _num(row["rank"]) is None else f"#{int(row['rank'])}"
        lines += [f"## {rank} {row['supplier']} ({score})", ""]
        note = notes.get(row["supplier"])
        if isinstance(note, dict):
            lines.append("**Strengths**")
            lines += [f"- {s}" for s in note["strengths"]] or ["- (none noted)"]
            lines += ["", "**Issues**"]
            lines += [f"- {s}" for s in note["issues"]] or ["- (none noted)"]
            lines += ["", f"**Recommendation:** {note['recommendation']}", ""]
        else:
            lines += [f"_{note or 'No note generated.'}_", ""]
    return "\n".join(lines)
