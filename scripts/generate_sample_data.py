"""Creates data/purchase_orders.csv (synthetic, 180+ rows, fictional suppliers).

Run from the project root:  python scripts/generate_sample_data.py
"""
from pathlib import Path

import numpy as np
import pandas as pd

rng = np.random.default_rng(42)  # fixed seed -> same file every time
AS_OF = pd.Timestamp("2026-12-16")  # orders due after this date are "not yet received"
START = pd.Timestamp("2026-10-01")

# name, orders, P(on time), rejection probability per unit, base unit price
PROFILES = [
    ("Apex Components", 32, 0.92, 0.010, 12.50),
    ("BlueRiver Plastics", 28, 0.85, 0.020, 11.80),
    ("Cobalt Metals", 30, 0.78, 0.035, 13.40),
    ("Delta Packaging", 26, 0.70, 0.060, 10.90),
    ("EverGreen Textiles", 24, 0.88, 0.015, 12.10),
    ("Falcon Electronics", 22, 0.60, 0.045, 14.20),
    ("Granite Tools", 18, 0.95, 0.008, 15.00),
    ("Zenith Micro Parts", 1, 0.90, 0.020, 12.00),  # edge case: only ONE order
]

rows = []
for name, n_orders, p_on_time, p_reject, base_price in PROFILES:
    for _ in range(n_orders):
        order = START + pd.Timedelta(days=int(rng.integers(0, 66)))
        expected = order + pd.Timedelta(days=int(rng.integers(7, 22)))
        if rng.random() < p_on_time:
            delay = -int(rng.integers(0, 3))  # on time or up to 2 days early
        else:
            delay = int(rng.integers(1, 9))  # 1-8 days late
        received = expected + pd.Timedelta(days=delay)
        units = int(rng.choice([50, 100, 150, 200, 250, 300, 500]))
        price = round(float(base_price * rng.uniform(0.95, 1.05)), 2)
        if received > AS_OF:  # edge case: not received yet
            received_str, rejected = "", ""
        else:
            received_str = received.strftime("%Y-%m-%d")
            rejected = int(rng.binomial(units, p_reject))
        rows.append(
            {
                "po_id": "",
                "supplier": name,
                "order_date": order.strftime("%Y-%m-%d"),
                "expected_date": expected.strftime("%Y-%m-%d"),
                "received_date": received_str,
                "units_ordered": units,
                "units_rejected": rejected,
                "unit_price": price,
            }
        )

df = pd.DataFrame(rows).sample(frac=1, random_state=42).reset_index(drop=True)
df["po_id"] = [f"PO-{i:04d}" for i in range(1, len(df) + 1)]
df = df.sort_values("order_date").reset_index(drop=True)
df["po_id"] = [f"PO-{i:04d}" for i in range(1, len(df) + 1)]

assert len(df) >= 150, "need at least 150 rows"
assert (df["received_date"] == "").sum() >= 1, "need at least one pending order"

out = Path(__file__).resolve().parent.parent / "data" / "purchase_orders.csv"
out.parent.mkdir(exist_ok=True)
df.to_csv(out, index=False)
print(f"Wrote {len(df)} rows to {out}; pending orders: {(df['received_date'] == '').sum()}")
