"""Shared per-page helpers for loading active ticker data and AI models on demand."""

import streamlit as st

from core.analytics import indicators, train_ai
from core.config import FEATURES, currency_of
from core.data import download_daily


def get_active_ticker() -> tuple[str, str]:
    """Return (symbol, period) from session state."""
    return (
        st.session_state.get("active_ticker", "RELIANCE.NS").strip().upper(),
        st.session_state.get("active_period", "5y"),
    )


def load_ticker_bundle(with_ai: bool = False):
    """Download active ticker daily data (and optionally cached AI bundle).

    Returns a dict or None if unavailable (after displaying a clear message).
    """
    symbol, period = get_active_ticker()
    if not symbol:
        st.error("Enter a valid stock symbol in the sidebar.")
        return None

    with st.spinner(f"Loading market data for {symbol}..."):
        df = download_daily(symbol, period)

    min_rows = 150 if with_ai else 20
    if df.empty or len(df) < min_rows:
        st.error(
            f"Unable to load enough history for `{symbol}` ({period}). "
            "Check the symbol spelling (e.g. `RELIANCE.NS`, `AAPL`) or your internet connection."
        )
        return None

    data = indicators(df)
    latest_valid = data.dropna(subset=FEATURES)
    if latest_valid.empty:
        st.error(f"Insufficient data to compute technical indicators for `{symbol}`.")
        return None

    latest_price = float(df["Close"].iloc[-1])
    prev_price = float(df["Close"].iloc[-2]) if len(df) > 1 else latest_price
    day_change_pct = ((latest_price / prev_price) - 1) * 100 if prev_price else 0.0

    bundle = {
        "symbol": symbol,
        "period": period,
        "currency": currency_of(symbol),
        "df": df,
        "data": data,
        "latest": latest_valid.iloc[-1],
        "latest_features": latest_valid[FEATURES].iloc[[-1]],
        "latest_price": latest_price,
        "day_change_pct": day_change_pct,
        "ai": None,
        "next_price": None,
    }

    if with_ai:
        try:
            with st.spinner(f"Training AI models for {symbol} (cached after first run)..."):
                ai = train_ai(symbol, period, data)
            bundle["ai"] = ai
            bundle["next_price"] = float(ai["model"].predict(bundle["latest_features"])[0])
        except ValueError as exc:
            st.error(str(exc))
            return None

    return bundle
