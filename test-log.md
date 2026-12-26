# Test log

Two kinds of tests: **automated** (pytest, already run, no API key needed) and **live** (run in the app with a real Groq key; you must run these yourself and fill in the results).

Run automated tests: `python -m pytest -v`  ->  **66 passed** (last run 2026-12-25).

## A. Automated tests (run, results real)

| # | Test input | Expected | Result |
|---|-----------|----------|--------|
| 1 | CSV missing the `unit_price` column | Clear error naming the column | PASS |
| 2 | Empty CSV (headers only) | "The file is empty" error | PASS |
| 3 | Rows with rejected > ordered, and an unreadable date | Both rows skipped, 2 warnings | PASS |
| 4 | Duplicate `po_id` | Duplicate removed, warning shown | PASS |
| 5 | Hand-built supplier "Alpha" (4 orders) | Score 85.73 (matches hand calculation) | PASS |
| 6 | Hand-built supplier "Beta" with 1 **order not yet received** | Pending excluded from on-time/rejection; score 76.5 | PASS |
| 7 | Ranking order | Rank follows score only; Beta is lowest | PASS |
| 8 | received_date == expected_date | Counted as on time | PASS |
| 9 | **Supplier with one order** | Scored, flagged "low confidence" | PASS |
| 10 | Supplier with only unreceived orders | Not scored, ranked last, never chosen as "lowest" | PASS |
| 11 | All orders unreceived | No lowest supplier (no crash) | PASS |
| 12 | Single supplier in file | Cost score = 1.0 | PASS |
| 13 | Bundled sample CSV (181 rows) | Runs end to end, 14 pending, one-order supplier present, scores 0-100 and sorted | PASS |
| 14 | AI returns valid review JSON (also inside ``` fences) | Parsed | PASS |
| 15 | AI returns invalid JSON / wrong shape (5 variants) | Rejected with a clear error | PASS |
| 16 | AI email without "Subject:" or with "unacceptable" | Rejected (neutral-tone check) | PASS |
| 17 | AI output bad once, then good | Retried once, succeeds | PASS |
| 18 | AI output bad twice | Clear error, no crash | PASS |
| 19 | Missing `GROQ_API_KEY` | Clear "key not found" message | PASS |
| 20 | Prompt payload | Contains no raw rows / PO ids / dates | PASS |
| 21 | All 5 prompt templates (v1 and v2) load and fill with no `{{placeholder}}` left | Loads, fully filled | PASS |
| 22 | App prompt files vs v2 templates; review-note v1/v2 | Identical; differ by exactly one line | PASS |
| 23 | Rule checks on a good vs a bad output, for all 5 prompt types | Good passes every check, bad fails the right ones | PASS |
| 24 | Prompt experiment with a failing / fatal AI call | Error recorded, no crash; fatal error stops cleanly | PASS |
| 25 | Retired model name and a 404 from Groq | Default is not the retired model; clear message naming `GROQ_MODEL` | PASS |
| 26 | Reasoning model token limit (the "empty response" bug) | Every call gets at least 4000 tokens of room | PASS |

### Hand verification of 2 suppliers on the real sample CSV
Calculated again with plain Python (no pandas), using the formula in the README.

| Supplier | Received | On time | Rejected / ordered | Avg price | Cheapest avg price | Hand score | App score | Match |
|----------|---------:|--------:|-------------------:|----------:|-------------------:|-----------:|----------:|:-----:|
| Cobalt Metals | 30 | 18 | 296 / 8100 | 13.388 | 10.936 | 78.142 | 78.142 | YES |
| Apex Components | 31 | 30 | 63 / 7150 | 12.501 | 10.936 | 95.271 | 95.271 | YES |

Worked example (Cobalt): 0.40 x (18/30) + 0.35 x (1 - 296/8100) + 0.25 x (10.936/13.388) = 0.24 + 0.33722 + 0.20421 = 0.78142 -> **78.14**

## B. Live tests with Groq (YOU run these, then fill in)

| # | Test input | Expected | Result (PASS / FAIL + note) |
|---|-----------|----------|------------------------------|
| L1 | Sample CSV, click Generate | Notes for all 8 suppliers, email, summary | PASS on the live app (26 Dec 2026): the summary, 8 supplier notes and the email all appeared. |
| L2 | Same run: email is for the lowest supplier (Cobalt Metals) | Email names Cobalt Metals, neutral tone, has Subject line | PASS: addressed to the Cobalt Metals team, has a Subject line, polite tone. A [Company Name] placeholder is left to edit before sending. |
| L3 | Same run: figures quoted in notes match the scorecard | No invented numbers | PASS with a note: the figures in the summary and email (81.4%, 2.9%, 89.4, 97.0, 78.1, 60%, 3.7%, 30 orders, $13.39) match the scorecard. The email added the phrase "last quarter", which is not in the data, so emails must be checked before sending. |
| L4 | Remove `GROQ_API_KEY`, reload | Scorecard works, AI button disabled with warning | PASS (seen earlier, before the key was added to Streamlit Secrets): the live app showed "No GROQ_API_KEY found, so AI features are disabled" and the scorecard still worked. Not repeated after the fix. |
| L5 | Put a wrong key in `.env` | Clear "Groq rejected the API key" message | PASS (seen earlier while testing locally): the app showed "Groq rejected the API key". Also covered by the automated test `test_bug3_wrong_key_is_a_fatal_clear_message`. |
| L6 | Download all three files | CSV, Markdown, TXT open correctly | Not tested yet on the live app. |

## C. Prompt change (ONE change) - fill in honestly

See `prompts/CHANGELOG.md`. Automated before/after for all 5 templates: `prompts/templates/results.md` (generated by `python scripts/run_prompt_ab.py`).
- Baseline: run L1 on the sample CSV, save the notes for 3 suppliers.
- Change: last line of `prompts/review_note.txt` -> "Every strength and issue must cite at least one figure from the data."
- Re-test: same CSV, same 3 suppliers.
- Count how many strengths/issues cite a figure before vs after, and note any new problem.

| | Before | After |
|---|---|---|
| Points citing a figure (out of N) | | |
| Valid JSON on first try (out of 8) | | |
| Anything worse? | | |

Verdict (write what you actually saw, including "it did not help" if true):
