"""FinAxis Pro — Portfolio tracker & risk."""
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from utils import (attribution, fmt_num, get_bulk_history, page_setup, risk_stats)

page_setup("Portfolio", "💼")
st.caption("Track holdings, compare against a benchmark, and inspect portfolio risk.")

DEFAULT = pd.DataFrame({
    "Ticker": ["AAPL", "MSFT", "NVDA", "AMZN"],
    "Shares": [10.0, 8.0, 6.0, 5.0],
    "Cost basis": [150.0, 300.0, 450.0, 130.0],
})

if "portfolio_df" not in st.session_state:
    st.session_state["portfolio_df"] = DEFAULT.copy()

st.subheader("Holdings")
edited = st.data_editor(
    st.session_state["portfolio_df"], num_rows="dynamic", use_container_width=True,
    column_config={
        "Ticker": st.column_config.TextColumn(required=True),
        "Shares": st.column_config.NumberColumn(min_value=0.0, format="%.4f"),
        "Cost basis": st.column_config.NumberColumn(min_value=0.0, format="%.2f",
                                                    help="Average purchase price per share"),
    },
)
st.session_state["portfolio_df"] = edited

bench = st.selectbox("Benchmark", ["SPY", "QQQ", "^GSPC", "^NSEI", "VT"], index=0)

holdings = edited.dropna(subset=["Ticker"]).copy()
holdings["Ticker"] = holdings["Ticker"].astype(str).str.upper().str.strip()
holdings = holdings[(holdings["Ticker"] != "") & (holdings["Shares"].fillna(0) > 0)]

if holdings.empty:
    st.info("Add at least one holding with a positive share count.")
    attribution()
    st.stop()

tickers = tuple(sorted(set(holdings["Ticker"])) + [bench])
prices = get_bulk_history(tickers, period="2y", interval="1d")

missing = [t for t in holdings["Ticker"] if t not in prices.columns or prices[t].dropna().empty]
if missing:
    st.warning(f"No data for: {', '.join(missing)} — these are excluded.")
    holdings = holdings[~holdings["Ticker"].isin(missing)]
if holdings.empty or prices.empty:
    st.error("Could not load price data for the portfolio.")
    attribution()
    st.stop()

prices = prices.dropna(how="all").ffill()
last = prices.iloc[-1]
prev = prices.iloc[-2] if len(prices) > 1 else last

holdings["Last"] = holdings["Ticker"].map(last)
holdings["Value"] = holdings["Last"] * holdings["Shares"]
holdings["Day %"] = holdings["Ticker"].map(last / prev - 1)
holdings["Cost"] = holdings["Cost basis"].fillna(0) * holdings["Shares"]
holdings["P/L"] = holdings["Value"] - holdings["Cost"]
holdings["P/L %"] = np.where(holdings["Cost"] > 0, holdings["P/L"] / holdings["Cost"], np.nan)
total_value = holdings["Value"].sum()
holdings["Weight"] = holdings["Value"] / total_value

day_pl = (holdings["Value"] * holdings["Day %"]).sum()
total_cost = holdings["Cost"].sum()

m = st.columns(4)
m[0].metric("Portfolio value", fmt_num(total_value, "$"))
m[1].metric("Day P/L", fmt_num(day_pl, "$"), f"{day_pl/total_value*100:+.2f}%")
m[2].metric("Total P/L", fmt_num(holdings['P/L'].sum(), "$"),
            f"{(total_value/total_cost-1)*100:+.1f}%" if total_cost > 0 else None)
m[3].metric("Positions", f"{len(holdings)}")

st.dataframe(
    holdings[["Ticker", "Shares", "Last", "Value", "Weight", "Day %", "P/L", "P/L %"]]
    .style.format({"Shares": "{:.2f}", "Last": "{:,.2f}", "Value": "{:,.0f}",
                   "Weight": "{:.1%}", "Day %": "{:+.2%}", "P/L": "{:+,.0f}", "P/L %": "{:+.1%}"}),
    hide_index=True, use_container_width=True,
)

# ---------------- Performance vs benchmark ---------------- #
st.subheader("Performance vs benchmark (2Y, current weights)")
port_px = prices[list(holdings["Ticker"])].dropna()
weights = holdings.set_index("Ticker").loc[port_px.columns, "Weight"].values
port_ret = port_px.pct_change().fillna(0) @ weights
port_curve = (1 + pd.Series(port_ret, index=port_px.index)).cumprod()

fig = go.Figure()
fig.add_trace(go.Scatter(x=port_curve.index, y=(port_curve - 1) * 100, name="Portfolio", line=dict(width=2.2)))
if bench in prices.columns:
    b = prices[bench].dropna()
    b = (b / b.iloc[0] - 1) * 100
    fig.add_trace(go.Scatter(x=b.index, y=b, name=bench, line=dict(width=1.6, dash="dot")))
fig.update_layout(height=380, margin=dict(l=10, r=10, t=10, b=10), yaxis_title="Return %",
                  legend=dict(orientation="h"))
st.plotly_chart(fig, use_container_width=True)

# ---------------- Risk & allocation ---------------- #
c1, c2 = st.columns(2)
with c1:
    st.subheader("Allocation")
    pie = px.pie(holdings, values="Value", names="Ticker", hole=0.45)
    pie.update_layout(height=340, margin=dict(l=10, r=10, t=10, b=10))
    st.plotly_chart(pie, use_container_width=True)

with c2:
    st.subheader("Risk (2Y daily)")
    rs = risk_stats(pd.Series(port_ret, index=port_px.index))
    rc = st.columns(2)
    rc[0].metric("CAGR", fmt_num(rs.cagr, pct=True, decimals=1))
    rc[1].metric("Volatility", fmt_num(rs.vol, pct=True, decimals=1))
    rc[0].metric("Sharpe", fmt_num(rs.sharpe))
    rc[1].metric("Sortino", fmt_num(rs.sortino))
    rc[0].metric("Max drawdown", fmt_num(rs.max_dd, pct=True, decimals=1))
    rc[1].metric("Daily VaR 95%", fmt_num(rs.var95, pct=True))

if len(port_px.columns) > 1:
    st.subheader("Correlation matrix")
    corr = port_px.pct_change().corr()
    hm = px.imshow(corr, text_auto=".2f", color_continuous_scale="RdBu_r", zmin=-1, zmax=1, aspect="auto")
    hm.update_layout(height=360, margin=dict(l=10, r=10, t=10, b=10))
    st.plotly_chart(hm, use_container_width=True)

st.download_button("Export holdings (CSV)", holdings.to_csv(index=False).encode(),
                   "portfolio.csv", "text/csv")
attribution()
