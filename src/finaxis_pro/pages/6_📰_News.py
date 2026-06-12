"""FinAxis Pro — Market & ticker news."""
import streamlit as st

from utils import attribution, get_news, page_setup

page_setup("News", "📰")
st.caption("Latest headlines per symbol, sourced from Yahoo Finance.")

c1, c2 = st.columns([2, 1])
symbols_raw = c1.text_input("Symbols (comma-separated)", "AAPL, NVDA, ^GSPC")
limit = c2.slider("Headlines per symbol", 3, 15, 6)

symbols = [s.strip().upper() for s in symbols_raw.split(",") if s.strip()][:6]
if not symbols:
    st.info("Enter at least one symbol.")
    attribution()
    st.stop()

tabs = st.tabs(symbols)
for tab, sym in zip(tabs, symbols):
    with tab:
        items = get_news(sym, limit)
        if not items:
            st.info(f"No recent headlines found for {sym}.")
            continue
        for n in items:
            with st.container(border=True):
                title = n["title"]
                if n["link"]:
                    st.markdown(f"**[{title}]({n['link']})**")
                else:
                    st.markdown(f"**{title}**")
                meta = " · ".join(x for x in [n.get("publisher", ""), str(n.get("time", ""))[:16]] if x)
                if meta:
                    st.caption(meta)
                if n.get("summary"):
                    st.write(n["summary"][:280] + ("…" if len(n["summary"]) > 280 else ""))

attribution()
