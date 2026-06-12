# FinAxis Pro — Streamlit Edition (uv-packaged)

A multi-page financial terminal built with Streamlit and packaged with
[uv](https://docs.astral.sh/uv/): dashboard, stock analyzer, portfolio risk,
quant lab (backtesting / Monte Carlo / efficient frontier), financial
statements, macro dashboard, news and one-click reports.

## Quick start (uv)

```bash
# 1. install uv (once)
curl -LsSf https://astral.sh/uv/install.sh | sh        # macOS / Linux
# powershell -c "irm https://astral.sh/uv/install.ps1 | iex"   # Windows

# 2. run the app — uv creates the venv and installs everything from uv.lock
uv sync
uv run finaxis-pro
```

The app opens at http://localhost:8501. Pass any Streamlit flag through, e.g.:

```bash
uv run finaxis-pro --server.port 9000
```


## Deploying to Streamlit Community Cloud

Set the **main file path to `app.py`** in the deploy settings. `app.py` detects
that Streamlit Cloud is already running a server and registers the pages via
`st.navigation` instead of trying to launch a second runtime. Dependencies are
read from `pyproject.toml`/`uv.lock` (or `requirements.txt` as a fallback).

## Other ways to run

```bash
# run straight from the wheel, no checkout needed
uv build
uvx --from dist/finaxis_pro-1.0.0-py3-none-any.whl finaxis-pro

# install the CLI globally as a uv tool
uv tool install dist/finaxis_pro-1.0.0-py3-none-any.whl
finaxis-pro

# classic dev mode
uv run streamlit run src/finaxis_pro/Dashboard.py
```

## Project layout

```
pyproject.toml          # metadata, deps, finaxis-pro entry point (hatchling build)
uv.lock                 # fully pinned, reproducible dependency lockfile
.python-version         # pinned interpreter (3.12)
src/finaxis_pro/
    cli.py              # console entry point (launches Streamlit with dark theme)
    Dashboard.py        # home page
    utils.py            # cached data layer, indicators, risk metrics
    pages/              # Analyzer, Portfolio, Quant Lab, Financials, Economy, News, Reports, Settings
dist/                   # built wheel + sdist (uv build)
```

## Pages

| Page | What it does |
|---|---|
| Dashboard | Global indices tape, candlestick chart, gainers/losers/active, sector performance |
| Analyzer | Any symbol (incl. Indian `.NS`) with SMA/EMA/Bollinger/RSI/MACD + risk stats |
| Portfolio | Editable holdings, P/L, benchmark comparison, VaR, correlation matrix |
| Quant Lab | Crossover/RSI backtester (no look-ahead, with costs), Monte Carlo, efficient frontier |
| Financials | Statements (annual/quarterly), trends, ratios, CSV export |
| Economy | Treasury yields, VIX, dollar, FX, commodities, crypto |
| News / Reports | Headlines per ticker, downloadable Markdown research snapshots |

## Dev

```bash
uv sync --group dev      # adds pytest + ruff
uv run ruff check src
```

Data via Yahoo Finance (yfinance), delayed and provided as-is. **Not investment advice.**
