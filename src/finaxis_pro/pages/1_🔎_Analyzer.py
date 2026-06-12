"""FinAxis Pro — Stock Analyzer."""
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st

from utils import (PERIOD_MAP, attribution, bollinger, ema, fmt_num,
                   get_history, get_info, macd, page_setup, risk_stats, rsi, sma)

page_setup("Stock Analyzer", "🔎")
st.caption("Any stock, ETF, index or crypto. Indian stocks use the **.NS** suffix (e.g. RELIANCE.NS).")

QUICK = ["AAPL", "NVDA", "MSFT", "GOOGL", "TSLA", "RELIANCE.NS", "TCS.NS", "^NSEI", "BTC-USD"]

c1, c2 = st.columns([2.6, 1.4])
symbol = c1.text_input("Symbol", st.session_state.get("analyzer_symbol", "AAPL")).strip().upper()
tf = c2.select_slider("Timeframe", options=list(PERIOD_MAP.keys()), value="1Y")

qcols = st.columns(len(QUICK))
for i, q in enumerate(QUICK):
    if qcols[i].button(q, use_container_width=True, key=f"q_{q}"):
        st.session_state["analyzer_symbol"] = q
        st.rerun()

if not symbol:
    st.stop()

period, interval = PERIOD_MAP[tf]
df = get_history(symbol, period, interval)
info = get_info(symbol)

if df.empty:
    st.error(f"No data for **{symbol}** — verify the symbol on Yahoo Finance.")
    attribution()
    st.stop()

name = info.get("longName") or info.get("shortName") or symbol
last = float(df["Close"].iloc[-1])
first = float(df["Close"].iloc[0])
chg = last / first - 1

st.markdown(f"## {name} ({symbol})")
m = st.columns(6)
m[0].metric("Last", f"{last:,.2f}", f"{chg*100:+.2f}% ({tf})")
m[1].metric("Market cap", fmt_num(info.get("marketCap"), "$"))
m[2].metric("P/E (ttm)", fmt_num(info.get("trailingPE")))
m[3].metric("EPS (ttm)", fmt_num(info.get("trailingEps")))
m[4].metric("52w high", fmt_num(info.get("fiftyTwoWeekHigh")))
m[5].metric("52w low", fmt_num(info.get("fiftyTwoWeekLow")))

# ---------------- Indicator controls ---------------- #
with st.expander("Chart settings", expanded=True):
    s1, s2, s3, s4, s5 = st.columns(5)
    show_sma = s1.multiselect("SMA", [20, 50, 100, 200], default=[50, 200])
    show_ema = s2.multiselect("EMA", [9, 12, 21, 26], default=[])
    show_bb = s3.checkbox("Bollinger (20, 2σ)")
    show_rsi = s4.checkbox("RSI (14)", value=True)
    show_macd = s5.checkbox("MACD (12/26/9)", value=True)

close = df["Close"]
rows = 1 + int(show_rsi) + int(show_macd)
heights = [0.6] + [0.2] * (rows - 1) if rows > 1 else [1.0]
fig = make_subplots(rows=rows, cols=1, shared_xaxes=True,
                    vertical_spacing=0.04, row_heights=heights)

if {"Open", "High", "Low"}.issubset(df.columns):
    fig.add_trace(go.Candlestick(x=df.index, open=df["Open"], high=df["High"],
                                 low=df["Low"], close=close, name=symbol), row=1, col=1)
else:
    fig.add_trace(go.Scatter(x=df.index, y=close, name=symbol, line=dict(width=2)), row=1, col=1)

for n in show_sma:
    fig.add_trace(go.Scatter(x=df.index, y=sma(close, n), name=f"SMA {n}", line=dict(width=1.2)), row=1, col=1)
for n in show_ema:
    fig.add_trace(go.Scatter(x=df.index, y=ema(close, n), name=f"EMA {n}",
                             line=dict(width=1.2, dash="dot")), row=1, col=1)
if show_bb:
    up, mid, lo = bollinger(close)
    fig.add_trace(go.Scatter(x=df.index, y=up, name="BB upper", line=dict(width=1, color="gray")), row=1, col=1)
    fig.add_trace(go.Scatter(x=df.index, y=lo, name="BB lower", line=dict(width=1, color="gray"),
                             fill="tonexty", fillcolor="rgba(128,128,128,0.08)"), row=1, col=1)

r = 2
if show_rsi:
    fig.add_trace(go.Scatter(x=df.index, y=rsi(close), name="RSI", line=dict(width=1.4)), row=r, col=1)
    fig.add_hline(y=70, line_dash="dot", line_color="#dc2626", row=r, col=1)
    fig.add_hline(y=30, line_dash="dot", line_color="#16a34a", row=r, col=1)
    r += 1
if show_macd:
    line, sig, hist = macd(close)
    fig.add_trace(go.Bar(x=df.index, y=hist, name="MACD hist",
                         marker_color=["#16a34a" if v >= 0 else "#dc2626" for v in hist.fillna(0)]), row=r, col=1)
    fig.add_trace(go.Scatter(x=df.index, y=line, name="MACD", line=dict(width=1.3)), row=r, col=1)
    fig.add_trace(go.Scatter(x=df.index, y=sig, name="Signal", line=dict(width=1.1, dash="dot")), row=r, col=1)

fig.update_layout(height=320 + 160 * rows, margin=dict(l=10, r=10, t=20, b=10),
                  xaxis_rangeslider_visible=False,
                  legend=dict(orientation="h", y=1.02))
st.plotly_chart(fig, use_container_width=True)

# ---------------- Performance & risk ---------------- #
st.subheader("Performance & risk")
daily = get_history(symbol, "5y", "1d")["Close"]
if len(daily) > 30:
    rets = daily.pct_change()
    horizons = {"1M": 21, "3M": 63, "6M": 126, "1Y": 252, "3Y": 756, "5Y": 1260}
    pc = st.columns(len(horizons))
    for i, (lbl, n) in enumerate(horizons.items()):
        if len(daily) > n:
            v = daily.iloc[-1] / daily.iloc[-n - 1] - 1
            pc[i].metric(lbl, f"{v*100:+.1f}%")
        else:
            pc[i].metric(lbl, "—")

    rs = risk_stats(rets.tail(756))
    rc = st.columns(6)
    rc[0].metric("Ann. volatility", fmt_num(rs.vol, pct=True, decimals=1))
    rc[1].metric("Sharpe (3Y)", fmt_num(rs.sharpe))
    rc[2].metric("Sortino (3Y)", fmt_num(rs.sortino))
    rc[3].metric("Max drawdown", fmt_num(rs.max_dd, pct=True, decimals=1))
    rc[4].metric("Daily VaR 95%", fmt_num(rs.var95, pct=True))
    rc[5].metric("CVaR 95%", fmt_num(rs.cvar95, pct=True))
else:
    st.info("Not enough daily history for risk statistics.")

# ---------------- Profile ---------------- #
if info.get("longBusinessSummary"):
    with st.expander("Company profile"):
        meta = st.columns(4)
        meta[0].write(f"**Sector:** {info.get('sector', '—')}")
        meta[1].write(f"**Industry:** {info.get('industry', '—')}")
        meta[2].write(f"**Employees:** {fmt_num(info.get('fullTimeEmployees'), decimals=0)}")
        meta[3].write(f"**Country:** {info.get('country', '—')}")
        st.write(info["longBusinessSummary"])

with st.expander("Download data"):
    st.download_button("Download price history (CSV)",
                       df.to_csv().encode(), f"{symbol}_{tf}.csv", "text/csv")

attribution()
