"""
FinAxis Pro — shared utilities.
Cached data access (yfinance), technical indicators, risk metrics, formatting.
Every fetch is wrapped so a network/ticker failure never crashes a page.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
import pandas as pd
import streamlit as st
import yfinance as yf

# ----------------------------------------------------------------------------- #
# Constants
# ----------------------------------------------------------------------------- #

INDEX_TICKERS = {
    "S&P 500": "^GSPC",
    "Nasdaq 100": "^NDX",
    "Dow Jones": "^DJI",
    "Russell 2000": "^RUT",
    "Nifty 50": "^NSEI",
    "Sensex": "^BSESN",
    "FTSE 100": "^FTSE",
    "Nikkei 225": "^N225",
}

SECTOR_ETFS = {
    "Technology": "XLK",
    "Financials": "XLF",
    "Health Care": "XLV",
    "Energy": "XLE",
    "Cons. Discretionary": "XLY",
    "Cons. Staples": "XLP",
    "Industrials": "XLI",
    "Materials": "XLB",
    "Utilities": "XLU",
    "Real Estate": "XLRE",
    "Communications": "XLC",
}

MACRO_TICKERS = {
    "US 10Y Yield": "^TNX",
    "US 30Y Yield": "^TYX",
    "US 13W Yield": "^IRX",
    "VIX": "^VIX",
    "US Dollar Index": "DX-Y.NYB",
    "Gold": "GC=F",
    "Silver": "SI=F",
    "Crude Oil (WTI)": "CL=F",
    "Brent Crude": "BZ=F",
    "Copper": "HG=F",
    "Natural Gas": "NG=F",
    "Bitcoin": "BTC-USD",
    "Ethereum": "ETH-USD",
    "EUR/USD": "EURUSD=X",
    "USD/JPY": "JPY=X",
    "USD/INR": "INR=X",
    "GBP/USD": "GBPUSD=X",
}

MOVERS_UNIVERSE = [
    "AAPL", "MSFT", "NVDA", "GOOGL", "AMZN", "META", "TSLA", "AVGO", "AMD",
    "NFLX", "JPM", "V", "MA", "UNH", "XOM", "CVX", "WMT", "COST", "HD",
    "PG", "KO", "PEP", "MRK", "PFE", "LLY", "ORCL", "CRM", "ADBE", "INTC",
    "QCOM", "TXN", "BA", "CAT", "GS", "MS", "DIS", "NKE", "MCD", "IBM", "GE",
]

PERIOD_MAP = {
    "1D": ("1d", "5m"),
    "5D": ("5d", "15m"),
    "1M": ("1mo", "1h"),
    "6M": ("6mo", "1d"),
    "YTD": ("ytd", "1d"),
    "1Y": ("1y", "1d"),
    "5Y": ("5y", "1wk"),
    "Max": ("max", "1mo"),
}

# ----------------------------------------------------------------------------- #
# Page chrome
# ----------------------------------------------------------------------------- #

def page_setup(title: str, icon: str = "📈"):
    st.set_page_config(page_title=f"{title} | FinAxis Pro", page_icon=icon,
                       layout="wide", initial_sidebar_state="expanded")
    st.markdown(
        """
        <style>
        .block-container {padding-top: 1.6rem;}
        [data-testid="stMetric"] {
            background: rgba(128,128,128,0.07);
            border: 1px solid rgba(128,128,128,0.18);
            border-radius: 10px;
            padding: 12px 14px;
        }
        [data-testid="stMetricLabel"] {font-size: 0.82rem;}
        div[data-testid="stSidebarNav"]::before {
            content: "FINAXIS PRO";
            display: block;
            margin: 14px 0 4px 16px;
            font-size: 1.05rem;
            font-weight: 700;
            letter-spacing: 0.18em;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )
    st.title(title)


def attribution():
    with st.expander("Data sources & disclaimer"):
        st.caption(
            "Market data via Yahoo Finance (yfinance), delayed and provided as-is. "
            "Nothing in this app is investment advice; it is an analytical tool only."
        )

# ----------------------------------------------------------------------------- #
# Data access (all cached, all fault-tolerant)
# ----------------------------------------------------------------------------- #

@st.cache_data(ttl=300, show_spinner=False)
def get_history(ticker: str, period: str = "1y", interval: str = "1d") -> pd.DataFrame:
    """OHLCV history. Returns an empty DataFrame on any failure."""
    try:
        df = yf.Ticker(ticker).history(period=period, interval=interval, auto_adjust=True)
        if df is None or df.empty:
            return pd.DataFrame()
        df = df.dropna(subset=["Close"])
        return df
    except Exception:
        return pd.DataFrame()


@st.cache_data(ttl=300, show_spinner=False)
def get_bulk_history(tickers: tuple, period: str = "5d", interval: str = "1d") -> pd.DataFrame:
    """Close prices for many tickers in one request. Empty DataFrame on failure."""
    try:
        df = yf.download(list(tickers), period=period, interval=interval,
                         auto_adjust=True, progress=False, group_by="column", threads=True)
        if df is None or df.empty:
            return pd.DataFrame()
        if isinstance(df.columns, pd.MultiIndex):
            close = df["Close"]
        else:  # single ticker
            close = df[["Close"]]
            close.columns = [tickers[0]]
        return close.dropna(how="all")
    except Exception:
        return pd.DataFrame()


@st.cache_data(ttl=900, show_spinner=False)
def get_info(ticker: str) -> dict:
    try:
        info = yf.Ticker(ticker).info or {}
        return info if isinstance(info, dict) else {}
    except Exception:
        return {}


@st.cache_data(ttl=900, show_spinner=False)
def get_fast_info(ticker: str) -> dict:
    try:
        fi = yf.Ticker(ticker).fast_info
        return {k: getattr(fi, k, None) for k in
                ["last_price", "previous_close", "year_high", "year_low",
                 "market_cap", "currency", "last_volume"]}
    except Exception:
        return {}


@st.cache_data(ttl=1800, show_spinner=False)
def get_financials(ticker: str) -> dict:
    """Income statement, balance sheet, cash flow (annual + quarterly)."""
    out = {}
    try:
        t = yf.Ticker(ticker)
        for key, attr in [
            ("income", "income_stmt"), ("income_q", "quarterly_income_stmt"),
            ("balance", "balance_sheet"), ("balance_q", "quarterly_balance_sheet"),
            ("cashflow", "cashflow"), ("cashflow_q", "quarterly_cashflow"),
        ]:
            try:
                df = getattr(t, attr)
                out[key] = df if isinstance(df, pd.DataFrame) and not df.empty else pd.DataFrame()
            except Exception:
                out[key] = pd.DataFrame()
    except Exception:
        pass
    return out


@st.cache_data(ttl=600, show_spinner=False)
def get_news(ticker: str, limit: int = 12) -> list:
    try:
        raw = yf.Ticker(ticker).news or []
        items = []
        for n in raw[:limit]:
            c = n.get("content", n)  # new vs old yfinance schema
            title = c.get("title")
            if not title:
                continue
            link = (c.get("canonicalUrl") or {}).get("url") if isinstance(c.get("canonicalUrl"), dict) else c.get("link")
            items.append({
                "title": title,
                "publisher": (c.get("provider") or {}).get("displayName", c.get("publisher", "")),
                "link": link or "",
                "time": c.get("pubDate", "") or c.get("providerPublishTime", ""),
                "summary": c.get("summary", "") or "",
            })
        return items
    except Exception:
        return []

# ----------------------------------------------------------------------------- #
# Indicators
# ----------------------------------------------------------------------------- #

def sma(s: pd.Series, n: int) -> pd.Series:
    return s.rolling(n).mean()


def ema(s: pd.Series, n: int) -> pd.Series:
    return s.ewm(span=n, adjust=False).mean()


def rsi(close: pd.Series, n: int = 14) -> pd.Series:
    delta = close.diff()
    gain = delta.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean()
    loss = (-delta.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
    rs = gain / loss.replace(0, np.nan)
    return 100 - 100 / (1 + rs)


def macd(close: pd.Series, fast=12, slow=26, signal=9):
    line = ema(close, fast) - ema(close, slow)
    sig = line.ewm(span=signal, adjust=False).mean()
    return line, sig, line - sig


def bollinger(close: pd.Series, n=20, k=2.0):
    mid = sma(close, n)
    sd = close.rolling(n).std()
    return mid + k * sd, mid, mid - k * sd

# ----------------------------------------------------------------------------- #
# Risk / performance metrics
# ----------------------------------------------------------------------------- #

@dataclass
class RiskStats:
    cagr: float
    vol: float
    sharpe: float
    sortino: float
    max_dd: float
    var95: float
    cvar95: float


def risk_stats(returns: pd.Series, rf_annual: float = 0.04, periods: int = 252) -> RiskStats:
    r = returns.dropna()
    if len(r) < 2:
        return RiskStats(*([float("nan")] * 7))
    total = float((1 + r).prod())
    years = len(r) / periods
    cagr = total ** (1 / years) - 1 if years > 0 and total > 0 else float("nan")
    vol = float(r.std() * math.sqrt(periods))
    rf_p = rf_annual / periods
    excess = r - rf_p
    sharpe = float(excess.mean() / r.std() * math.sqrt(periods)) if r.std() > 0 else float("nan")
    downside = r[r < 0].std()
    sortino = float(excess.mean() / downside * math.sqrt(periods)) if downside and downside > 0 else float("nan")
    curve = (1 + r).cumprod()
    max_dd = float((curve / curve.cummax() - 1).min())
    var95 = float(np.percentile(r, 5))
    cvar95 = float(r[r <= var95].mean()) if (r <= var95).any() else var95
    return RiskStats(cagr, vol, sharpe, sortino, max_dd, var95, cvar95)

# ----------------------------------------------------------------------------- #
# Formatting helpers
# ----------------------------------------------------------------------------- #

def fmt_num(x, prefix: str = "", pct: bool = False, decimals: int = 2) -> str:
    if x is None or (isinstance(x, float) and (math.isnan(x) or math.isinf(x))):
        return "—"
    try:
        x = float(x)
    except (TypeError, ValueError):
        return str(x)
    if pct:
        return f"{x * 100:.{decimals}f}%"
    for unit, div in [("T", 1e12), ("B", 1e9), ("M", 1e6)]:
        if abs(x) >= div:
            return f"{prefix}{x / div:.{decimals}f}{unit}"
    return f"{prefix}{x:,.{decimals}f}"


def pct_change_label(cur: float, prev: float) -> str:
    if not prev:
        return "—"
    return f"{(cur / prev - 1) * 100:+.2f}%"


def safe_last(df: pd.DataFrame, col: str = "Close"):
    try:
        return float(df[col].iloc[-1])
    except Exception:
        return None
