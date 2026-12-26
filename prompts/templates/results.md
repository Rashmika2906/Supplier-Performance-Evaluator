# Prompt before/after results

- Generated: 2026-12-26 13:51 (by `scripts/run_prompt_ab.py`, not written by hand)
- Model: `openai/gpt-oss-120b`; each version run 3 time(s) per template on the same fixed input
- Score = % of rule-based checks passed (average over the runs). The checks are in `prompt_lab.py`; no AI judges the output.
- Verdict rule: a change of 5 points or more counts as better or worse; anything smaller is 'no clear change'.

| # | Prompt | v1 (before) | v2 (after) | Change | Verdict |
|---|--------|------------:|-----------:|-------:|---------|
| 01 | Supplier review note (JSON) | 94% | 89% | -6 | v2 WORSE |
| 02 | Improvement email | 63% | 89% | +26 | v2 better |
| 03 | Supplier-base summary | 33% | 100% | +67 | v2 better |
| 04 | Data-quality explainer | 21% | 93% | +71 | v2 better |
| 05 | Management slide outline | 17% | 100% | +83 | v2 better |

## Which checks failed

### 01 Supplier review note (JSON)
- **v1**: no invented numbers (1/3 runs)
- **v2**: no invented numbers (2/3 runs)

### 02 Improvement email
- **v1**: body is 120-200 words (3/3 runs); no invented numbers (3/3 runs); does not mention rank or score (3/3 runs); invites a call (1/3 runs)
- **v2**: no invented numbers (3/3 runs)

### 03 Supplier-base summary
- **v1**: one paragraph (no line breaks) (3/3 runs); 80-120 words (3/3 runs); no bullet points (3/3 runs); no invented numbers (2/3 runs); names the top and the lowest supplier (1/3 runs)
- **v2**: none (errors: 1)

### 04 Data-quality explainer
- **v1**: one bullet per warning (2/2 runs); plain English (no jargon) (2/2 runs); each bullet says how to fix it (2/2 runs); 150 words or fewer in total (2/2 runs); no invented numbers (2/2 runs); each bullet is 25 words or fewer (1/2 runs) (errors: 1)
- **v2**: each bullet says how to fix it (1/2 runs) (errors: 1)

### 05 Management slide outline
- **v1**: exactly 5 numbered slides with titles (1/1 runs); 2-3 bullets on every slide (1/1 runs); each bullet is 15 words or fewer (1/1 runs); no invented numbers (1/1 runs); 220 words or fewer in total (1/1 runs) (errors: 2)
- **v2**: none (errors: 1)

## One sample output per version

### 01 Supplier review note (JSON) - v1

```text
{"strengths":["Score of 78.1 indicates solid overall performance","All 30 orders have been received with no pending items"],"issues":["On‑time delivery at 60.0% is well below the portfolio average of 81.4%","Rejection rate of 3.7% exceeds the portfolio average of 2.9%","Price premium of 22.4% over the cheapest supplier suggests higher cost"],"recommendation":"Focus on improving delivery reliability and cost competitiveness while maintaining quality."}
```

### 01 Supplier review note (JSON) - v2

```text
{"strengths":["Average days late when late or on‑time is modest at 2.2 days","Received 30 orders indicating a solid order volume"],"issues":["On‑time delivery is low at 60.0% (portfolio average 81.4%)","Rejection rate is above portfolio average at 3.7% vs 2.9%","Price premium over cheapest supplier is high at 22.4%"],"recommendation":"Monitor delivery performance and pricing while maintaining the current order volume."}
```

### 02 Improvement email - v1

```text
Subject: Review of Recent Performance – Cobalt Metals (Supplier Rank 8)

Dear [Supplier Contact Name],

I hope you are well. As part of our regular supplier performance review, I wanted to share the latest results for Cobalt Metals and discuss a few areas where we can work together to improve our partnership.

**Performance Summary (Q3 2024)**  

| Metric | Current Value | Comment |
|--------|---------------|---------|
| **Overall Score** | **78.1 / 100** | Solid, but there is room for growth toward the 85‑90 range we target for core suppliers. |
| **On‑time Delivery** | **60 %** | Below our internal benchmark of 85 %. |
| **Average Days Late (when late)** | **2.2 days** | Consistently late deliveries are modestly delayed, but the frequency is a concern. |
| **Rejection Rate** | **3.7 %** | Slightly above our acceptable threshold of 3 %. |
| **Average Unit Price** | **$13.39** | This is 22.4 % higher than the cheapest qualified supplier. |
| **Orders Received** | **30** | All orders have been closed; no pending items. |
| **Low‑Sample Warning** | **No** | No quality‑sample alerts at this time. |

**Key Observations**

1. **On‑time Delivery (60 %)** – Timely delivery is critical for our production schedule. The current rate is impacting downstream planning and inventory levels.  
2. **Rejection Rate (3.7 %)** – While not dramatically high, each rejection incurs additional inspection and re‑work costs.  
3. **Price Premium (22.4 %)** – Your unit price is notably higher than the lowest‑cost alternative. We understand that product quality and reliability can justify a premium, but the current delivery and quality metrics make it harder to justify the extra cost.

**Proposed Action Items**

| Action | Owner | Target Completion |
|--------|-------|--------------------|
| **Root‑cause analysis of late deliveries** – Identify bottlenecks (e.g., production scheduling, logistics, customs). | Cobalt Metals – Logistics/Operations Team | 2 weeks (by 15 Jan 2025) |
| **Implement a corrective plan** – Adjust production lead times or add buffer capacity to raise on‑time delivery to ≥ 80 %. | Cobalt Metals – Production Manager | 6 weeks (by 31 Jan 2025) |
| **Quality improvement** – Review the 3.7 % rejection incidents, share defect logs, and agree on preventive actions. | Joint QA Review (your team & ours) | 4 weeks (by 22 Jan 2025) |
| **Pricing review** – Provide a cost breakdown and explore options for volume discounts or alternative material grades that could reduce the premium. | Cobalt Metals – Sales/Finance | 8 weeks (by 7 Feb 2025) |
| **Monthly performance checkpoint** – Short‑status call to track progress on the above items. | Both parties | Starting mid‑January, 30 min each month |

**Next Steps**

I propose a brief conference call next week to discuss the findings and agree on the action plan. Please let me know your availability on **Tuesday (Jan 2) or Thursday (Jan 4) between 10:00 – 12:00 EST**, or suggest an alternative slot that works for you.

We value the long‑standing relationship with Cobalt Metals and are confident that, with focused improvements, we can raise your performance to a level that benefits both parties.

Thank you for your attention to these matters. I look forward to your response.

Best regards,

[Your Name]  
[Your Title]  
[Your Company]  
[Phone] | [Email]  

---  

*Please treat this email as a constructive performance review. Our goal is collaborative improvement, not punitive action.*
```

### 02 Improvement email - v2

```text
Subject: Partnership Review and Opportunities for Performance Enhancement  

Dear Cobalt Metals Team,

Thank you for your continued partnership with [Company Name]. We value the collaboration and the quality of metal products you provide. Our recent performance data shows an on‑time delivery rate of 60 % and a rejection rate of 3.7 % across the 30 orders received this quarter. While the average unit price of $13.39 is competitive, we see opportunities to improve delivery reliability and product acceptance.

To support mutual success, we suggest discussing the following targets for the next quarter:
1. Increase on‑time delivery to at least 75 % of total orders.  
2. Reduce the rejection percentage to 2.0 % or lower.  
3. Limit average lateness to 1.0 day when deliveries are late.

We would appreciate the chance to explore these suggestions together and identify any support you may need. Could we schedule a brief 30‑minute review call next week? Please let us know your availability.

Thank you again for your commitment. We look forward to strengthening our collaboration.

Best regards,  
[Your Name]  
[Your Title]  
[Company Name]
```

### 03 Supplier-base summary - v1

```text
**Overall picture**

- **181 orders** have been placed with **8 scored suppliers**.  
- **14 orders** are still pending.  
- **On‑time delivery** across the network is **81.4 %** (well above the 70 % industry baseline).  
- **Rejection rate** is low at **2.9 %**, indicating good quality control.  
- The **average supplier score** is **89.4**, showing a high‑performing base overall.  

**Top performer**

| Supplier | Score | On‑time % | Rejection % | Avg. unit price |
|----------|-------|-----------|-------------|-----------------|
| **Zenith Micro Parts** | **97.0** | **100 %** | **1.0 %** | $12.22 |

- Perfect on‑time record and the highest score.  
- Price is mid‑range compared with peers, offering strong value.

**Mid‑tier leaders**

| Rank | Supplier | Score | On‑time % | Rejection % | Avg. unit price |
|------|----------|-------|-----------|-------------|-----------------|
| 2 | Apex Components | 95.3 | 96.8 % | 0.9 % | $12.50 |
| 3 | Delta Packaging | 92.9 | 88.0 % | 6.5 % | $10.94 |
| 4 | Granite Tools | 90.8 | 94.1 % | 0.8 % | $14.83 |
| 5 | BlueRiver Plastics | 90.5 | 81.8 % | 2.2 % | $11.62 |

- All score above 90 and maintain on‑time rates ≥ 88 %.  
- Delta Packaging’s rejection rate (6.5 %) is the only outlier in this group; it may need a quality‑review focus.  
- Prices range from $10.94 (most economical) to $14.83 (premium).

**Lower‑tier suppliers**

| Rank | Supplier | Score | On‑time % | Rejection % | Avg. unit price |
|------|----------|-------|-----------|-------------|-----------------|
| 6 | EverGreen Textiles | 87.9 | 77.3 % | 1.6 % | $12.12 |
| 7 | Falcon Electronics | 82.3 | 73.7 % | 4.7 % | $14.03 |
| 8 | **Cobalt Metals** | **78.1** | **60.0 %** | **3.7 %** | $13.39 |

- Scores dip below 90 and on‑time performance falls under 80 %.  
- **Cobalt Metals** is the weakest link: the lowest score (78.1), only 60 % on‑time delivery, and a modest rejection rate.  
- Falcon Electronics also shows a higher rejection rate (4.7 %) and sub‑75 % on‑time delivery.

**Key take‑aways & actions**

1. **Maintain the strong relationship with Zenith Micro Parts** – they deliver flawlessly and score the highest. Consider expanding volume with them if capacity allows.  
2. **Watch Delta Packaging’s quality** – its rejection rate (6.5 %) is well above the network average. A root‑cause analysis or tighter incoming inspection may be warranted.  
3. **Improve the lower‑tier group**:  
   - Set a corrective‑action plan for **Cobalt Metals** to lift on‑time delivery above 70 % and raise the score.  
   - For **Falcon Electronics**, focus on reducing rejections (target < 2 %).  
   - Offer coaching or performance‑based incentives to **EverGreen Textiles** to bring on‑time delivery up to the 80 %+ range.  
4. **Pending orders (14)** represent ~7.7 % of total activity. Track them closely; any that belong to the lower‑tier suppliers should be prioritized for follow‑up.  
5. **Cost perspective**: The most cost‑effective supplier (Delta Packaging at $10.94/unit) also has the highest rejection rate, so balance price against quality risk. Granite Tools, while pricier ($14.83), delivers excellent quality and timeliness.

**Bottom line:** The supplier base is performing well overall, with a solid average score and on‑time rate. A few outliers—particularly Cobalt Metals and Delta Packaging—need targeted improvement to keep the network’s reliability and cost efficiency at peak levels.
```

### 03 Supplier-base summary - v2

```text
The procurement portfolio comprises eight scored suppliers handling 181 orders, with 14 orders still pending; overall on‑time delivery stands at 81.4 % while the rejection rate is 2.9 %. Zenith Micro Parts leads the base with a score of 97.0, perfect on‑time performance (100 %) and a low rejection rate of 1.0 %, whereas Cobalt Metals ranks lowest at a score of 78.1, delivering on time only 60 % of the time and showing a 3.7 % rejection rate. The average supplier score is 89.4, and the average unit price across the network ranges from $10.94 to $14.83.
```

### 04 Data-quality explainer - v1

```text
Below is a plain‑English walk‑through of what each of the warning messages means, why the data‑cleaning routine generated it, and what you (or the downstream process) should do about it.

| # | Warning text | What actually happened in the source file | Why the routine flagged it | What the warning tells you to do / what the data looks like after the warning |
|---|--------------|-------------------------------------------|----------------------------|--------------------------------------------------------------------------|
| 1 | **“2 duplicate po_id row(s) were removed.”** | Two rows in the file had the same **Purchase Order ID** (`po_id`). A purchase‑order identifier is supposed to be unique – it is the primary key that ties together the order header, line items, receipts, etc. | The loader detected that the same `po_id` appeared more than once. Keeping both would create ambiguity (which row is the “real” order?) and could cause downstream joins to multiply rows unintentionally. | The duplicate rows were **deleted** from the dataset, leaving only the first (or the last, depending on the implementation) occurrence of each `po_id`. If you need the missing information, you must locate the duplicate rows in the original file and decide which one is correct, or merge the information manually. |
| 2 | **“3 row(s) skipped: unreadable order_date or expected_date.”** | Three records contained dates that could not be parsed. Examples: `order_date = "2023/13/01"` (month 13), `expected_date = "??/02/2023"`, or the field was empty/contains non‑date text. | The date‑parsing routine threw an error because the string did not match any of the accepted date formats (e.g., `YYYY‑MM‑DD`, `MM/DD/YYYY`, ISO 8601). Since both `order_date` (when the order was placed) and `expected_date` (when delivery is expected) are required for scheduling and lead‑time calculations, the row cannot be safely used. | Those three rows are **excluded** from the cleaned dataset. If you need them, you must correct the date strings in the source file (e.g., fix typos, supply missing values, or convert to a standard format) and reload. |
| 3 | **“2 row(s) skipped: unit_price is not a positive number.”** | Two rows had a `unit_price` that was zero, negative, or non‑numeric (e.g., `-5.00`, `0`, or `"free"`). | A unit price represents how much each unit costs; a non‑positive value makes no business sense and would break cost calculations, profit margins, and downstream financial reports. | Those rows are **dropped**. To keep them you must supply a valid positive numeric price (e.g., `12.34`). If the price truly is zero (e.g., a promotional giveaway), you may need to add a separate flag column to indicate “price‑waived” instead of using the `unit_price` field. |
| 4 | **“4 row(s) skipped: received order with missing/negative units_rejected, or more rejected than ordered.”** | Four receipt records had problems with the `units_rejected` column: <ul><li>the field was blank or null,</li><li>the value was negative (e.g., `-3`), or</li><li>the number of rejected units exceeded the number of units originally ordered (e.g., ordered = 10, rejected = 12).</li></ul> | `units_rejected` must be a non‑negative integer **≤** `units_ordered`. A missing or negative value is meaningless, and rejecting more units than were ordered is logically impossible. Keeping such rows would corrupt inventory and quality‑control metrics. | Those rows are **removed**. To salvage them you need to: <ul><li>fill in the missing value (usually `0` if nothing was rejected),</li><li>correct any negative entry, and/or</li><li>verify the original order quantity and adjust either `units_ordered` or `units_rejected` so the inequality holds.</li></ul> |
| 5 | **“5 row(s) skipped: received_date is earlier than order_date.”** | Five receipt rows listed a `received_date` (the date the goods arrived) that predates the `order_date` (the date the purchase order was created). Example: `order_date = 2023‑04‑15`, `received_date = 2023‑04‑10`. | Chronologically this cannot happen—an order must be placed before it can be received. Such a mismatch indicates a data entry error, a wrong date format, or a copy‑paste mistake. | Those rows are **excluded**. To fix them you must locate the correct dates in the source system (ERP, WMS, etc.) and replace the erroneous values. If the dates are actually correct but the fields were swapped, you can swap them during cleaning. |

### General Take‑aways

1. **All warnings result in rows being *removed* from the final clean dataset.** The loader prefers to drop bad data rather than guess, which protects downstream analytics from silently propagating errors.
2. **The root cause is usually human data‑entry or integration‑format problems** (duplicate keys, malformed dates, missing numeric values, logical inconsistencies).  
   - Implement validation at the point of entry (e.g., UI constraints, database triggers) to catch these issues before they reach the import file.
3. **If you need the missing rows, you must go back to the source system** (order entry screen, supplier feed, CSV export) and correct the fields according to the explanations above, then re‑run the import.
4. **Document the corrections** (who changed what, when, and why) so you have an audit trail—especially for financial fields like `unit_price` and inventory fields like `units_rejected`.

### Quick “What‑to‑do” Checklist

| Issue | Fix in source | Re‑run import? |
|-------|---------------|----------------|
| Duplicate `po_id` | Keep only one row per PO, or merge complementary columns into a single row. | ✅ |
| Unreadable dates | Convert to a standard format (`YYYY‑MM‑DD`) and ensure all dates are present. | ✅ |
| Non‑positive `unit_price` | Enter a positive numeric price; if the item is free, decide on a convention (e.g., price = 0 with a separate “promo” flag). | ✅ |
| Bad `units_rejected` | Set missing values to 0, correct negatives, ensure `units_rejected ≤ units_ordered`. | ✅ |
| `received_date` < `order_date` | Verify which date is wrong and correct it; possibly swap if they were entered in the wrong column. | ✅ |

Once the source file is cleaned according to the above, the import should complete without those warnings, and you’ll have a reliable dataset for reporting, forecasting, and inventory management.
```

### 04 Data-quality explainer - v2

```text
- 2 duplicate po_id rows were removed; delete or correct the repeated po_id values in the CSV.  
- 3 rows skipped due to unreadable order_date or expected_date; fix the date format so both columns contain valid dates.  
- 2 rows skipped because unit_price is not a positive number; replace the non‑positive values with a valid positive price.  
- 4 rows skipped for missing, negative, or excessive units_rejected; ensure units_rejected is present, non‑negative, and not greater than units ordered.  
- 5 rows skipped because received_date is earlier than order_date; correct the received_date so it occurs on or after the order_date.
```

### 05 Management slide outline - v1

```text
**Slide Deck Outline – Supplier Performance Overview**

---

### 1. Title Slide  
- **Title:** Supplier Performance Dashboard – FY 2024 Q4  
- **Subtitle:** Key Metrics, Rankings & Action Items  
- **Prepared by:** [Your Name / Team]  
- **Date:** 26 Dec 2026  

---

### 2. Executive Summary  
- **Total orders evaluated:** 181  
- **Suppliers scored:** 8 (100 % coverage)  
- **Pending orders:** 14 (7.7 % of total)  
- **Overall on‑time delivery:** **81.4 %**  
- **Overall rejection rate:** **2.9 %**  
- **Average supplier score:** **89.4 / 100**  
- **Top performer:** **Zenith Micro Parts** (Score 97, 100 % OT)  
- **Lowest performer:** **Cobalt Metals** (Score 78.1, 60 % OT)  

---

### 3. Performance Snapshot – High‑Level KPIs  
| KPI | Value | Trend vs. Prior Period* |
|-----|-------|--------------------------|
| On‑time Delivery % | **81.4 %** | ▲ / ▼ (insert) |
| Rejection % | **2.9 %** | ▲ / ▼ (insert) |
| Average Supplier Score | **89.4** | ▲ / ▼ (insert) |
| Pending Orders | **14** | ▲ / ▼ (insert) |

*Add a simple arrow or color‑code to show improvement or decline.

---

### 4. Supplier Ranking Overview  
- Bar chart / column chart showing **Score** (Y‑axis) for all 8 suppliers, ordered by rank.  
- Highlight **Zenith Micro Parts** (gold) and **Cobalt Metals** (red).  

---

### 5. Deep‑Dive – Top 3 Suppliers  
| Supplier | Score | On‑time % | Rejection % | Avg. Unit Price |
|----------|-------|----------|-------------|-----------------|
| **Zenith Micro Parts** | **97.0** | **100 %** | 1.0 % | $12.22 |
| Apex Components | 95.3 | 96.8 % | 0.9 % | $12.50 |
| Delta Packaging | 92.9 | 88.0 % | 6.5 % | $10.94 |

- **Key take‑aways:**  
  - Zenith delivers perfect timeliness with low rejections – a benchmark for the network.  
  - Apex shows strong price‑performance balance.  
  - Delta’s rejection rate is higher than the average; opportunity to tighten quality checks.

---

### 6. Deep‑Dive – Bottom 2 Suppliers  
| Supplier | Score | On‑time % | Rejection % | Avg. Unit Price |
|----------|-------|----------|-------------|-----------------|
| **Cobalt Metals** (Rank 8) | **78.1** | **60 %** | 3.7 % | $13.39 |
| Falcon Electronics (Rank 7) | 82.3 | 73.7 % | 4.7 % | $14.03 |

- **Issues to address:**  
  - Cobalt’s on‑time delivery is 21 pts below the overall average.  
  - Falcon’s rejection rate is the highest among the group.  
- **Potential actions:**  
  - Conduct root‑cause analysis (logistics, capacity, quality).  
  - Set corrective‑action deadlines and monitor weekly.

---

### 7. Cost Perspective – Avg. Unit Price Comparison  
- Scatter plot: **Score** (X‑axis) vs. **Avg. Unit Price** (Y‑axis).  
- Insight: Most high‑scoring suppliers sit near the mid‑price band, indicating good value‑for‑money.  
- Highlight outliers (Granite Tools & Falcon Electronics) with higher prices.

---

### 8. Pending Orders & Risk Exposure  
- Pie chart: **Completed vs. Pending** (81 % completed, 19 % pending).  
- List of pending orders by supplier (if available) – focus on those tied to low‑performing suppliers.  
- Recommendation: Prioritize pending orders with **Cobalt Metals** and **Falcon Electronics** to avoid further delays.

---

### 9. Action Plan & Recommendations  

| Area | Recommendation | Owner | Timeline |
|------|----------------|-------|----------|
| **On‑time Delivery** | Set minimum OT threshold ≥ 90 % for all contracts. | Procurement Lead | Q1 2027 |
| **Rejection Rate** | Implement quarterly quality audits for suppliers > 2 % rejection. | Quality Manager | Start Feb 2027 |
| **Supplier Development** | Co‑create improvement plan with Cobalt Metals (logistics, forecasting). | Supplier‑Dev Team | 30 days |
| **Cost Optimization** | Negotiate price adjustments with high‑price, high‑score suppliers (Granite, Falcon). | Category Manager | Q2 2027 |
| **Data Visibility** | Deploy real‑time dashboard (Power BI) for OT & rejection metrics. | IT / Analytics | 60 days |

---

### 10. Closing & Q&A  
- Recap of key insights: strong overall score, but on‑time delivery still below target; focus needed on bottom performers.  
- Open floor for questions, feedback, and next‑step alignment.  

---

**Appendix (optional slides)**  
- Full supplier data table.  
- Historical trend graphs (last 4 quarters).  
- Methodology for scoring & KPI calculations.
```

### 05 Management slide outline - v2

```text
Slide 1: Overview  
- 181 total orders across 8 suppliers, 14 orders pending.  
- Overall on‑time delivery 81.4%, rejection rate 2.9%.  

Slide 2: Top Performers  
- Zenith Micro Parts leads with 97.0 score, 100% on‑time, 1% rejection.  
- Apex Components scores 95.3, on‑time 96.8%, rejection 0.9%.  

Slide 3: Concerns – Lowest Scoring Supplier  
- Cobalt Metals ranks 8 with 78.1 score, 60% on‑time.  
- Rejection rate 3.7% and avg unit price $13.39.  

Slide 4: Data Caveats  
- Pending orders (14) may affect upcoming performance metrics.  
- Suppliers with few orders could skew on‑time and rejection percentages.  

Slide 5: Recommended Next Steps  
- Review contracts with Cobalt Metals to improve delivery reliability.  
- Monitor pending orders and update metrics after fulfillment.
```
