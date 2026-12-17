"""Creates extra CSVs: a second sample dataset and small edge-case test files.

Run from the project root:  python scripts/generate_extra_data.py
All data is synthetic (fictional suppliers).
"""
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
TESTS = DATA / "test_inputs"
TESTS.mkdir(parents=True, exist_ok=True)
COLS = ["po_id", "supplier", "order_date", "expected_date", "received_date",
        "units_ordered", "units_rejected", "unit_price"]

# ---------------------------------------------------------------- Q2 dataset
rng = np.random.default_rng(7)
AS_OF = pd.Timestamp("2026-07-10")
START = pd.Timestamp("2026-04-01")
PROFILES = [  # name, orders, P(on time), reject prob, base price
    ("Harbor Steel Works", 34, 0.90, 0.012, 21.0),
    ("Lotus Chemicals", 30, 0.72, 0.040, 18.5),
    ("Meridian Fasteners", 36, 0.83, 0.020, 4.2),
    ("Northwind Logistics Parts", 28, 0.64, 0.055, 9.8),
    ("Orchid Wiring Co", 26, 0.94, 0.010, 7.5),
    ("Pinnacle Rubber", 20, 0.78, 0.030, 6.1),
]
rows = []
for name, n, p_on, p_rej, base in PROFILES:
    for _ in range(n):
        order = START + pd.Timedelta(days=int(rng.integers(0, 85)))
        expected = order + pd.Timedelta(days=int(rng.integers(5, 25)))
        delay = -int(rng.integers(0, 3)) if rng.random() < p_on else int(rng.integers(1, 12))
        received = expected + pd.Timedelta(days=delay)
        units = int(rng.choice([100, 200, 300, 400, 600, 1000]))
        price = round(float(base * rng.uniform(0.94, 1.06)), 2)
        if received > AS_OF:
            rec, rej = "", ""
        else:
            rec, rej = received.strftime("%Y-%m-%d"), int(rng.binomial(units, p_rej))
        rows.append(dict(po_id="", supplier=name, order_date=order.strftime("%Y-%m-%d"),
                         expected_date=expected.strftime("%Y-%m-%d"), received_date=rec,
                         units_ordered=units, units_rejected=rej, unit_price=price))
q2 = pd.DataFrame(rows).sort_values("order_date").reset_index(drop=True)
q2["po_id"] = [f"Q2-{i:04d}" for i in range(1, len(q2) + 1)]
q2 = q2[COLS]
q2.to_csv(DATA / "purchase_orders_q2.csv", index=False)

# ------------------------------------------------------ small edge-case files
good = pd.read_csv(DATA / "purchase_orders.csv").head(40)

good.drop(columns=["unit_price"]).to_csv(TESTS / "01_missing_column.csv", index=False)
(TESTS / "02_empty.csv").write_text("")  # 0 bytes
pd.DataFrame({"name": ["Asha", "Ravi"], "age": [20, 21], "city": ["Chennai", "Pune"]}).to_csv(
    TESTS / "03_wrong_file.csv", index=False)

bad = good.head(15).copy()
bad.loc[0, "units_rejected"] = 9999            # more rejected than ordered
bad.loc[1, "order_date"] = "not-a-date"        # unreadable date
bad.loc[2, "received_date"] = "2020-01-01"     # received before ordered
bad.loc[3, "unit_price"] = -5                  # negative price
bad.to_csv(TESTS / "04_bad_rows.csv", index=False)

dup = pd.concat([good.head(12), good.head(3)])  # 3 duplicated po_ids
dup.to_csv(TESTS / "05_duplicates.csv", index=False)

one = good[good["supplier"] == good["supplier"].iloc[0]].head(1)
one.to_csv(TESTS / "06_one_order_only.csv", index=False)

pend = good.head(10).copy()
pend["received_date"] = ""
pend["units_rejected"] = ""
pend.to_csv(TESTS / "07_all_pending.csv", index=False)

sup = good[good["supplier"] == good["supplier"].iloc[0]].head(8)
sup.to_csv(TESTS / "08_single_supplier.csv", index=False)

print("Wrote", len(q2), "rows to", DATA / "purchase_orders_q2.csv", "and 8 files in", TESTS)
