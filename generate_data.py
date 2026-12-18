"""
Generate a realistic (fake) purchase-order dataset with deliberate data-quality problems.

Run:  python generate_data.py
Creates: data/purchase_orders.csv and data/approved_suppliers.csv
"""
import random
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

random.seed(42)
np.random.seed(42)

DATA_DIR = Path(__file__).parent / "data"
DATA_DIR.mkdir(exist_ok=True)

# Supplier -> messy spellings that appear in the raw data (a typical master-data problem)
SUPPLIERS = {
    "Bosch GmbH": ["Bosch GmbH", "BOSCH GMBH", "Bosch", " bosch gmbh"],
    "Würth AG": ["Würth AG", "Wuerth AG", "WÜRTH", "Würth"],
    "Siemens AG": ["Siemens AG", "SIEMENS", "Siemens AG "],
    "Hoffmann Group": ["Hoffmann Group", "Hoffmann", "HOFFMANN GROUP"],
    "Conrad Electronic": ["Conrad Electronic", "Conrad", "conrad electronic"],
    "Staples Deutschland": ["Staples Deutschland", "Staples"],
    "Local Hardware Weiden": ["Local Hardware Weiden"],   # not approved -> maverick buying
    "QuickParts Online": ["QuickParts Online", "Quickparts"],  # not approved
}
APPROVED = ["Bosch GmbH", "Würth AG", "Siemens AG", "Hoffmann Group",
            "Conrad Electronic", "Staples Deutschland"]

# Material -> (category, typical unit price in EUR, suppliers that sell it)
MATERIALS = {
    "M-1001 Hydraulic pump":  ("Production", 850.0, ["Bosch GmbH", "Siemens AG"]),
    "M-1002 Electric motor":  ("Production", 1200.0, ["Siemens AG", "Bosch GmbH"]),
    "M-2001 Screws M8 (100)": ("MRO", 12.5, ["Würth AG", "Hoffmann Group", "Local Hardware Weiden"]),
    "M-2002 Safety gloves":   ("MRO", 4.2, ["Würth AG", "Hoffmann Group", "QuickParts Online"]),
    "M-2003 Drill bit set":   ("MRO", 65.0, ["Hoffmann Group", "Würth AG", "Local Hardware Weiden"]),
    "M-3001 Sensor module":   ("Electronics", 140.0, ["Conrad Electronic", "Siemens AG", "QuickParts Online"]),
    "M-3002 Cable 50m":       ("Electronics", 38.0, ["Conrad Electronic", "Würth AG"]),
    "M-4001 Printer paper":   ("Office", 22.0, ["Staples Deutschland"]),
    "M-4002 Toner cartridge": ("Office", 89.0, ["Staples Deutschland", "QuickParts Online"]),
}
COST_CENTERS = ["CC-100 Production", "CC-200 Maintenance", "CC-300 IT", "CC-400 Admin"]

rows = []
start = date(2026, 1, 1)
for i in range(1, 1201):
    material, (category, base_price, sellers) = random.choice(list(MATERIALS.items()))
    supplier = random.choice(sellers)
    # Prices vary +-15 %, and a few orders are clearly overpriced
    price = base_price * np.random.uniform(0.85, 1.15)
    if random.random() < 0.04:
        price *= np.random.uniform(1.4, 1.9)
    qty = int(np.random.choice([1, 2, 5, 10, 20, 50, 100], p=[.2, .2, .2, .15, .12, .08, .05]))
    if category == "Production":
        qty = max(1, qty // 10)
    rows.append({
        "po_number": f"PO-{4500000 + i}",
        "order_date": (start + timedelta(days=random.randint(0, 340))).isoformat(),
        "supplier": random.choice(SUPPLIERS[supplier]),
        "material": material,
        "category": category,
        "quantity": qty,
        "unit_price_eur": round(price, 2),
        "cost_center": random.choice(COST_CENTERS),
    })

df = pd.DataFrame(rows)

# Inject data-quality problems: duplicates, missing values, German decimal commas
df = pd.concat([df, df.sample(25, random_state=1)], ignore_index=True)        # duplicate POs
df.loc[df.sample(15, random_state=2).index, "cost_center"] = None             # missing cost center
df.loc[df.sample(8, random_state=3).index, "unit_price_eur"] = None           # missing price
df["unit_price_eur"] = df["unit_price_eur"].astype(object)
comma_idx = df.sample(40, random_state=4).index
df.loc[comma_idx, "unit_price_eur"] = df.loc[comma_idx, "unit_price_eur"].map(
    lambda x: str(x).replace(".", ",") if pd.notna(x) else x)

df = df.sample(frac=1, random_state=5).reset_index(drop=True)
df.to_csv(DATA_DIR / "purchase_orders.csv", index=False)
pd.DataFrame({"supplier": APPROVED}).to_csv(DATA_DIR / "approved_suppliers.csv", index=False)

print(f"Wrote {len(df)} rows to data/purchase_orders.csv")
print(f"Wrote {len(APPROVED)} approved suppliers to data/approved_suppliers.csv")
