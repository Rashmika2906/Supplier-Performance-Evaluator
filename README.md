# Supplier Performance Evaluator

Streamlit app that scores suppliers on **delivery, quality and cost** from purchase-order history, ranks them with a coded formula, and uses the **Groq API** to write review notes, an improvement email and a one-paragraph summary.

**Live app:** `https://supplier-performance-evaluatorgit.streamlit.app/`

## 1. Problem and dataset
Procurement teams need a fair, explainable ranking of suppliers. Upload purchase-order history and get a ranked scorecard plus quarterly review notes.

Dataset: `data/purchase_orders.csv`, **synthetic** (181 rows, 8 fictional suppliers) made by `scripts/generate_sample_data.py` with a fixed seed. It deliberately includes 14 not-yet-received orders and one supplier with a single order. No real or confidential data.

Columns: `po_id, supplier, order_date, expected_date, received_date, units_ordered, units_rejected, unit_price`.

## 2. Scoring formula (shown in the app sidebar)
```
Score (0-100) = 100 x ( 0.40 x On-time rate + 0.35 x (1 - Rejection rate) + 0.25 x Cost score )
On-time rate   = received orders with received_date <= expected_date / all received orders
Rejection rate = sum(units_rejected) / sum(units_ordered), received orders only
Cost score     = cheapest supplier's avg unit price / this supplier's avg unit price
```
Orders without a `received_date` are "pending" and left out of on-time and rejection rates. A supplier with no received orders is not scored. Suppliers with fewer than 3 received orders are flagged "low confidence" (e.g. the one-order supplier ranks high on one perfect order; the app warns about it).

**The ranking comes only from this formula (`scoring.py`, pandas). The AI never ranks and never calculates.**

## 3. AI workflow and prompts
1. Upload CSV -> `scoring.validate_and_clean` (columns, types, bad rows) -> `scoring.compute_scorecard` (pandas).
2. Click **Generate**. For each supplier, `llm.py` sends only that supplier's computed metrics (never raw rows or the CSV) to Groq.
3. Three prompts in `prompts/`:
   - `review_note.txt`: JSON with strengths, issues, recommendation (validated; retried once if invalid)
   - `improvement_email.txt`: neutral email for the lowest-scoring supplier (must start with `Subject:`, banned-word check)
   - `base_summary.txt`: one-paragraph summary of the supplier base
4. Errors (missing/bad key, rate limit, no network, empty or invalid AI output) become clear messages in the UI; the scorecard keeps working.

**Model:** `llama-3.3-70b-versatile` (override with `GROQ_MODEL`).

## 4. Test results
See [`test-log.md`](test-log.md). Automated: 28 passed. Live Groq results: fill in after you run them.

## 5. Improvement and re-test
See `prompts/CHANGELOG.md` and section C of `test-log.md`. (Fill in your honest result.)

## 6. Responsible AI checks
- Ranking is code-only; AI text is labelled as a draft.
- Neutral-tone rules in the email prompt plus an automatic banned-word check.
- Prompts get only computed figures, never the whole CSV.
- Scores for 2 suppliers verified by hand (see `test-log.md`).
- Synthetic data only; API key only in `.env` / Secrets (git-ignored).

## 7. Setup
```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env             # Windows: copy .env.example .env  -> then put your key in .env
streamlit run app.py
```
Get a free key at https://console.groq.com/keys. Run tests with `python -m pytest -v`. Regenerate the sample with `python scripts/generate_sample_data.py`.

## 8. Deploy (Streamlit Community Cloud)
1. Push to GitHub (`.env` is git-ignored).
2. share.streamlit.io -> New app -> pick the repo, main file `app.py`.
3. Advanced settings -> Secrets: `GROQ_API_KEY = "your_key"`.
4. Deploy, open the sample-CSV checkbox, and confirm it runs end to end.

## 9. File structure
```
supplier-performance-evaluator/
├── app.py                  Streamlit UI
├── scoring.py              validation, metrics, weighted score (pandas)
├── llm.py                  all Groq calls and AI-output validation
├── requirements.txt
├── .env.example            template, no secrets
├── .gitignore
├── README.md
├── test-log.md
├── conftest.py
├── .streamlit/secrets.toml.example
├── data/purchase_orders.csv
├── prompts/{review_note,improvement_email,base_summary}.txt, CHANGELOG.md
├── scripts/generate_sample_data.py
└── tests/{test_scoring,test_llm_validation}.py
```
