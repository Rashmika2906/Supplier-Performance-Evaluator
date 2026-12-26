# Prompt templates: before and after

Five prompt templates. Each has a **v1 (before)** and a **v2 (after)** file, and every output is **scored by fixed rules** (word counts, format, "quotes the real figure", "invented a number"), never by another AI. That keeps before/after scores fair and repeatable.

| # | Template | Used in the app? | v1 (before) | v2 (after) |
|---|----------|------------------|-------------|------------|
| 01 | Supplier review note (JSON) | yes (`prompts/review_note.txt` = v2) | the original prompt, ends "Keep each point concrete." | the ONE change: ends "Every strength and issue must cite at least one figure from the data." |
| 02 | Improvement email | yes (`prompts/improvement_email.txt` = v2) | naive one-line request | role, tone rules, word limit, placeholders, no rank or score mentioned |
| 03 | Supplier-base summary | yes (`prompts/base_summary.txt` = v2) | naive one-line request | exactly one paragraph, 80-120 words, name top and lowest supplier |
| 04 | Data-quality explainer | no (lab only) | "Explain these data warnings." | plain English, one bullet per warning, max 25 words, with a fix hint |
| 05 | Management slide outline | no (lab only) | "Make a slide outline." | exactly 5 slides, 2-3 short bullets each, only the given figures |

Files: `NN_name.v1.txt` and `NN_name.v2.txt` (system prompt, a `=====USER=====` line, then the user prompt with `{{placeholders}}`).

## The checks (in `prompt_lab.py`)
- **01:** valid JSON; 1-3 strengths and 0-3 issues; every point cites a figure; no invented numbers; one-sentence recommendation; neutral words.
- **02:** starts with `Subject:`; body 120-200 words; quotes the on-time and rejection figures; no invented numbers; no rank/score mention; `[Your Name]` placeholder; invites a call; neutral words.
- **03:** one paragraph; 80-120 words; names top and lowest supplier; quotes overall on-time; no bullets; no invented numbers.
- **04:** one bullet per warning; each 25 words or fewer; mentions every row count; no jargon; each bullet says how to fix; 150 words or fewer; no invented numbers.
- **05:** exactly 5 titled slides; 2-3 bullets each; bullets 15 words or fewer; names top and lowest supplier; no invented numbers; 220 words or fewer.

"Invented number" = a number that is not (a rounding of) one supplied in the prompt. Whole numbers 1-10 and years are ignored; round targets such as 95% are allowed in the email, the slide outline and the review note's recommendation, because those may propose targets.

## Run the experiment (needs your Groq key in `.env`)
```bash
python scripts/run_prompt_ab.py            # all 5 templates, 3 runs per version (about 30 AI calls)
python scripts/run_prompt_ab.py --only 01  # just the mini-project's ONE prompt change
```
It writes `results.md` (a table of before/after scores, which checks failed, and one sample output per version) and `results.json` in this folder. **Commit `results.md`.** The verdict column is computed from the numbers (5 points or more counts as better or worse).

## Honest notes
- v1 for 02-05 are deliberately plain first attempts, so the improvement they show is the value of constraints, not magic.
- 01's v1 is the app's original prompt, so its change is small. A result of "no clear change" is a valid, honest finding.
- Scores come from rules, and rules can be wrong. Read the sample outputs in `results.md` too.
