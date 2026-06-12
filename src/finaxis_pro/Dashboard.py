"""FinAxis Pro — Market Dashboard (home page)."""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from utils import (INDEX_TICKERS, MOVERS_UNIVERSE, PERIOD_MAP, SECTOR_ETFS,
                   attribution, fmt_num, get_bulk_history, get_history,
                   page_setup)

page_setup("Market Dashboard", "🌐")
st.caption("Global indices, live chart, top movers and sector performance.")

# ---------------- Index tape ---------------- #
idx_close = get_bulk_history(tuple(INDEX_TICKERS.values()), period="5d", interval="1d")
cols = st.columns(4)
for i, (name, tk) in enumerate(INDEX_TICKERS.items()):
    with cols[i % 4]:
        if tk in idx_close.columns and idx_close[tk].dropna().shape[0] >= 2:
            s = idx_close[tk].dropna()
            last, prev = float(s.iloc[-1]), float(s.iloc[-2])
            st.metric(name, f"{last:,.2f}", f"{(last/prev-1)*100:+.2f}%")
        else:
            st.metric(name, "—", "n/a")

st.divider()

# ---------------- Main chart ---------------- #
left, right = st.columns([2.2, 1])

with left:
    c1, c2, c3 = st.columns([2, 1.4, 1.2])
    symbol = c1.text_input("Symbol", "SPY", help="Any Yahoo Finance symbol — e.g. SPY, AAPL, ^NSEI, RELIANCE.NS, BTC-USD").strip().upper()
    tf = c2.select_slider("Timeframe", options=list(PERIOD_MAP.keys()), value="6M")
    chart_type = c3.radio("Style", ["Candles", "Line"], horizontal=True, label_visibility="collapsed")

    period, interval = PERIOD_MAP[tf]
    df = get_history(symbol, period, interval)

    if df.empty:
        st.warning(f"No data returned for **{symbol}**. Check the symbol (Indian stocks need the `.NS` suffix).")
    else:
        last = float(df["Close"].iloc[-1])
        first = float(df["Close"].iloc[0])
        chg = (last / first - 1) * 100
        st.markdown(f"### {symbol} &nbsp; {last:,.2f} &nbsp; "
                    f"<span style='color:{'#16a34a' if chg >= 0 else '#dc2626'}'>{chg:+.2f}% ({tf})</span>",
                    unsafe_allow_html=True)
        fig = go.Figure()
        if chart_type == "Candles" and {"Open", "High", "Low"}.issubset(df.columns):
            fig.add_trace(go.Candlestick(x=df.index, open=df["Open"], high=df["High"],
                                         low=df["Low"], close=df["Close"], name=symbol))
        else:
            fig.add_trace(go.Scatter(x=df.index, y=df["Close"], mode="lines", name=symbol,
                                     line=dict(width=2), fill="tozeroy",
                                     fillcolor="rgba(59,130,246,0.08)"))
        if "Volume" in df.columns and df["Volume"].notna().any():
            fig.add_trace(go.Bar(x=df.index, y=df["Volume"], name="Volume", yaxis="y2",
                                 marker_color="rgba(120,120,160,0.35)"))
        fig.update_layout(height=420, margin=dict(l=10, r=10, t=10, b=10),
                          xaxis_rangeslider_visible=False, showlegend=False,
                          yaxis=dict(title=None),
                          yaxis2=dict(overlaying="y", side="right", showgrid=False,
                                      range=[0, df.get("Volume", pd.Series([1])).max() * 4]))
        st.plotly_chart(fig, use_container_width=True)

# ---------------- Movers ---------------- #
with right:
    st.subheader("Top movers")
    tab_g, tab_l, tab_a = st.tabs(["Gainers", "Losers", "Active"])
    prices = get_bulk_history(tuple(MOVERS_UNIVERSE), period="5d", interval="1d")

    if prices.empty or prices.dropna(how="all").shape[0] < 2:
        for t in (tab_g, tab_l, tab_a):
            t.info("Mover data unavailable right now.")
    else:
        valid = prices.dropna(axis=1, thresh=2)
        chg = (valid.iloc[-1] / valid.iloc[-2] - 1).dropna().sort_values()

        def table(series: pd.Series):
            out = pd.DataFrame({
                "Ticker": series.index,
                "Last": [f"{valid[t].iloc[-1]:,.2f}" for t in series.index],
                "Change": [f"{v*100:+.2f}%" for v in series.values],
            })
            st.dataframe(out, hide_index=True, use_container_width=True, height=330)

        with tab_g:
            table(chg.tail(8)[::-1])
        with tab_l:
            table(chg.head(8))
        with tab_a:
            # biggest absolute movers as the "most active" proxy
            active_order = chg.abs().sort_values(ascending=False).head(8).index
            table(chg.reindex(active_order))

st.divider()

# ---------------- Sector performance ---------------- #
st.subheader("Sector performance (1D / 1M / YTD)")
sec = get_bulk_history(tuple(SECTOR_ETFS.values()), period="ytd", interval="1d")
if sec.empty or sec.shape[0] < 2:
    st.info("Sector data unavailable right now.")
else:
    rows = []
    for name, tk in SECTOR_ETFS.items():
        if tk not in sec.columns:
            continue
        s = sec[tk].dropna()
        if len(s) < 2:
            continue
        d1 = s.iloc[-1] / s.iloc[-2] - 1
        m1 = s.iloc[-1] / s.iloc[max(0, len(s) - 22)] - 1
        ytd = s.iloc[-1] / s.iloc[0] - 1
        rows.append({"Sector": name, "1D": d1, "1M": m1, "YTD": ytd})
    if rows:
        sdf = pd.DataFrame(rows).sort_values("1D", ascending=False)
        fig = go.Figure(go.Bar(x=sdf["Sector"], y=sdf["1D"] * 100,
                               marker_color=["#16a34a" if v >= 0 else "#dc2626" for v in sdf["1D"]]))
        fig.update_layout(height=300, margin=dict(l=10, r=10, t=10, b=10),
                          yaxis_title="1-day %")
        st.plotly_chart(fig, use_container_width=True)
        st.dataframe(
            sdf.style.format({"1D": "{:+.2%}", "1M": "{:+.2%}", "YTD": "{:+.2%}"}),
            hide_index=True, use_container_width=True,
        )

attribution()
