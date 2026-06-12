"""FinAxis Pro — One-click research report generator."""
from datetime import datetime

import streamlit as st

from utils import (attribution, fmt_num, get_history, get_info, get_news,
                   page_setup, risk_stats)

page_setup("Reports", "📄")
st.caption("Generate a research snapshot for any symbol — preview it and download as Markdown.")

symbol = st.text_input("Symbol", "AAPL").strip().upper()
include_news = st.checkbox("Include latest headlines", value=True)

if st.button("Generate report", type="primary") and symbol:
    with st.spinner(f"Building report for {symbol}…"):
        info = get_info(symbol)
        hist = get_history(symbol, "5y", "1d")

        if hist.empty:
            st.error(f"No data for {symbol}.")
        else:
            close = hist["Close"]
            last = float(close.iloc[-1])
            rs = risk_stats(close.pct_change().tail(756))
            name = info.get("longName") or symbol

            def perf(n):
                return f"{(close.iloc[-1]/close.iloc[-n-1]-1)*100:+.1f}%" if len(close) > n else "—"

            lines = [
                f"# {name} ({symbol}) — Research Snapshot",
                f"*Generated {datetime.now():%Y-%m-%d %H:%M} · FinAxis Pro (Streamlit) · Data: Yahoo Finance*",
                "",
                "## Snapshot",
                f"- **Last price:** {last:,.2f} {info.get('currency', '')}",
                f"- **Market cap:** {fmt_num(info.get('marketCap'), '$')}",
                f"- **Sector / Industry:** {info.get('sector', '—')} / {info.get('industry', '—')}",
                f"- **P/E (ttm):** {fmt_num(info.get('trailingPE'))} · **P/B:** {fmt_num(info.get('priceToBook'))}",
                f"- **ROE:** {fmt_num(info.get('returnOnEquity'), pct=True, decimals=1)} · "
                f"**Profit margin:** {fmt_num(info.get('profitMargins'), pct=True, decimals=1)}",
                "",
                "## Performance",
                f"| 1M | 3M | 6M | 1Y | 3Y |",
                f"|---|---|---|---|---|",
                f"| {perf(21)} | {perf(63)} | {perf(126)} | {perf(252)} | {perf(756)} |",
                "",
                "## Risk (3Y daily)",
                f"- **CAGR:** {fmt_num(rs.cagr, pct=True, decimals=1)}",
                f"- **Annualized volatility:** {fmt_num(rs.vol, pct=True, decimals=1)}",
                f"- **Sharpe:** {fmt_num(rs.sharpe)} · **Sortino:** {fmt_num(rs.sortino)}",
                f"- **Max drawdown:** {fmt_num(rs.max_dd, pct=True, decimals=1)}",
                f"- **Daily VaR 95%:** {fmt_num(rs.var95, pct=True)} · **CVaR 95%:** {fmt_num(rs.cvar95, pct=True)}",
            ]

            if info.get("longBusinessSummary"):
                lines += ["", "## Business", info["longBusinessSummary"]]

            if include_news:
                items = get_news(symbol, 5)
                if items:
                    lines += ["", "## Latest headlines"]
                    for n in items:
                        src = f" — {n['publisher']}" if n.get("publisher") else ""
                        lines.append(f"- [{n['title']}]({n['link']}){src}" if n.get("link")
                                     else f"- {n['title']}{src}")

            lines += ["", "---", "*Auto-generated analytical snapshot. Not investment advice.*"]
            report = "\n".join(lines)

            st.success("Report ready.")
            st.download_button("Download report (.md)", report.encode(),
                               f"{symbol}_report_{datetime.now():%Y%m%d}.md", "text/markdown")
            st.download_button("Download 5Y prices (.csv)", hist.to_csv().encode(),
                               f"{symbol}_prices_5y.csv", "text/csv")
            st.divider()
            st.markdown(report)

attribution()
