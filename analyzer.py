"""
Core analysis logic: cleaning, ABC analysis, price variance, maverick buying.

Run on its own:  python analyzer.py
"""
from pathlib import Path

import pandas as pd

DATA_DIR = Path(__file__).parent / "data"

# Map messy supplier spellings to one clean master name.
# In a real company this would come from the supplier master data (e.g. SAP).
SUPPLIER_ALIASES = {
    "bosch gmbh": "Bosch GmbH", "bosch": "Bosch GmbH",
    "würth ag": "Würth AG", "wuerth ag": "Würth AG", "würth": "Würth AG",
    "siemens ag": "Siemens AG", "siemens": "Siemens AG",
    "hoffmann group": "Hoffmann Group", "hoffmann": "Hoffmann Group",
    "conrad electronic": "Conrad Electronic", "conrad": "Conrad Electronic",
    "staples deutschland": "Staples Deutschland", "staples": "Staples Deutschland",
    "local hardware weiden": "Local Hardware Weiden",
    "quickparts online": "QuickParts Online", "quickparts": "QuickParts Online",
}


# ---------------------------------------------------------------- 1. Cleaning
def clean_data(raw: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Clean raw PO data and return (clean_df, report of what was fixed)."""
    df = raw.copy()
    report = {"rows_in": len(df)}

    # Duplicates
    before = len(df)
    df = df.drop_duplicates()
    report["duplicates_removed"] = before - len(df)

    # Supplier names: trim, lower-case, map to master name
    key = df["supplier"].astype(str).str.strip().str.lower()
    report["supplier_spellings_before"] = df["supplier"].nunique()
    df["supplier"] = key.map(SUPPLIER_ALIASES).fillna(df["supplier"].str.strip())
    report["supplier_spellings_after"] = df["supplier"].nunique()

    # Prices: German decimal comma -> dot, then numeric
    df["unit_price_eur"] = pd.to_numeric(
        df["unit_price_eur"].astype(str).str.replace(",", ".", regex=False),
        errors="coerce")
    report["missing_prices_dropped"] = int(df["unit_price_eur"].isna().sum())
    df = df.dropna(subset=["unit_price_eur"])

    # Missing cost center -> flag instead of dropping (spend is still real)
    report["missing_cost_center"] = int(df["cost_center"].isna().sum())
    df["cost_center"] = df["cost_center"].fillna("UNASSIGNED")

    df["order_date"] = pd.to_datetime(df["order_date"])
    df["total_eur"] = df["quantity"] * df["unit_price_eur"]
    report["rows_out"] = len(df)
    return df.reset_index(drop=True), report


# ------------------------------------------------------------ 2. ABC analysis
def abc_analysis(df: pd.DataFrame, by: str = "supplier",
                 a_limit: float = 0.80, b_limit: float = 0.95) -> pd.DataFrame:
    """A = top ~80 % of spend, B = next ~15 %, C = the rest."""
    spend = (df.groupby(by)["total_eur"].sum()
               .sort_values(ascending=False).to_frame("spend_eur"))
    spend["share"] = spend["spend_eur"] / spend["spend_eur"].sum()
    spend["cum_share"] = spend["share"].cumsum()
    # Class by where each item *starts* in the cumulative curve,
    # so the item that crosses 80 % is still counted as A.
    start = spend["cum_share"] - spend["share"]
    spend["abc_class"] = pd.cut(start, [-0.001, a_limit, b_limit, 1.0],
                                labels=["A", "B", "C"], right=False)
    return spend.reset_index()


# ---------------------------------------------------------- 3. Price variance
def price_variance(df: pd.DataFrame, threshold: float = 0.25) -> pd.DataFrame:
    """Flag orders whose unit price is > threshold above the material's median price."""
    out = df.copy()
    out["median_price"] = out.groupby("material")["unit_price_eur"].transform("median")
    out["deviation"] = out["unit_price_eur"] / out["median_price"] - 1
    out["overpaid_eur"] = (out["unit_price_eur"] - out["median_price"]) * out["quantity"]
    flagged = out[out["deviation"] > threshold]
    return flagged.sort_values("overpaid_eur", ascending=False)[
        ["po_number", "order_date", "supplier", "material", "quantity",
         "unit_price_eur", "median_price", "deviation", "overpaid_eur"]]


# ------------------------------------------------------- 4. Maverick buying
def maverick_buying(df: pd.DataFrame, approved: list[str]) -> pd.DataFrame:
    """Orders placed with suppliers that are not on the approved list."""
    return df[~df["supplier"].isin(approved)].sort_values("total_eur", ascending=False)


#-------------------------------------------------------------------5.Concentration risk
def concentration_risk (df, limit=0.30 ):
    """ Flag suppliers that receive more than 'limit' of total spend"""
    spend = df.groupby("supplier")["total_eur"].sum()
    share = spend / spend.sum()
    result = share.sort_values(ascending=False).to_frame("share").reset_index()
    result["risk"] = result["share"] > limit
    return result

# ------------------------------------------------------------------- Summary
def summary(df: pd.DataFrame, approved: list[str]) -> dict:
    mav = maverick_buying(df, approved)
    pv = price_variance(df)
    return {
        "total_spend_eur": df["total_eur"].sum(),
        "orders": len(df),
        "suppliers": df["supplier"].nunique(),
        "maverick_spend_eur": mav["total_eur"].sum(),
        "maverick_share": mav["total_eur"].sum() / df["total_eur"].sum(),
        "overpaid_eur": pv["overpaid_eur"].sum(),
    }


if __name__ == "__main__":
    raw = pd.read_csv(DATA_DIR / "purchase_orders.csv")
    approved = pd.read_csv(DATA_DIR / "approved_suppliers.csv")["supplier"].tolist()

    df, report = clean_data(raw)
    print("Cleaning report:", report, "\n")

    s = summary(df, approved)
    print(f"Total spend:      {s['total_spend_eur']:>12,.2f} EUR")
    print(f"Maverick spend:   {s['maverick_spend_eur']:>12,.2f} EUR ({s['maverick_share']:.1%})")
    print(f"Overpaid (>25 %): {s['overpaid_eur']:>12,.2f} EUR\n")

    print("ABC analysis by supplier:")
    print(abc_analysis(df).to_string(index=False, float_format="{:,.2f}".format))
