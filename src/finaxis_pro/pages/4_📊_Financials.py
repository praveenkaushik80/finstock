"""FinAxis Pro — Financial statements & ratios."""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from utils import attribution, fmt_num, get_financials, get_info, page_setup

page_setup("Financials", "📊")
st.caption("Income statement, balance sheet, cash flow and key ratios for any listed company.")

symbol = st.text_input("Symbol", "AAPL").strip().upper()
freq = st.radio("Frequency", ["Annual", "Quarterly"], horizontal=True)

if not symbol:
    st.stop()

fin = get_financials(symbol)
info = get_info(symbol)
suffix = "" if freq == "Annual" else "_q"
income, balance, cashflow = fin.get(f"income{suffix}"), fin.get(f"balance{suffix}"), fin.get(f"cashflow{suffix}")

if income is None or income.empty:
    st.error(f"No financial statements found for **{symbol}** (indices, crypto and some ETFs have none).")
    attribution()
    st.stop()

st.markdown(f"## {info.get('longName', symbol)}")

# ---------------- Key ratios ---------------- #
m = st.columns(6)
m[0].metric("Market cap", fmt_num(info.get("marketCap"), "$"))
m[1].metric("P/E (ttm)", fmt_num(info.get("trailingPE")))
m[2].metric("P/B", fmt_num(info.get("priceToBook")))
m[3].metric("ROE", fmt_num(info.get("returnOnEquity"), pct=True, decimals=1))
m[4].metric("Profit margin", fmt_num(info.get("profitMargins"), pct=True, decimals=1))
m[5].metric("Debt/Equity", fmt_num((info.get("debtToEquity") or 0) / 100 if info.get("debtToEquity") else None))

# ---------------- Trend chart ---------------- #
def pick(df: pd.DataFrame, names: list):
    for n in names:
        if n in df.index:
            return df.loc[n]
    return None

rev = pick(income, ["Total Revenue", "Operating Revenue"])
ni = pick(income, ["Net Income", "Net Income Common Stockholders"])
fcf = pick(cashflow, ["Free Cash Flow"]) if cashflow is not None and not cashflow.empty else None

if rev is not None:
    fig = go.Figure()
    cols = rev.index[::-1]
    labels = [c.strftime("%Y-%m") if hasattr(c, "strftime") else str(c) for c in cols]
    fig.add_trace(go.Bar(x=labels, y=rev[cols].values, name="Revenue"))
    if ni is not None:
        fig.add_trace(go.Bar(x=labels, y=ni.reindex(cols).values, name="Net income"))
    if fcf is not None:
        fig.add_trace(go.Scatter(x=labels, y=fcf.reindex(cols).values, name="Free cash flow",
                                 mode="lines+markers", line=dict(width=2)))
    fig.update_layout(height=360, barmode="group", margin=dict(l=10, r=10, t=10, b=10),
                      legend=dict(orientation="h"), yaxis_title=info.get("financialCurrency", "USD"))
    st.plotly_chart(fig, use_container_width=True)

# ---------------- Statements ---------------- #
def show_statement(df: pd.DataFrame, label: str):
    if df is None or df.empty:
        st.info(f"{label} unavailable.")
        return
    disp = df.copy()
    disp.columns = [c.strftime("%Y-%m") if hasattr(c, "strftime") else str(c) for c in disp.columns]
    disp = disp.map(lambda v: fmt_num(v) if pd.notna(v) else "—")
    st.dataframe(disp, use_container_width=True, height=480)
    st.download_button(f"Download {label} (CSV)", df.to_csv().encode(),
                       f"{symbol}_{label.lower().replace(' ', '_')}.csv", "text/csv",
                       key=f"dl_{label}")

t1, t2, t3 = st.tabs(["Income statement", "Balance sheet", "Cash flow"])
with t1:
    show_statement(income, "Income statement")
with t2:
    show_statement(balance, "Balance sheet")
with t3:
    show_statement(cashflow, "Cash flow")

attribution()
