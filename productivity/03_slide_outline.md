# Slide outline: presenting the Supplier Performance Evaluator (5 slides)

Figures are from the bundled sample data (`data/purchase_orders.csv`).

**Slide 1: The problem**
- Procurement teams judge suppliers by feel, not by one fair score
- Goal: a ranked scorecard from purchase-order history, plus review notes

**Slide 2: How it works**
- Upload CSV, validate it, pandas computes on-time rate, rejection rate and price
- A weighted score ranks suppliers: 40% delivery, 35% quality, 25% cost
- Groq AI only writes text: review notes, an email, a summary
- Critical rule: the AI never ranks and never calculates

**Slide 3: Results on the sample data**
- 181 orders, 8 suppliers, 14 orders still pending
- 81.4% delivered on time, 2.9% of units rejected, average score 89.4
- Apex Components leads the suppliers with 3 or more orders (95.3)
- Cobalt Metals scores lowest (78.1; 60.0% on time), so it gets the improvement email

**Slide 4: Testing and responsible AI**
- 66 automated tests, 10+ logged inputs, two scores verified by hand
- Edge cases: one-order supplier, order not yet received
- Neutral email wording checked automatically; no confidential data used
- Key kept in Secrets, never in code

**Slide 5: Lessons and next steps**
- Bugs found: retired model (404), empty answers from a reasoning model, key mix-up
- A prompt change was measured with rule-based checks, not opinion
- Next: connect real ERP data and track suppliers quarter by quarter
