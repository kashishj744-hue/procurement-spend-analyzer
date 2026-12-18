"""
Streamlit dashboard.

Run:  streamlit run app.py
"""
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

from analyzer import abc_analysis, clean_data,concentration_risk, maverick_buying, price_variance, summary

DATA_DIR = Path(__file__).parent / "data"

st.set_page_config(page_title="Procurement Spend Analyzer", layout="wide")
st.title("Procurement Spend Analyzer")
st.caption("Upload purchase-order data to see where the money goes, "
           "which suppliers matter most, and where you may be overpaying.")

# ---------------------------------------------------------------- Data input
uploaded = st.sidebar.file_uploader("Purchase orders (CSV)", type="csv")
raw = pd.read_csv(uploaded) if uploaded else pd.read_csv(DATA_DIR / "purchase_orders.csv")
if not uploaded:
    st.sidebar.info("Using the sample dataset. Upload your own CSV with the same columns.")

approved = pd.read_csv(DATA_DIR / "approved_suppliers.csv")["supplier"].tolist()
threshold = st.sidebar.slider("Price variance threshold", 0.10, 0.60, 0.25, 0.05,
                              format="%.2f")

df, report = clean_data(raw)

# ---------------------------------------------------------------- KPIs
s = summary(df, approved)
c1, c2, c3, c4 = st.columns(4)
c1.metric("Total spend", f"€{s['total_spend_eur']:,.0f}")
c2.metric("Orders", f"{s['orders']:,}")
c3.metric("Maverick spend", f"€{s['maverick_spend_eur']:,.0f}", f"{s['maverick_share']:.1%} of total",
          delta_color="off")
c4.metric("Suppliers", s["suppliers"])

tab_clean, tab_abc, tab_price, tab_mav, tab_trend, tab_risk = st.tabs(
    ["Data quality", "ABC analysis", "Price variance", "Maverick buying", "Spend over time", "Supplier risk"])

with tab_clean:
    st.subheader("What the cleaning step fixed")
    st.write(f"- **{report['duplicates_removed']}** duplicate orders removed")
    st.write(f"- Supplier spellings reduced from **{report['supplier_spellings_before']}** "
             f"to **{report['supplier_spellings_after']}**")
    st.write(f"- **{report['missing_prices_dropped']}** orders without a price dropped")
    st.write(f"- **{report['missing_cost_center']}** orders without a cost center marked UNASSIGNED")
    st.dataframe(df.head(50), width="stretch")

with tab_abc:
    by = st.radio("Analyse by", ["supplier", "material", "category"], horizontal=True)
    abc = abc_analysis(df, by=by)
    fig = px.bar(abc, x=by, y="spend_eur", color="abc_class",
                 color_discrete_map={"A": "#1f4e79", "B": "#5b9bd5", "C": "#bdd7ee"},
                 labels={"spend_eur": "Spend (EUR)"})
    st.plotly_chart(fig, width="stretch")
    st.dataframe(abc.style.format({"spend_eur": "€{:,.0f}", "share": "{:.1%}",
                                   "cum_share": "{:.1%}"}), width="stretch")

with tab_price:
    pv = price_variance(df, threshold)
    st.subheader(f"{len(pv)} orders more than {threshold:.0%} above the median price")
    st.metric("Estimated overpayment", f"€{pv['overpaid_eur'].sum():,.0f}")
    st.dataframe(pv.style.format({"unit_price_eur": "€{:,.2f}", "median_price": "€{:,.2f}",
                                  "deviation": "{:+.0%}", "overpaid_eur": "€{:,.0f}"}),
                 width="stretch")

with tab_mav:
    mav = maverick_buying(df, approved)
    st.subheader("Orders with non-approved suppliers")
    fig = px.pie(mav, names="supplier", values="total_eur", hole=0.5)
    st.plotly_chart(fig, width="stretch")
    st.dataframe(mav, width="stretch")

with tab_trend:
    monthly = (df.set_index("order_date").groupby("category")["total_eur"]
                 .resample("MS").sum().reset_index())
    fig = px.line(monthly, x="order_date", y="total_eur", color="category",
                  labels={"total_eur": "Spend (EUR)", "order_date": "Month"})
    st.plotly_chart(fig, width="stretch")

with tab_risk:
    risk = concentration_risk(df)
    risky = risk[risk["risk"]]
    if len(risky) > 0:
        st.warning(f"{len(risky)} supplier(s) receive more than 30% of total spend.")
    else:
        st.success("No supplier receives more than 30% of total spend.")
    st.dataframe(risk.style.format({"share": "{:.1%}"}), width="stretch")

st.download_button("Download cleaned data (CSV)", df.to_csv(index=False),
                   "purchase_orders_clean.csv", "text/csv")
