"""FinAxis Pro — Quant Lab: backtesting, Monte Carlo, portfolio optimization."""
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from utils import (attribution, ema, fmt_num, get_bulk_history, get_history,
                   page_setup, risk_stats, rsi, sma)

page_setup("Quant Lab", "🧪")
tab_bt, tab_mc, tab_ef = st.tabs(["Strategy backtester", "Monte Carlo", "Efficient frontier"])

# ============================================================================ #
# Backtester
# ============================================================================ #
with tab_bt:
    c1, c2, c3 = st.columns(3)
    symbol = c1.text_input("Symbol", "SPY", key="bt_sym").strip().upper()
    strategy = c2.selectbox("Strategy", ["SMA crossover", "EMA crossover", "RSI mean-reversion", "Buy & hold"])
    years = c3.select_slider("History", ["2y", "5y", "10y", "max"], value="5y")

    p1 = p2 = None
    if "crossover" in strategy:
        cc = st.columns(2)
        p1 = cc[0].number_input("Fast window", 2, 200, 50)
        p2 = cc[1].number_input("Slow window", 5, 400, 200)
        if p1 >= p2:
            st.error("Fast window must be smaller than slow window.")
            st.stop()
    elif strategy == "RSI mean-reversion":
        cc = st.columns(2)
        p1 = cc[0].number_input("Buy below RSI", 5, 50, 30)
        p2 = cc[1].number_input("Sell above RSI", 50, 95, 70)

    cost_bps = st.slider("Transaction cost per trade (bps)", 0, 50, 5)

    df = get_history(symbol, years, "1d")
    if df.empty or len(df) < 60:
        st.warning(f"Not enough data for {symbol}.")
    else:
        close = df["Close"]
        if strategy == "SMA crossover":
            signal = (sma(close, int(p1)) > sma(close, int(p2))).astype(int)
        elif strategy == "EMA crossover":
            signal = (ema(close, int(p1)) > ema(close, int(p2))).astype(int)
        elif strategy == "RSI mean-reversion":
            r = rsi(close)
            sig = pd.Series(np.nan, index=close.index)
            sig[r < p1] = 1
            sig[r > p2] = 0
            signal = sig.ffill().fillna(0)
        else:
            signal = pd.Series(1, index=close.index)

        pos = signal.shift(1).fillna(0)          # trade next bar — no look-ahead
        trades = pos.diff().abs().fillna(0)
        daily = close.pct_change().fillna(0)
        strat_ret = pos * daily - trades * cost_bps / 10_000

        strat_curve = (1 + strat_ret).cumprod()
        bh_curve = (1 + daily).cumprod()

        srs, brs = risk_stats(strat_ret), risk_stats(daily)
        m = st.columns(6)
        m[0].metric("Strategy CAGR", fmt_num(srs.cagr, pct=True, decimals=1),
                    f"{(srs.cagr - brs.cagr)*100:+.1f} pp vs B&H" if not np.isnan(brs.cagr) else None)
        m[1].metric("Total return", fmt_num(strat_curve.iloc[-1] - 1, pct=True, decimals=1))
        m[2].metric("Sharpe", fmt_num(srs.sharpe))
        m[3].metric("Max drawdown", fmt_num(srs.max_dd, pct=True, decimals=1))
        m[4].metric("Volatility", fmt_num(srs.vol, pct=True, decimals=1))
        m[5].metric("Round trips", f"{int(trades.sum() // 2)}")

        fig = go.Figure()
        fig.add_trace(go.Scatter(x=strat_curve.index, y=strat_curve, name="Strategy", line=dict(width=2.2)))
        fig.add_trace(go.Scatter(x=bh_curve.index, y=bh_curve, name="Buy & hold",
                                 line=dict(width=1.5, dash="dot")))
        fig.update_layout(height=400, margin=dict(l=10, r=10, t=10, b=10),
                          yaxis_title="Growth of $1", legend=dict(orientation="h"))
        st.plotly_chart(fig, use_container_width=True)

        dd = strat_curve / strat_curve.cummax() - 1
        figd = go.Figure(go.Scatter(x=dd.index, y=dd * 100, fill="tozeroy",
                                    line=dict(color="#dc2626", width=1)))
        figd.update_layout(height=200, margin=dict(l=10, r=10, t=10, b=10),
                           yaxis_title="Drawdown %")
        st.plotly_chart(figd, use_container_width=True)
        st.caption("Signals execute on the next bar (no look-ahead). Costs applied per position change. "
                   "Past performance does not predict future results.")

# ============================================================================ #
# Monte Carlo
# ============================================================================ #
with tab_mc:
    c1, c2, c3, c4 = st.columns(4)
    mc_sym = c1.text_input("Symbol", "AAPL", key="mc_sym").strip().upper()
    horizon = c2.number_input("Horizon (trading days)", 21, 1260, 252)
    n_paths = c3.select_slider("Simulations", [200, 500, 1000, 2000, 5000], value=1000)
    seed = c4.number_input("Random seed", 0, 9999, 42)

    hist = get_history(mc_sym, "5y", "1d")
    if hist.empty or len(hist) < 100:
        st.warning(f"Not enough history for {mc_sym}.")
    else:
        rets = np.log(hist["Close"] / hist["Close"].shift(1)).dropna()
        mu, sigma = float(rets.mean()), float(rets.std())
        s0 = float(hist["Close"].iloc[-1])

        rng = np.random.default_rng(int(seed))
        shocks = rng.normal(mu, sigma, size=(int(horizon), int(n_paths)))
        paths = s0 * np.exp(np.cumsum(shocks, axis=0))

        finals = paths[-1]
        pcts = np.percentile(finals, [5, 25, 50, 75, 95])
        m = st.columns(5)
        for col, (lbl, v) in zip(m, zip(["P5", "P25", "Median", "P75", "P95"], pcts)):
            col.metric(lbl, f"{v:,.2f}", f"{(v/s0-1)*100:+.1f}%")

        x = np.arange(horizon)
        fig = go.Figure()
        for i in range(min(120, n_paths)):
            fig.add_trace(go.Scatter(x=x, y=paths[:, i], mode="lines",
                                     line=dict(width=0.6, color="rgba(99,102,241,0.18)"),
                                     showlegend=False, hoverinfo="skip"))
        for q, nmq, colr in [(5, "P5", "#dc2626"), (50, "Median", "#111827"), (95, "P95", "#16a34a")]:
            fig.add_trace(go.Scatter(x=x, y=np.percentile(paths, q, axis=1), name=nmq,
                                     line=dict(width=2, color=colr)))
        fig.update_layout(height=420, margin=dict(l=10, r=10, t=10, b=10),
                          yaxis_title="Price", xaxis_title="Trading days ahead",
                          legend=dict(orientation="h"))
        st.plotly_chart(fig, use_container_width=True)
        st.caption(f"Geometric Brownian motion calibrated on 5y daily log returns "
                   f"(μ={mu*252:.1%}/yr, σ={sigma*np.sqrt(252):.1%}/yr). "
                   f"P(loss) ≈ {np.mean(finals < s0)*100:.0f}%. Illustrative only.")

# ============================================================================ #
# Efficient frontier
# ============================================================================ #
with tab_ef:
    syms = st.text_input("Tickers (comma-separated, 2–10)", "AAPL, MSFT, NVDA, AMZN, JPM")
    tickers = tuple(dict.fromkeys(t.strip().upper() for t in syms.split(",") if t.strip()))[:10]
    if len(tickers) < 2:
        st.info("Enter at least two tickers.")
    else:
        px_ = get_bulk_history(tickers, period="3y", interval="1d").dropna()
        valid = [t for t in tickers if t in px_.columns]
        if len(valid) < 2 or px_.empty:
            st.warning("Couldn't load enough data for those tickers.")
        else:
            rets = px_[valid].pct_change().dropna()
            mean_a = rets.mean() * 252
            cov_a = rets.cov() * 252
            rng = np.random.default_rng(7)
            n = 4000
            w = rng.dirichlet(np.ones(len(valid)), n)
            port_r = w @ mean_a.values
            port_v = np.sqrt(np.einsum("ij,jk,ik->i", w, cov_a.values, w))
            sharpe = (port_r - 0.04) / port_v

            best = int(np.argmax(sharpe))
            minv = int(np.argmin(port_v))

            fig = go.Figure()
            fig.add_trace(go.Scatter(x=port_v * 100, y=port_r * 100, mode="markers",
                                     marker=dict(size=4, color=sharpe, colorscale="Viridis",
                                                 colorbar=dict(title="Sharpe")),
                                     name="Portfolios", hoverinfo="skip"))
            fig.add_trace(go.Scatter(x=[port_v[best] * 100], y=[port_r[best] * 100], mode="markers",
                                     marker=dict(size=14, symbol="star", color="#dc2626"),
                                     name="Max Sharpe"))
            fig.add_trace(go.Scatter(x=[port_v[minv] * 100], y=[port_r[minv] * 100], mode="markers",
                                     marker=dict(size=12, symbol="diamond", color="#2563eb"),
                                     name="Min volatility"))
            fig.update_layout(height=440, margin=dict(l=10, r=10, t=10, b=10),
                              xaxis_title="Annualized volatility %",
                              yaxis_title="Annualized return %")
            st.plotly_chart(fig, use_container_width=True)

            out = pd.DataFrame({
                "Ticker": valid,
                "Max-Sharpe weight": w[best],
                "Min-vol weight": w[minv],
            })
            st.dataframe(out.style.format({"Max-Sharpe weight": "{:.1%}", "Min-vol weight": "{:.1%}"}),
                         hide_index=True, use_container_width=True)
            st.caption("Random-portfolio (Dirichlet) frontier on 3y daily returns, long-only, rf = 4%.")

attribution()
