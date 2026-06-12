"""FinAxis Pro — Economy & macro dashboard."""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from utils import MACRO_TICKERS, attribution, get_bulk_history, get_history, page_setup

page_setup("Economy", "🏦")
st.caption("Rates, currencies, commodities and volatility — the macro picture at a glance.")

data = get_bulk_history(tuple(MACRO_TICKERS.values()), period="5d", interval="1d")

groups = {
    "Rates & volatility": ["US 10Y Yield", "US 30Y Yield", "US 13W Yield", "VIX"],
    "Currencies": ["US Dollar Index", "EUR/USD", "USD/JPY", "USD/INR", "GBP/USD"],
    "Commodities": ["Gold", "Silver", "Crude Oil (WTI)", "Brent Crude", "Copper", "Natural Gas"],
    "Crypto": ["Bitcoin", "Ethereum"],
}

for group, names in groups.items():
    st.subheader(group)
    cols = st.columns(min(len(names), 6))
    for i, name in enumerate(names):
        tk = MACRO_TICKERS[name]
        with cols[i % len(cols)]:
            if not data.empty and tk in data.columns and data[tk].dropna().shape[0] >= 2:
                s = data[tk].dropna()
                last, prev = float(s.iloc[-1]), float(s.iloc[-2])
                st.metric(name, f"{last:,.2f}", f"{(last/prev-1)*100:+.2f}%")
            else:
                st.metric(name, "—", "n/a")

st.divider()
c1, c2 = st.columns(2)

# ---------------- US yield curve proxy ---------------- #
with c1:
    st.subheader("US Treasury yields (1Y history)")
    fig = go.Figure()
    any_data = False
    for name, tk in [("13W", "^IRX"), ("5Y", "^FVX"), ("10Y", "^TNX"), ("30Y", "^TYX")]:
        h = get_history(tk, "1y", "1d")
        if not h.empty:
            any_data = True
            fig.add_trace(go.Scatter(x=h.index, y=h["Close"], name=name, line=dict(width=1.6)))
    if any_data:
        fig.update_layout(height=360, margin=dict(l=10, r=10, t=10, b=10),
                          yaxis_title="Yield %", legend=dict(orientation="h"))
        st.plotly_chart(fig, use_container_width=True)
        st.caption("A 10Y yield below the 13W yield indicates an inverted curve — a classic recession watch signal.")
    else:
        st.info("Yield data unavailable right now.")

# ---------------- VIX ---------------- #
with c2:
    st.subheader("VIX — market fear gauge (1Y)")
    vix = get_history("^VIX", "1y", "1d")
    if vix.empty:
        st.info("VIX data unavailable right now.")
    else:
        fig = go.Figure(go.Scatter(x=vix.index, y=vix["Close"], fill="tozeroy",
                                   line=dict(color="#7c3aed", width=1.6),
                                   fillcolor="rgba(124,58,237,0.10)"))
        fig.add_hline(y=20, line_dash="dot", annotation_text="Elevated (20)")
        fig.add_hline(y=30, line_dash="dot", line_color="#dc2626", annotation_text="Stress (30)")
        fig.update_layout(height=360, margin=dict(l=10, r=10, t=10, b=10))
        st.plotly_chart(fig, use_container_width=True)

# ---------------- Cross-asset 6M comparison ---------------- #
st.subheader("Cross-asset performance (6M, rebased to 100)")
picks = st.multiselect("Assets", list(MACRO_TICKERS.keys()),
                       default=["Gold", "Crude Oil (WTI)", "Bitcoin", "US Dollar Index"])
if picks:
    hist = get_bulk_history(tuple(MACRO_TICKERS[p] for p in picks), period="6mo", interval="1d")
    if not hist.empty:
        fig = go.Figure()
        for p in picks:
            tk = MACRO_TICKERS[p]
            if tk in hist.columns:
                s = hist[tk].dropna()
                if len(s) > 1:
                    fig.add_trace(go.Scatter(x=s.index, y=s / s.iloc[0] * 100, name=p, line=dict(width=1.8)))
        fig.update_layout(height=400, margin=dict(l=10, r=10, t=10, b=10),
                          yaxis_title="Rebased (start = 100)", legend=dict(orientation="h"))
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("Comparison data unavailable right now.")

attribution()
