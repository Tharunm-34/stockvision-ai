# StockVision AI 8.0

A modular, multi-page **Stock Market Analytics & AI Prediction Platform** built with Python, Streamlit, Plotly, Scikit-learn, SciPy, SQLite, and Yahoo Finance.

## Features (20 Pages Across 4 Sections)

### Markets
- **Overview** — Executive KPIs, Candlestick + Moving Averages + Bollinger Bands + Volume, RSI (14), MACD (12,26,9)
- **Live Market** — India (NIFTY 50, SENSEX, NIFTY BANK) & US (NASDAQ, S&P 500, DOW JONES) benchmarks plus watchlist movers
- **Intraday** — 1m–1h candlestick & VWAP explorer in IST with CSV export
- **Stock Compare** — Normalized Growth of 100, volatility, Sharpe, max drawdown, and correlation matrix
- **Screener** — Technical scoring (0–5) across India, US, or combined universes with CSV export
- **Sectors** — Sector average returns and constituent heatmap treemap (India & US)
- **News & Sentiment** — VADER headline polarity scoring with automatic Google News RSS fallback

### AI & Quant
- **AI Lab** — Random Forest, Extra Trees, and HistGradientBoosting compared on chronological train/val/test splits with **leak-free** permutation importance
- **Deep Learning** — Optional TensorFlow/Keras 3 LSTM & GRU sequence forecasting (training-only MinMax scaling)
- **Monte Carlo** — Random-walk trajectory fan bands, probability of profit, and terminal value histogram
- **Backtesting** — SMA crossover long-or-cash strategy with transaction costs vs Buy & Hold

### Portfolio & Risk
- **Portfolio** — SQLite-backed holdings tracker with allocation donut, P&L chart, and CSV export
- **Portfolio Intel** — HHI diversification score, concentration alerts, sector exposure, best/worst performers
- **Risk Analytics** — Market-value-weighted volatility, VaR (95%), CVaR (95%), Sharpe, Sortino, beta (auto-matched to NIFTY 50 or S&P 500), drawdown curve, and correlation matrix
- **Optimizer** — SLSQP Max-Sharpe & Min-Volatility portfolios with efficient frontier scatter plot (India & US stocks)
- **Watchlist** — Saved stock tracker with formatted currency prices and 5-day changes
- **Price Alerts** — Threshold triggers with enable/disable/delete controls
- **Email Alerts** — On-demand SMTP delivery using `.streamlit/secrets.toml` or environment variables

### System
- **Reports & PDF** — Holdout prediction table, CSV downloads, and persistent StockVision AI 8.0 PDF report generator
- **Admin** — Registered users and full activity count (first registered account is admin)

## Project Structure

```text
app.py                         # Main Streamlit entry point (auth + st.navigation shell)
stock_prediction.py            # Standalone CLI Random Forest script
requirements.txt               # Core dependencies
requirements_deep_learning.txt # Optional TensorFlow dependency
stockvision_final.db           # Active SQLite database (auto-created if missing)
core/
  config.py                    # App constants, stock universes, sectors, currency helpers
  styles.py                    # Unified dark glass CSS theme & Plotly styling
  db.py                        # SQLite persistence layer (WAL mode, proper connection closing)
  data.py                      # Cached yfinance downloaders, news RSS fallback, portfolio pricing
  analytics.py                 # Indicators, leak-free ML/DL, risk, optimizer, simulation, PDF, email
  context.py                   # On-demand per-page active ticker loader
views/                         # 20 focused Streamlit page modules
```

## Quick Start

```bash
python -m pip install -r requirements.txt
# Optional for LSTM/GRU Deep Learning page:
python -m pip install -r requirements_deep_learning.txt

python -m streamlit run app.py
```

Standalone CLI script:

```bash
python stock_prediction.py RELIANCE.NS
```

## Disclaimer

This application is strictly for educational and analytical purposes. It does not constitute financial advice, and AI/statistical forecasts do not guarantee future market outcomes.
