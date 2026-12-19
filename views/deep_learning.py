"""Optional TensorFlow LSTM/GRU deep learning forecast lab."""

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from core.analytics import deep_learning_forecast
from core.config import money
from core.context import load_ticker_bundle
from core.styles import apply_chart_theme, render_page_header, render_section

render_page_header(
    "SEQUENCE DEEP LEARNING",
    "🧠 LSTM & GRU Laboratory",
    "Chronological sequence forecasting with training-only MinMax scaling (no look-ahead leakage)",
    badge_label="ENGINE",
    badge_value="KERAS 3 / TF",
    badge_sub="Optional module",
)

bundle = load_ticker_bundle(with_ai=False)
if not bundle:
    st.stop()

symbol = bundle["symbol"]
currency = bundle["currency"]
df = bundle["df"]

st.info("Deep learning sequence models train on historical closing prices using an 85/15 chronological split. Forecasts are experimental.")

c1, c2, c3 = st.columns(3)
kind = c1.selectbox("Architecture", ["LSTM", "GRU"])
horizon = c2.slider("Forecast Horizon (Trading Days)", 1, 30, 7)
epochs = c3.slider("Max Training Epochs", 5, 40, 12)

state_key = f"dl_result::{symbol}::{bundle['period']}::{kind}::{horizon}"
if st.button(f"Train {kind} Model for {symbol}", type="primary"):
    try:
        with st.spinner(f"Training {kind} on {symbol}... this may take 30–90 seconds."):
            res = deep_learning_forecast(df["Close"], kind, horizon, epochs)
        st.session_state["dl_active_key"] = state_key
        st.session_state[state_key] = res
    except (RuntimeError, ValueError) as exc:
        st.error(str(exc))

if state_key in st.session_state:
    result = st.session_state[state_key]
    m1, m2, m3 = st.columns(3)
    m1.metric("Holdout MAE", money(result["mae"], currency))
    m2.metric("Holdout RMSE", money(result["rmse"], currency))
    m3.metric("Model", f"{result['model']} ({len(result['forecast'])}d)")

    render_section("Holdout Validation — Actual vs Predicted")
    val_fig = go.Figure()
    val_fig.add_trace(go.Scatter(y=result["actual"], name="Actual Close", line=dict(color="#38bdf8", width=2)))
    val_fig.add_trace(go.Scatter(y=result["predicted"], name="Predicted Close", line=dict(color="#14b8a6", width=2, dash="dash")))
    apply_chart_theme(val_fig, height=340, title=f"{symbol} — {result['model']} Holdout Test Window")
    st.plotly_chart(val_fig, width="stretch")

    render_section("Iterative Future Forecast")
    dates = pd.bdate_range(start=df.index[-1] + pd.Timedelta(days=1), periods=len(result["forecast"]))
    forecast_df = pd.DataFrame({"Trading Date (approx.)": dates.strftime("%Y-%m-%d"), "Estimated Close": result["forecast"]})
    f_fig = go.Figure()
    recent = df["Close"].tail(60)
    f_fig.add_trace(go.Scatter(x=recent.index, y=recent.values, name="Recent Close", line=dict(color="#38bdf8", width=2)))
    f_fig.add_trace(go.Scatter(x=dates, y=result["forecast"], name=f"{result['model']} Forecast", line=dict(color="#f59e0b", width=2, dash="dot"), mode="lines+markers"))
    apply_chart_theme(f_fig, height=360, title=f"{symbol} — {horizon}-Day Iterative Forecast")
    st.plotly_chart(f_fig, width="stretch")

    st.dataframe(forecast_df, width="stretch", hide_index=True)
    st.download_button(
        "⬇️ Download Forecast CSV",
        data=forecast_df.to_csv(index=False).encode("utf-8"),
        file_name=f"{symbol}_{kind.lower()}_forecast.csv",
        mime="text/csv",
    )
    st.caption("Future dates are approximate business days excluding exchange holidays.")
