"""Technical indicators, ML/DL models, risk, optimization, simulation, backtesting, PDF & email."""

import io
import os
import re
import smtplib
from datetime import datetime
from email.message import EmailMessage

import numpy as np
import pandas as pd
import streamlit as st
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from scipy.optimize import minimize
from sklearn.base import clone
from sklearn.ensemble import (
    ExtraTreesRegressor,
    HistGradientBoostingRegressor,
    RandomForestRegressor,
)
from sklearn.inspection import permutation_importance
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

from core.config import APP_TITLE, FEATURES, IST, money

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


# ------------------------------------------------------------------
# Technical indicators
# ------------------------------------------------------------------

def indicators(df: pd.DataFrame) -> pd.DataFrame:
    """Compute technical indicators and next-day target close."""
    d = df.copy()
    c = d["Close"]
    d["Return"] = c.pct_change()
    d["SMA5"] = c.rolling(5).mean()
    d["SMA10"] = c.rolling(10).mean()
    d["SMA20"] = c.rolling(20).mean()
    d["SMA50"] = c.rolling(50).mean()

    d["EMA12"] = c.ewm(span=12, adjust=False).mean()
    d["EMA26"] = c.ewm(span=26, adjust=False).mean()
    d["MACD"] = d["EMA12"] - d["EMA26"]
    d["MACD_Signal"] = d["MACD"].ewm(span=9, adjust=False).mean()

    std20 = c.rolling(20).std()
    d["BB_Upper"] = d["SMA20"] + 2 * std20
    d["BB_Lower"] = d["SMA20"] - 2 * std20

    delta = c.diff()
    gain = delta.clip(lower=0).rolling(14).mean()
    loss = -delta.clip(upper=0).rolling(14).mean()
    rs = gain / loss.replace(0, np.nan)
    d["RSI"] = 100 - (100 / (1 + rs))
    d.loc[(loss == 0) & (gain > 0), "RSI"] = 100
    d.loc[(gain == 0) & (loss > 0), "RSI"] = 0
    d.loc[(gain == 0) & (loss == 0), "RSI"] = 50

    d["Volatility"] = d["Return"].rolling(20).std()
    d["Target"] = c.shift(-1)
    return d.replace([np.inf, -np.inf], np.nan)


# ------------------------------------------------------------------
# Cached, leak-free ML pipeline
# ------------------------------------------------------------------

@st.cache_resource(show_spinner=False)
def _fit_ml_bundle(symbol: str, period: str, last_date_key: str, data_len: int, _data: pd.DataFrame) -> dict:
    """Train 3 regressors on time-ordered splits using clone() to prevent leakage."""
    clean = _data.dropna(subset=FEATURES + ["Target"])
    if len(clean) < 150:
        raise ValueError("Not enough historical data (minimum 150 clean trading days required).")

    X = clean[FEATURES]
    y = clean["Target"]
    n = len(X)
    train_end = int(n * 0.70)
    val_end = int(n * 0.85)
    if n - val_end < 20:
        raise ValueError("Insufficient holdout test data.")

    candidates = {
        "Random Forest": RandomForestRegressor(
            n_estimators=120,
            max_depth=12,
            min_samples_leaf=2,
            random_state=42,
            n_jobs=-1,
        ),
        "Extra Trees": ExtraTreesRegressor(
            n_estimators=120,
            max_depth=12,
            min_samples_leaf=2,
            random_state=42,
            n_jobs=-1,
        ),
        "Gradient Boosting": HistGradientBoostingRegressor(
            max_iter=120,
            learning_rate=0.05,
            random_state=42,
        ),
    }

    val_scores = {}
    for name, est in candidates.items():
        val_model = clone(est)
        val_model.fit(X.iloc[:train_end], y.iloc[:train_end])
        val_preds = val_model.predict(X.iloc[train_end:val_end])
        val_scores[name] = {
            "MAE": float(mean_absolute_error(y.iloc[train_end:val_end], val_preds)),
            "RMSE": float(np.sqrt(mean_squared_error(y.iloc[train_end:val_end], val_preds))),
            "R2": float(r2_score(y.iloc[train_end:val_end], val_preds)),
        }

    best_name = min(val_scores, key=lambda k: val_scores[k]["MAE"])

    # Fit an isolated evaluation model strictly on train+val (NEVER touches X_test)
    eval_model = clone(candidates[best_name])
    eval_model.fit(X.iloc[:val_end], y.iloc[:val_end])

    X_test = X.iloc[val_end:]
    y_test = y.iloc[val_end:]
    predictions = eval_model.predict(X_test)
    baseline = X_test["Close"].values

    metrics = {
        "MAE": float(mean_absolute_error(y_test, predictions)),
        "RMSE": float(np.sqrt(mean_squared_error(y_test, predictions))),
        "R2": float(r2_score(y_test, predictions)),
        "Baseline MAE": float(mean_absolute_error(y_test, baseline)),
        "MAPE %": float(np.mean(np.abs((y_test.values - predictions) / np.where(y_test.values == 0, np.nan, y_test.values))) * 100),
    }

    # Compute leak-free permutation importance on the isolated eval_model
    perm = permutation_importance(
        eval_model,
        X_test,
        y_test,
        n_repeats=5,
        random_state=42,
        scoring="neg_mean_absolute_error",
    )
    importance_df = pd.DataFrame(
        {"Feature": FEATURES, "Importance": perm.importances_mean}
    ).sort_values("Importance", ascending=True)

    # Fit a separate final model on all available rows for next-day inference
    final_model = clone(candidates[best_name])
    final_model.fit(X, y)

    return {
        "model": final_model,
        "evaluation_model": eval_model,
        "name": best_name,
        "metrics": metrics,
        "val_scores": val_scores,
        "importance": importance_df,
        "X_test": X_test,
        "y_test": y_test,
        "predictions": predictions,
    }


def train_ai(symbol: str, period: str, data: pd.DataFrame) -> dict:
    """Cached wrapper keyed on symbol, period, latest date, and length."""
    last_date_key = str(data.index[-1]) if not data.empty else "empty"
    return _fit_ml_bundle(symbol, period, last_date_key, len(data), data)


# ------------------------------------------------------------------
# Optional Deep Learning (LSTM / GRU) with leak-free scaling
# ------------------------------------------------------------------

def deep_learning_forecast(
    close_series: pd.Series,
    model_kind: str = "LSTM",
    horizon: int = 7,
    epochs: int = 12,
) -> dict:
    """Train LSTM/GRU sequence model with scaler fit strictly on training data."""
    try:
        from sklearn.preprocessing import MinMaxScaler
        from tensorflow.keras.callbacks import EarlyStopping
        from tensorflow.keras.layers import GRU, LSTM, Dense, Dropout, Input
        from tensorflow.keras.models import Sequential
    except Exception as exc:
        raise RuntimeError(
            "TensorFlow is not installed. Run: python -m pip install -r requirements_deep_learning.txt"
        ) from exc

    values = pd.Series(close_series).astype(float).dropna().values.reshape(-1, 1)
    if len(values) < 180:
        raise ValueError("At least 180 daily closing-price observations are required.")

    window = 30
    total_seqs = len(values) - window
    split_seq = int(total_seqs * 0.85)
    split_raw = split_seq + window
    if split_seq < 100 or total_seqs - split_seq < 15:
        raise ValueError("Not enough data for a reliable time-ordered holdout.")

    # Fit scaler ONLY on training slice (prevents look-ahead leakage)
    scaler = MinMaxScaler()
    scaler.fit(values[:split_raw])
    scaled = scaler.transform(values)

    X, y = [], []
    for i in range(window, len(scaled)):
        X.append(scaled[i - window : i, 0])
        y.append(scaled[i, 0])
    X = np.asarray(X, dtype=np.float32).reshape(-1, window, 1)
    y = np.asarray(y, dtype=np.float32)

    X_train, X_test = X[:split_seq], X[split_seq:]
    y_train, y_test = y[:split_seq], y[split_seq:]

    model = Sequential()
    model.add(Input(shape=(window, 1)))
    if model_kind == "GRU":
        model.add(GRU(48, return_sequences=True))
        model.add(Dropout(0.15))
        model.add(GRU(24))
    else:
        model.add(LSTM(48, return_sequences=True))
        model.add(Dropout(0.15))
        model.add(LSTM(24))
    model.add(Dense(16, activation="relu"))
    model.add(Dense(1))

    model.compile(optimizer="adam", loss="mean_squared_error")
    stop = EarlyStopping(monitor="val_loss", patience=3, restore_best_weights=True)
    model.fit(
        X_train,
        y_train,
        validation_split=0.15,
        epochs=int(epochs),
        batch_size=32,
        callbacks=[stop],
        verbose=0,
    )

    test_pred = model.predict(X_test, verbose=0).reshape(-1, 1)
    actual = scaler.inverse_transform(y_test.reshape(-1, 1)).ravel()
    predicted = scaler.inverse_transform(test_pred).ravel()
    mae = float(mean_absolute_error(actual, predicted))
    rmse = float(np.sqrt(mean_squared_error(actual, predicted)))

    sequence = scaled[-window:].reshape(1, window, 1)
    future = []
    for _ in range(int(horizon)):
        next_scaled = float(model.predict(sequence, verbose=0)[0, 0])
        future.append(next_scaled)
        sequence = np.concatenate(
            [sequence[:, 1:, :], np.array(next_scaled, dtype=np.float32).reshape(1, 1, 1)],
            axis=1,
        )
    forecast = scaler.inverse_transform(np.asarray(future).reshape(-1, 1)).ravel()
    return {
        "mae": mae,
        "rmse": rmse,
        "actual": actual,
        "predicted": predicted,
        "forecast": forecast,
        "model": model_kind,
    }


# ------------------------------------------------------------------
# Risk, Optimization, Simulation, Backtesting
# ------------------------------------------------------------------

def calculate_sharpe(returns: pd.Series) -> float:
    returns = returns.dropna()
    if len(returns) < 2 or returns.std() == 0:
        return 0.0
    return float(np.sqrt(252) * returns.mean() / returns.std())


def max_drawdown_pct(equity_or_returns: pd.Series, is_returns: bool = False) -> float:
    if is_returns:
        equity = (1 + equity_or_returns.fillna(0)).cumprod()
    else:
        equity = equity_or_returns.dropna()
    if equity.empty:
        return 0.0
    dd = (equity / equity.cummax()) - 1
    return float(dd.min() * 100)


def risk_metrics(returns: pd.Series) -> dict | None:
    returns = returns.dropna()
    if len(returns) < 20:
        return None
    var95 = float(np.percentile(returns, 5))
    tail = returns[returns <= var95]
    cvar95 = float(tail.mean()) if not tail.empty else var95
    vol = float(returns.std() * np.sqrt(252))
    downside = returns[returns < 0]
    sortino = float(np.sqrt(252) * returns.mean() / downside.std()) if len(downside) > 2 and downside.std() > 0 else 0.0
    return {
        "Annualized Volatility": vol * 100,
        "Daily VaR 95%": var95 * 100,
        "Daily CVaR 95%": cvar95 * 100,
        "Sharpe Ratio": calculate_sharpe(returns),
        "Sortino Ratio": sortino,
        "Max Drawdown %": max_drawdown_pct(returns, is_returns=True),
    }


def optimize_portfolio(price_data: pd.DataFrame) -> dict:
    """Compute Max-Sharpe, Min-Volatility portfolios, and random frontier cloud."""
    returns = price_data.pct_change().dropna()
    if returns.shape[0] < 30 or returns.shape[1] < 2:
        raise ValueError("At least two stocks and 30 overlapping observations are required.")

    n = len(returns.columns)
    mean = returns.mean().values * 252
    cov = returns.cov().values * 252

    def port_stats(w: np.ndarray) -> tuple[float, float, float]:
        ret = float(w @ mean)
        var = float(w @ cov @ w)
        vol = float(np.sqrt(max(var, 0.0)))
        sharpe = ret / vol if vol > 1e-12 else 0.0
        return ret, vol, sharpe

    constraints = [{"type": "eq", "fun": lambda w: np.sum(w) - 1}]
    bounds = [(0.0, 1.0)] * n
    initial = np.ones(n) / n

    res_sharpe = minimize(
        lambda w: -port_stats(w)[2],
        initial,
        method="SLSQP",
        bounds=bounds,
        constraints=constraints,
    )
    if not res_sharpe.success:
        raise ValueError("Max-Sharpe optimization did not converge.")

    res_minvol = minimize(
        lambda w: port_stats(w)[1],
        initial,
        method="SLSQP",
        bounds=bounds,
        constraints=constraints,
    )
    minvol_w = res_minvol.x if res_minvol.success else initial

    # Random cloud for efficient frontier visualization
    rng = np.random.default_rng(42)
    rand_w = rng.dirichlet(np.ones(n), size=400)
    cloud_ret, cloud_vol, cloud_sharpe = [], [], []
    for w in rand_w:
        r, v, s = port_stats(w)
        cloud_ret.append(r * 100)
        cloud_vol.append(v * 100)
        cloud_sharpe.append(s)

    ms_ret, ms_vol, ms_sharpe = port_stats(res_sharpe.x)
    mv_ret, mv_vol, mv_sharpe = port_stats(minvol_w)

    return {
        "weights": pd.DataFrame(
            {
                "Stock": returns.columns,
                "Max Sharpe %": res_sharpe.x * 100,
                "Min Volatility %": minvol_w * 100,
            }
        ),
        "max_sharpe_stats": {"Return %": ms_ret * 100, "Volatility %": ms_vol * 100, "Sharpe": ms_sharpe},
        "min_vol_stats": {"Return %": mv_ret * 100, "Volatility %": mv_vol * 100, "Sharpe": mv_sharpe},
        "frontier": pd.DataFrame(
            {"Volatility %": cloud_vol, "Return %": cloud_ret, "Sharpe": cloud_sharpe}
        ),
    }


def monte_carlo(df: pd.DataFrame, investment: float, days: int, simulations: int) -> np.ndarray:
    """Run geometric random-walk Monte Carlo simulation using historical returns."""
    returns = df["Close"].pct_change().dropna()
    mu = float(returns.mean())
    sigma = float(returns.std())
    if len(returns) < 20 or sigma <= 0:
        raise ValueError("Insufficient return history for simulation.")
    rng = np.random.default_rng(42)
    shocks = rng.normal(mu, sigma, size=(int(days), int(simulations)))
    return float(investment) * np.cumprod(1 + shocks, axis=0)


def backtest(df: pd.DataFrame, capital: float, fast: int, slow: int, cost: float) -> pd.DataFrame:
    """Run SMA crossover strategy vs Buy & Hold."""
    close = df["Close"]
    fast_sma = close.rolling(int(fast)).mean()
    slow_sma = close.rolling(int(slow)).mean()
    signal = (fast_sma > slow_sma).astype(float)
    position = signal.shift(1).fillna(0)
    returns = close.pct_change().fillna(0)
    turnover = position.diff().abs().fillna(position.abs())
    strategy = position * returns - turnover * float(cost)
    return pd.DataFrame(
        {
            "Close": close,
            "Fast_SMA": fast_sma,
            "Slow_SMA": slow_sma,
            "Position": position,
            "Turnover": turnover,
            "Strategy": float(capital) * (1 + strategy).cumprod(),
            "Buy Hold": float(capital) * (1 + returns).cumprod(),
            "Returns": strategy,
            "BH_Returns": returns,
        }
    )


def screen_stock(df: pd.DataFrame, symbol: str) -> dict | None:
    """Score a stock 0–5 using trend, momentum, and volume heuristics."""
    if df is None or len(df) < 60:
        return None
    d = indicators(df).dropna(subset=["SMA20", "SMA5", "MACD", "RSI", "Volume"])
    if d.empty:
        return None
    r = d.iloc[-1]
    avg_vol = float(d["Volume"].rolling(20).mean().iloc[-1])
    score = (
        int(r["Close"] > r["SMA20"])
        + int(r["SMA5"] > r["SMA20"])
        + int(r["MACD"] > 0)
        + int(40 <= r["RSI"] <= 65)
        + int(r["Volume"] > avg_vol)
    )
    ret_1m = ((float(d["Close"].iloc[-1]) / float(d["Close"].iloc[-21])) - 1) * 100 if len(d) >= 21 else 0.0
    return {
        "Stock": symbol,
        "Price": float(r["Close"]),
        "1M Return %": round(ret_1m, 2),
        "RSI": round(float(r["RSI"]), 2),
        "MACD": round(float(r["MACD"]), 3),
        "Score": int(score),
        "Signal": "Bullish" if score >= 4 else "Neutral" if score >= 2 else "Bearish",
    }


def portfolio_intelligence(portfolio: pd.DataFrame) -> dict | None:
    """Compute diversification (1 - HHI), concentration, and top/bottom stats."""
    if portfolio.empty:
        return None
    total = float(portfolio["Current Value"].sum())
    if total <= 0:
        return None
    weights = portfolio["Current Value"] / total
    hhi = float((weights ** 2).sum())
    diversification = max(0.0, min(100.0, (1 - hhi) * 100))
    gain = float(portfolio["Profit/Loss"].sum())
    invested = float(portfolio["Investment"].sum())
    return {
        "Diversification Score": diversification,
        "HHI": hhi * 10_000,
        "Largest Holding %": float(weights.max() * 100),
        "Total Return %": (gain / invested * 100) if invested else 0.0,
        "Holdings": len(portfolio),
        "Top Stock": str(portfolio.loc[portfolio["Current Value"].idxmax(), "Stock"]),
        "Best Performer": str(portfolio.loc[portfolio["Return %"].idxmax(), "Stock"]),
        "Worst Performer": str(portfolio.loc[portfolio["Return %"].idxmin(), "Stock"]),
    }


# ------------------------------------------------------------------
# PDF Report & Email Alerts
# ------------------------------------------------------------------

def generate_pdf(
    symbol: str,
    currency: str,
    price: float,
    next_price: float,
    ai: dict,
    latest_row: pd.Series,
) -> bytes:
    """Generate a StockVision AI 8.0 PDF financial analysis report."""
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4)
    styles = getSampleStyleSheet()
    m = ai["metrics"]

    delta_pct = ((next_price / price) - 1) * 100 if price else 0.0
    story = [
        Paragraph(APP_TITLE.upper(), styles["Title"]),
        Spacer(1, 8),
        Paragraph("Financial Analysis & AI Forecast Report", styles["Heading2"]),
        Spacer(1, 12),
        Paragraph(f"<b>Symbol:</b> {symbol} ({currency})", styles["Normal"]),
        Paragraph(f"<b>Generated:</b> {datetime.now(IST).strftime('%d-%m-%Y %I:%M %p IST')}", styles["Normal"]),
        Spacer(1, 18),
        Paragraph("Model Evaluation & Price Estimate", styles["Heading3"]),
        Spacer(1, 6),
    ]

    summary_table = Table(
        [
            ["Metric", "Value"],
            ["Latest Close", money(price, currency).replace("₹", "INR ")],
            ["Estimated Next Close", f"{money(next_price, currency).replace('₹', 'INR ')} ({delta_pct:+.2f}%)"],
            ["Selected AI Model", ai["name"]],
            ["MAE", f"{m['MAE']:.4f}"],
            ["RMSE", f"{m['RMSE']:.4f}"],
            ["R2 Score", f"{m['R2']:.4f}"],
            ["MAPE %", f"{m['MAPE %']:.2f}%"],
            ["Naive Baseline MAE", f"{m['Baseline MAE']:.4f}"],
        ],
        colWidths=[220, 220],
    )
    summary_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0f766e")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#94a3b8")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f1f5f9")]),
                ("PADDING", (0, 0), (-1, -1), 8),
            ]
        )
    )
    story.append(summary_table)
    story.append(Spacer(1, 18))

    story.append(Paragraph("Latest Technical Indicators", styles["Heading3"]))
    story.append(Spacer(1, 6))
    ind_table = Table(
        [
            ["Indicator", "Value"],
            ["RSI (14)", f"{float(latest_row['RSI']):.2f}"],
            ["MACD (12,26)", f"{float(latest_row['MACD']):.4f}"],
            ["SMA 20", f"{float(latest_row['SMA20']):.2f}"],
            ["EMA 12", f"{float(latest_row['EMA12']):.2f}"],
            ["Volatility (20D)", f"{float(latest_row['Volatility']) * 100:.2f}%"],
        ],
        colWidths=[220, 220],
    )
    ind_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e3a5f")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#94a3b8")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f1f5f9")]),
                ("PADDING", (0, 0), (-1, -1), 8),
            ]
        )
    )
    story.append(ind_table)
    story.append(Spacer(1, 22))
    story.append(
        Paragraph(
            "Disclaimer: This report is generated for educational purposes only. "
            "It does not constitute financial advice or a guarantee of future market performance.",
            styles["Italic"],
        )
    )
    doc.build(story)
    buffer.seek(0)
    return buffer.getvalue()


def send_price_alert_email(recipient: str, subject: str, body: str) -> tuple[bool, str]:
    """Send an email alert using SMTP settings from Streamlit secrets or env vars."""
    recipient = recipient.strip()
    if not _EMAIL_RE.match(recipient):
        return False, "Enter a valid recipient email address."

    try:
        cfg = st.secrets.get("email", {}) if hasattr(st, "secrets") else {}
    except Exception:
        cfg = {}

    host = cfg.get("smtp_host", os.getenv("SMTP_HOST", ""))
    port = int(cfg.get("smtp_port", os.getenv("SMTP_PORT", "587")))
    sender = cfg.get("sender", os.getenv("SMTP_SENDER", ""))
    password = cfg.get("password", os.getenv("SMTP_PASSWORD", ""))

    if not all([host, sender, password]):
        return False, "Configure smtp_host, sender, and password in .streamlit/secrets.toml first."

    msg = EmailMessage()
    msg["From"] = sender
    msg["To"] = recipient
    msg["Subject"] = subject
    msg.set_content(body)
    try:
        with smtplib.SMTP(host, port, timeout=20) as server:
            server.starttls()
            server.login(sender, password)
            server.send_message(msg)
        return True, "Email sent successfully."
    except Exception as exc:
        return False, f"Email could not be sent: {exc}"
