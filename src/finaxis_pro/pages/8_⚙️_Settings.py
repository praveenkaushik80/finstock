"""FinAxis Pro — Settings."""
import streamlit as st

from utils import attribution, page_setup

page_setup("Settings", "⚙️")

st.subheader("Data & cache")
st.write("Quotes are cached for 5 minutes, fundamentals for 15–30 minutes, to keep pages fast "
         "and avoid hammering the data provider.")
if st.button("Clear all cached data", type="primary"):
    st.cache_data.clear()
    st.success("Cache cleared — pages will refetch fresh data on next load.")

st.subheader("Theme")
st.write("Use the **☰ menu → Settings → Theme** in the top-right corner to switch between "
         "light and dark mode, or set it permanently in `.streamlit/config.toml`.")

st.subheader("Defaults")
default_symbol = st.text_input("Default analyzer symbol", st.session_state.get("analyzer_symbol", "AAPL"))
if st.button("Save defaults"):
    st.session_state["analyzer_symbol"] = default_symbol.strip().upper()
    st.success(f"Default analyzer symbol set to {st.session_state['analyzer_symbol']}.")

st.subheader("About")
st.markdown(
    """
    **FinAxis Pro (Streamlit edition)** — a multi-page financial terminal:

    - **Dashboard** — global indices, candlestick chart, movers, sector performance
    - **Analyzer** — any symbol with SMA/EMA/Bollinger/RSI/MACD and risk stats
    - **Portfolio** — editable holdings, benchmark comparison, VaR, correlations
    - **Quant Lab** — strategy backtesting, Monte Carlo simulation, efficient frontier
    - **Financials** — statements, trends and ratios
    - **Economy** — rates, FX, commodities, VIX and yield history
    - **News** & **Reports** — headlines and downloadable research snapshots

    Data is delayed and provided as-is via Yahoo Finance. Not investment advice.
    """
)

attribution()
