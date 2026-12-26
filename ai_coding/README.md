# AI coding: code + bugs found and fixed

**Tool:** Claude (Claude Code / Claude chat). **Project:** AI-38 Supplier Performance Evaluator.

> Everything below really happened while building this project. The code was written with AI help; the bugs were found by running it (on a laptop, on Streamlit Cloud, and with automated tests), and each was fixed and then locked in with a test. Edit the wording so it sounds like you.

## 1. What the AI wrote

| File | What it does | How it was produced |
|------|--------------|--------------------|
| `scoring.py` | validates the CSV, computes on-time / rejection / cost, weighted score and rank (pandas only) | generated from the assignment PDF, then checked by hand (see `test-log.md`) |
| `llm.py` | the only place that calls Groq; checks the AI's JSON, email and summary; turns every failure into a clear message | generated, then debugged (bugs 1-3 below) |
| `app.py`, `styles.py` | the Streamlit pages | generated and redesigned twice |
| `tests/` | 66 automated tests | generated alongside the code |

The prompt used to start: *"Here is my assignment PDF. Give me the entire project code files, tell me what is happening, and how to set everything up."*

## 2. Bugs found and fixed

### Bug 1: HTTP 404 from Groq (retired model)
- **Symptom:** the app showed `Could not write the summary: Groq API error 404`.
- **Cause:** the first version used `llama-3.3-70b-versatile`. Groq's deprecation page lists it as shut down on 16 Aug 2026.
- **Fix:** switched to Groq's recommended replacement, and made the model changeable with `GROQ_MODEL` so a future retirement is a one-line change.
```python
# before
DEFAULT_MODEL = "llama-3.3-70b-versatile"
# after
DEFAULT_MODEL = "openai/gpt-oss-120b"
```
- **Test:** `test_bug1_default_model_is_not_the_retired_one`, `test_bug1_a_404_becomes_a_clear_message_that_names_the_fix`.

### Bug 2: "The AI returned an empty response"
- **Symptom:** after Bug 1 was fixed, every AI call came back empty.
- **Cause:** `gpt-oss` is a *reasoning* model. It thinks first, and that hidden thinking is counted against `max_tokens`. The code allowed only 400 to 700 tokens, so nothing was left for the answer.
- **Fix:** every call now gets at least 4000 tokens, and the model is asked to keep its thinking short.
```python
# before
temperature=0.3,
max_tokens=max_tokens,                      # 400 (summary) or 700 (email)
# after
temperature=0.3,
max_tokens=max(max_tokens, MIN_OUTPUT_TOKENS),   # MIN_OUTPUT_TOKENS = 4000
extra_body={"reasoning_effort": "low"},
```
- **Test:** `test_bug2_reasoning_models_get_enough_token_room`, `test_bug2_an_empty_answer_is_reported_not_shown_as_blank`.

### Bug 3: "Groq rejected the API key"
- **Symptom:** a red message, although a key had been added.
- **Cause (two mistakes):** (a) the real key was pasted into `.env.example` (the template that goes to GitHub) with quotes, while `.env` still held the placeholder; (b) `load_dotenv()` does not replace a value that is already loaded, so edits to `.env` were ignored until restart.
- **Fix:** key moved to `.env` (git-ignored); `.env.example` restored to the placeholder; `load_dotenv(override=True)`. The exposed key was deleted on the Groq console and a new one created. On Streamlit Cloud the key lives only in the app's Secrets.
- **Lesson:** a key in any file that is committed or photographed counts as leaked.
- **Test:** `test_bug3_wrong_key_is_a_fatal_clear_message`.

### Bug 4: a supplier with one perfect order ranked #1
- **Symptom:** in the scorecard, "Zenith Micro Parts" (one order) came first with 97.0.
- **Cause:** the formula is correct, but one order proves very little.
- **Fix:** suppliers with fewer than 3 received orders are flagged "low confidence" and are kept off the podium. The ranking formula itself was NOT changed, because the assignment says ranking must come only from the coded score.
- **Test:** `test_supplier_with_one_order_is_scored_but_flagged`.

### Bug 5: uploaded file read twice (found in code review)
- **Cause:** Streamlit reruns the script after every click, and a file already read once returns "empty" the second time.
- **Fix:** `source.seek(0)` before `pd.read_csv(...)` in `read_csv_safely`.

### Bug 6: a bug the AI itself introduced, caught by the tests
- **What happened:** while silencing a pandas warning, a new `import warnings` hid a local list that was also called `warnings`. Result: `AttributeError: 'list' object has no attribute 'catch_warnings'`.
- **How it was caught:** the test suite failed immediately (collection error), before anything was shown to a user.
- **Fix:** `import warnings as _warnings`.
- **Lesson:** AI-written changes need the same testing as any other code.

## 3. How the AI's code was checked
- `python -m pytest -v` runs 66 tests offline (no API key needed): scoring, validation, AI-output checks, prompt checks and the regression tests above.
- Two suppliers' scores were recalculated by hand with plain Python (see `test-log.md`).
- The AI step is tested with a fake Groq, so tests never depend on the network or the model.
