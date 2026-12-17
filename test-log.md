# Test log

Two kinds of tests: **automated** (pytest, already run, no API key needed) and **live** (run in the app with a real Groq key; you must run these yourself and fill in the results).

Run automated tests: `python -m pytest -v`  ->  **28 passed** (last run 2026-12-17).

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
| L1 | Sample CSV, click Generate | Notes for all 8 suppliers, email, summary | |
| L2 | Same run: email is for the lowest supplier (Cobalt Metals) | Email names Cobalt Metals, neutral tone, has Subject line | |
| L3 | Same run: figures quoted in notes match the scorecard | No invented numbers | |
| L4 | Remove `GROQ_API_KEY`, reload | Scorecard works, AI button disabled with warning | |
| L5 | Put a wrong key in `.env` | Clear "Groq rejected the API key" message | |
| L6 | Download all three files | CSV, Markdown, TXT open correctly | |

## C. Prompt change (ONE change) - fill in honestly

See `prompts/CHANGELOG.md`.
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
