"""Prompt lab: five prompt templates, each in a v1 (before) and a v2 (after) version.

Every output is scored with plain rule-based checks (word counts, format, "does it
quote the real figures", "did it invent a number"...). No AI judges its own work, so
before/after scores are comparable and repeatable.

Run it with your Groq key:   python scripts/run_prompt_ab.py
The results are written to prompts/templates/results.md and results.json.
"""
from __future__ import annotations

import datetime as _dt
import json
import re
import time
from pathlib import Path

import pandas as pd

import llm
import scoring

ROOT = Path(__file__).parent
TEMPLATE_DIR = ROOT / "prompts/templates"
SAMPLE_CSV = ROOT / "data" / "purchase_orders.csv"

TEMPLATES = [
    {"id": "01", "name": "review_note", "title": "Supplier review note (JSON)", "json_mode": True},
    {"id": "02", "name": "improvement_email", "title": "Improvement email", "json_mode": False},
    {"id": "03", "name": "base_summary", "title": "Supplier-base summary", "json_mode": False},
    {"id": "04", "name": "data_quality_note", "title": "Data-quality explainer", "json_mode": False},
    {"id": "05", "name": "slide_outline", "title": "Management slide outline", "json_mode": False},
]
VERSIONS = ("v1", "v2")
JARGON_RE = re.compile(r"\b(dataframe|nan|nat|null|pandas|dtype|schema|pars(e|ed|ing))\b")
FIX_HINTS = ["check", "fix", "correct", "make sure", "ensure", "use ", "review", "update", "re-upload", "remove"]
BULLET_START = ("-", "*", "•")


# --------------------------------------------------------------------------
# Loading templates
# --------------------------------------------------------------------------
def template_path(t: dict, version: str) -> Path:
    return TEMPLATE_DIR / f"{t['id']}_{t['name']}.{version}.txt"


def load_template(t: dict, version: str) -> tuple[str, str]:
    text = template_path(t, version).read_text(encoding="utf-8")
    if llm.PROMPT_SPLIT not in text:
        raise ValueError(f"{template_path(t, version).name} is missing the {llm.PROMPT_SPLIT} divider")
    system, user = text.split(llm.PROMPT_SPLIT, 1)
    return system.strip(), user.strip()


def fill(template: str, values: dict) -> str:
    for key, val in values.items():
        template = template.replace("{{" + key + "}}", val)
    return template


# --------------------------------------------------------------------------
# Fixed test inputs (built from the bundled sample data, so the facts are real)
# --------------------------------------------------------------------------
def _numbers_in(obj) -> list[float]:
    """Every number found anywhere inside a nested dict / list / string."""
    found: list[float] = []
    if isinstance(obj, bool) or obj is None:
        return found
    if isinstance(obj, (int, float)):
        return [float(obj)]
    if isinstance(obj, str):
        return [float(x) for x in re.findall(r"\d+(?:\.\d+)?", obj)]
    if isinstance(obj, dict):
        for v in obj.values():
            found += _numbers_in(v)
    elif isinstance(obj, (list, tuple)):
        for v in obj:
            found += _numbers_in(v)
    return found


def messy_frame() -> pd.DataFrame:
    """60 sample rows with known problems injected, so the warnings have different counts."""
    df = pd.read_csv(SAMPLE_CSV).head(60).copy()
    df.loc[0:2, "order_date"] = "not-a-date"                    # 3 unreadable dates
    df.loc[3:4, "unit_price"] = -5                               # 2 bad prices
    df.loc[5:8, "received_date"] = df.loc[5:8, "expected_date"]  # make sure these are received...
    df.loc[5:8, "units_rejected"] = 99999                        # ...then 4 with rejected > ordered
    df.loc[9:13, "received_date"] = "2020-01-01"                 # 5 received before they were ordered
    df = pd.concat([df, df.iloc[[20, 21]]])                      # 2 duplicate po_ids
    return df


def build_inputs() -> dict[str, dict]:
    """Returns {template id: {"values": placeholder values, "ctx": facts the checks need}}."""
    clean, _ = scoring.validate_and_clean(pd.read_csv(SAMPLE_CSV))
    card = scoring.compute_scorecard(clean)
    stats = scoring.overall_stats(clean, card)
    worst = scoring.lowest_scoring(card)
    payload = llm.supplier_payload(worst)
    benchmarks = {
        "overall_on_time_pct": stats.get("overall_on_time_pct"),
        "overall_rejection_pct": stats.get("overall_rejection_pct"),
        "average_score": stats.get("average_score"),
    }
    table = [
        {
            "supplier": str(r["supplier"]), "rank": int(r["rank"]), "score": llm._num(r["score"]),
            "on_time_pct": llm._num(r["on_time_rate"] * 100), "rejection_pct": llm._num(r["rejection_rate"] * 100),
            "avg_unit_price": llm._num(r["avg_unit_price"], 2),
        }
        for _, r in card[card["score"].notna()].iterrows()
    ]
    _, warnings = scoring.validate_and_clean(messy_frame())
    warnings_text = "\n".join(f"- {w}" for w in warnings)

    base_ctx = {"stats": stats, "top": stats["top_supplier"], "lowest": stats["lowest_supplier"]}
    return {
        "01": {
            "values": {"metrics_json": json.dumps(payload, indent=2), "benchmarks_json": json.dumps(benchmarks, indent=2)},
            "ctx": {"payload": payload, "allowed": _numbers_in(payload) + _numbers_in(benchmarks)},
        },
        "02": {
            "values": {"metrics_json": json.dumps(payload, indent=2)},
            "ctx": {"payload": payload, "allowed": _numbers_in(payload)},
        },
        "03": {
            "values": {"stats_json": json.dumps(stats, indent=2), "table_json": json.dumps(table, indent=2)},
            "ctx": {**base_ctx, "allowed": _numbers_in(stats) + _numbers_in(table)},
        },
        "04": {
            "values": {"warnings_text": warnings_text},
            "ctx": {"warnings": warnings, "allowed": _numbers_in(warnings)},
        },
        "05": {
            "values": {"stats_json": json.dumps(stats, indent=2), "table_json": json.dumps(table, indent=2)},
            "ctx": {**base_ctx, "allowed": _numbers_in(stats) + _numbers_in(table)},
        },
    }


# --------------------------------------------------------------------------
# Check helpers
# --------------------------------------------------------------------------
_NUM = re.compile(r"\d+(?:\.\d+)?")


def invented_numbers(text: str, allowed: list[float], allow_round_targets: bool = False) -> list[str]:
    """Numbers in `text` that are not (a rounding of) a number we supplied.

    Ignored: whole numbers 1-10 (list numbering, "3 targets") and years 1900-2100.
    With allow_round_targets=True, whole numbers that are multiples of 5 (95%, 90%) are also
    ignored, because emails, next-step bullets and recommendations may propose round targets.
    """
    bad = []
    for m in _NUM.finditer(text):
        s = m.group()
        n = float(s)
        if "." not in s and (n <= 10 or 1900 <= n <= 2100):
            continue
        if allow_round_targets and "." not in s and n % 5 == 0:
            continue
        decimals = len(s.split(".")[1]) if "." in s else 0
        tol = 0.5 * 10 ** (-decimals) + 1e-9
        if not any(abs(n - a) <= tol for a in allowed):
            bad.append(s)
    return bad


def mentions_figure(text: str, value) -> bool:
    """True if `text` quotes `value` (allowing rounding to a whole number)."""
    if value is None:
        return True
    return any(abs(float(s) - float(value)) <= 0.51 for s in _NUM.findall(text))


def words(text: str) -> int:
    return len(text.split())


def neutral(text: str) -> bool:
    low = text.lower()
    return not any(p in low for p in llm.BANNED_PHRASES)


def _bullets(text: str) -> list[str]:
    return [ln.strip() for ln in text.splitlines() if ln.strip().startswith(BULLET_START)]


# --------------------------------------------------------------------------
# The checks for each template. Each returns [(check name, passed?, detail)]
# --------------------------------------------------------------------------
def checks_review_note(out: str, ctx: dict) -> list[tuple]:
    names = [
        "valid JSON with strengths, issues, recommendation",
        "1-3 strengths and 0-3 issues",
        "every point cites a figure",
        "no invented numbers",
        "recommendation is one sentence",
        "neutral wording",
    ]
    try:
        data = llm.parse_review_json(out)
    except llm.InvalidAIOutput as exc:
        return [(names[0], False, str(exc))] + [(n, False, "no valid JSON") for n in names[1:]]
    points = data["strengths"] + data["issues"]
    rec = data["recommendation"]
    # facts (strengths/issues) are strict; the recommendation may propose a round target
    bad = invented_numbers(" ".join(points), ctx["allowed"]) + invented_numbers(rec, ctx["allowed"], allow_round_targets=True)
    return [
        (names[0], True, ""),
        (names[1], 1 <= len(data["strengths"]) <= 3 and len(data["issues"]) <= 3, f"{len(data['strengths'])} strengths, {len(data['issues'])} issues"),
        (names[2], bool(points) and all(re.search(r"\d", p) for p in points), ""),
        (names[3], not bad, "invented: " + ", ".join(bad) if bad else ""),
        (names[4], len(re.findall(r"[.!?](?=\s|$)", rec)) <= 1, ""),
        (names[5], neutral(" ".join(points + [rec])), ""),
    ]


def checks_email(out: str, ctx: dict) -> list[tuple]:
    p = ctx["payload"]
    body = out.split("\n", 1)[1].strip() if "\n" in out else ""
    bad = invented_numbers(out, ctx["allowed"], allow_round_targets=True)
    low = out.lower()
    return [
        ("starts with a Subject: line", out.strip().lower().startswith("subject:"), ""),
        ("body is 120-200 words", 120 <= words(body) <= 200, f"{words(body)} words"),
        ("quotes the on-time figure", mentions_figure(out, p.get("on_time_delivery_pct")), ""),
        ("quotes the rejection figure", mentions_figure(out, p.get("rejection_pct")), ""),
        ("no invented numbers", not bad, "invented: " + ", ".join(bad) if bad else ""),
        ("does not mention rank or score", not re.search(r"\b(rank|ranking|ranked|score|scored)\b", low), ""),
        ("uses [Your Name] placeholder", "[your name]" in low, ""),
        ("invites a call", "call" in low, ""),
        ("neutral wording", neutral(out), ""),
    ]


def checks_summary(out: str, ctx: dict) -> list[tuple]:
    text = out.strip()
    bad = invented_numbers(text, ctx["allowed"])
    return [
        ("one paragraph (no line breaks)", "\n" not in text, ""),
        ("80-120 words", 80 <= words(text) <= 120, f"{words(text)} words"),
        ("names the top and the lowest supplier", ctx["top"] in text and ctx["lowest"] in text, ""),
        ("quotes the overall on-time figure", mentions_figure(text, ctx["stats"].get("overall_on_time_pct")), ""),
        ("no bullet points", not _bullets(text), ""),
        ("no invented numbers", not bad, "invented: " + ", ".join(bad) if bad else ""),
    ]


def checks_data_quality(out: str, ctx: dict) -> list[tuple]:
    warnings = ctx["warnings"]
    bullets = _bullets(out)
    low = out.lower()
    counts = [re.match(r"\s*(\d+)", w).group(1) for w in warnings if re.match(r"\s*(\d+)", w)]
    bad = invented_numbers(out, ctx["allowed"])
    return [
        ("one bullet per warning", len(bullets) == len(warnings), f"{len(bullets)} bullets for {len(warnings)} warnings"),
        ("each bullet is 25 words or fewer", bool(bullets) and all(words(b.lstrip("-*• ")) <= 25 for b in bullets), ""),
        ("mentions every row count", all(re.search(rf"\b{c}\b", out) for c in counts), ""),
        ("plain English (no jargon)", not JARGON_RE.search(low), ""),
        ("each bullet says how to fix it", bool(bullets) and all(any(h in b.lower() for h in FIX_HINTS) for b in bullets), ""),
        ("150 words or fewer in total", words(out) <= 150, f"{words(out)} words"),
        ("no invented numbers", not bad, "invented: " + ", ".join(bad) if bad else ""),
    ]


def checks_slides(out: str, ctx: dict) -> list[tuple]:
    heads = list(re.finditer(r"^\s*(?:#+\s*)?\**Slide\s+(\d+)\s*[:\-–]\s*(.+?)\**\s*$", out, re.M | re.I))
    numbers = [m.group(1) for m in heads]
    sections = []
    for i, m in enumerate(heads):
        end = heads[i + 1].start() if i + 1 < len(heads) else len(out)
        sections.append(out[m.end():end])
    counts = [len(_bullets(s)) for s in sections]
    all_bullets = [b for s in sections for b in _bullets(s)]
    bad = invented_numbers(out, ctx["allowed"], allow_round_targets=True)
    return [
        ("exactly 5 numbered slides with titles", numbers == ["1", "2", "3", "4", "5"], f"found slides {numbers}"),
        ("2-3 bullets on every slide", len(counts) == 5 and all(2 <= c <= 3 for c in counts), f"bullets per slide {counts}"),
        ("each bullet is 15 words or fewer", bool(all_bullets) and all(words(b.lstrip("-*• ")) <= 15 for b in all_bullets), ""),
        ("names the top and the lowest supplier", ctx["top"] in out and ctx["lowest"] in out, ""),
        ("no invented numbers", not bad, "invented: " + ", ".join(bad) if bad else ""),
        ("220 words or fewer in total", words(out) <= 220, f"{words(out)} words"),
    ]


CHECKS = {
    "01": checks_review_note,
    "02": checks_email,
    "03": checks_summary,
    "04": checks_data_quality,
    "05": checks_slides,
}


def score_output(tid: str, output: str, ctx: dict) -> dict:
    checks = CHECKS[tid](output, ctx)
    passed = sum(1 for _, ok, _ in checks if ok)
    return {
        "passed": passed,
        "total": len(checks),
        "pct": 100.0 * passed / len(checks),
        "failed": [(name, detail) for name, ok, detail in checks if not ok],
    }


# --------------------------------------------------------------------------
# Running the experiment
# --------------------------------------------------------------------------
def run_ab(runs: int = 3, chat=None, only: list[str] | None = None, log=print, pause: float = 0.4) -> dict:
    """Run every selected template, both versions, `runs` times each. Returns the results dict."""
    chat = chat or llm._chat
    inputs = build_inputs()
    results = {}
    for t in TEMPLATES:
        if only and t["id"] not in only:
            continue
        results[t["id"]] = {"title": t["title"], "name": t["name"]}
        for version in VERSIONS:
            system, user_t = load_template(t, version)
            user = fill(user_t, inputs[t["id"]]["values"])
            scored, errors, sample = [], [], ""
            for i in range(runs):
                try:
                    out = chat(system, user, json_mode=t["json_mode"], max_tokens=800)
                except llm.LLMFatalError:
                    raise
                except llm.LLMError as exc:
                    errors.append(str(exc))
                    log(f"  {t['id']} {version} run {i + 1}: ERROR {exc}")
                    continue
                s = score_output(t["id"], out, inputs[t["id"]]["ctx"])
                scored.append(s)
                sample = sample or out
                log(f"  {t['id']} {t['name']} {version} run {i + 1}: {s['passed']}/{s['total']} checks passed")
                time.sleep(pause)
            results[t["id"]][version] = {
                "runs_ok": len(scored),
                "errors": errors,
                "mean_pct": (sum(s["pct"] for s in scored) / len(scored)) if scored else None,
                "failed_counts": _count_failures(scored),
                "sample_output": sample,
            }
    return results


def _count_failures(scored: list[dict]) -> dict:
    counts: dict[str, int] = {}
    for s in scored:
        for name, _detail in s["failed"]:
            counts[name] = counts.get(name, 0) + 1
    return counts


def verdict(v1: float | None, v2: float | None) -> str:
    if v1 is None or v2 is None:
        return "not measured"
    delta = v2 - v1
    if delta >= 5:
        return "v2 better"
    if delta <= -5:
        return "v2 WORSE"
    return "no clear change"


def results_markdown(results: dict, model: str, runs: int) -> str:
    stamp = _dt.datetime.now().strftime("%Y-%m-%d %H:%M")
    lines = [
        "# Prompt before/after results",
        "",
        f"- Generated: {stamp} (by `scripts/run_prompt_ab.py`, not written by hand)",
        f"- Model: `{model}`; each version run {runs} time(s) per template on the same fixed input",
        "- Score = % of rule-based checks passed (average over the runs). The checks are in `prompt_lab.py`; no AI judges the output.",
        "- Verdict rule: a change of 5 points or more counts as better or worse; anything smaller is 'no clear change'.",
        "",
        "| # | Prompt | v1 (before) | v2 (after) | Change | Verdict |",
        "|---|--------|------------:|-----------:|-------:|---------|",
    ]
    for tid, r in results.items():
        a, b = r["v1"]["mean_pct"], r["v2"]["mean_pct"]
        fa = "n/a" if a is None else f"{a:.0f}%"
        fb = "n/a" if b is None else f"{b:.0f}%"
        ch = "n/a" if a is None or b is None else f"{b - a:+.0f}"
        lines.append(f"| {tid} | {r['title']} | {fa} | {fb} | {ch} | {verdict(a, b)} |")
    lines += ["", "## Which checks failed", ""]
    for tid, r in results.items():
        lines.append(f"### {tid} {r['title']}")
        for version in VERSIONS:
            v = r[version]
            failed = v["failed_counts"]
            text = "; ".join(f"{name} ({n}/{v['runs_ok']} runs)" for name, n in failed.items()) or "none"
            err = f" (errors: {len(v['errors'])})" if v["errors"] else ""
            lines.append(f"- **{version}**: {text}{err}")
        lines.append("")
    lines += ["## One sample output per version", ""]
    for tid, r in results.items():
        for version in VERSIONS:
            lines += [f"### {tid} {r['title']} - {version}", "", "```text", (r[version]["sample_output"] or "(no output)").strip(), "```", ""]
    return "\n".join(lines)


def save_results(results: dict, model: str, runs: int) -> Path:
    md = TEMPLATE_DIR / "results.md"
    md.write_text(results_markdown(results, model, runs), encoding="utf-8")
    (TEMPLATE_DIR / "results.json").write_text(
        json.dumps({"model": model, "runs": runs, "results": results}, indent=2), encoding="utf-8"
    )
    return md


def main(argv: list[str] | None = None) -> int:
    import argparse

    ap = argparse.ArgumentParser(description="Score every prompt template, v1 vs v2, with rule-based checks.")
    ap.add_argument("--runs", type=int, default=3, help="runs per version (default 3)")
    ap.add_argument("--only", default="", help="comma-separated template ids, e.g. 01,03")
    args = ap.parse_args(argv)
    only = [x.strip() for x in args.only.split(",") if x.strip()] or None
    print(f"Model: {llm.get_model()}  |  runs per version: {args.runs}")
    try:
        results = run_ab(runs=args.runs, only=only)
    except llm.LLMFatalError as exc:
        print(f"\nStopped: {exc}")
        return 1
    path = save_results(results, llm.get_model(), args.runs)
    print(f"\nDone. Results written to {path}")
    return 0
