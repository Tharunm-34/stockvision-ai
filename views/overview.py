"""Overview dashboard page: executive KPIs, candlestick + BB + Volume, RSI & MACD."""

import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st

from core.config import money
from core.context import load_ticker_bundle
from core.styles import apply_chart_theme, render_page_header, render_section

render_page_header(
    "MARKET INTELLIGENCE PLATFORM",
    "📈 StockVision AI",
    "Real-time style technical analytics · Leak-free AI forecasting · Risk intelligence",
)

bundle = load_ticker_bundle(with_ai=True)
if not bundle:
    st.stop()

symbol = bundle["symbol"]
currency = bundle["currency"]
df = bundle["df"]
data = bundle["data"]
latest = bundle["latest"]
latest_price = bundle["latest_price"]
next_price = bundle["next_price"]
ai = bundle["ai"]

render_section(f"Executive Overview — {symbol}")
st.caption(f"Latest daily close observation: **{df.index[-1].strftime('%d %B %Y')}** · Period: **{bundle['period']}** ({len(df):,} trading days)")

c1, c2, c3, c4 = st.columns(4)
c1.metric("Latest Close", money(latest_price, currency), f"{bundle['day_change_pct']:+.2f}% (1D)")
c2.metric("Estimated Next Close", money(next_price, currency), f"{(next_price / latest_price - 1) * 100:+.2f}%")
c3.metric("Test MAE / MAPE", f"{ai['metrics']['MAE']:.2f}", f"MAPE {ai['metrics']['MAPE %']:.2f}%", delta_color="off")
c4.metric("Best AI Model", ai["name"], f"R² {ai['metrics']['R2']:.4f}", delta_color="off")

if ai["metrics"]["MAE"] < ai["metrics"]["Baseline MAE"]:
    st.success(f"**{ai['name']}** outperformed the naive persistence baseline on the holdout test set ({ai['metrics']['MAE']:.2f} vs {ai['metrics']['Baseline MAE']:.2f} MAE).")
else:
    st.warning(f"**{ai['name']}** did not beat the naive persistence baseline on the holdout test set ({ai['metrics']['MAE']:.2f} vs {ai['metrics']['Baseline MAE']:.2f} MAE). Treat next-day estimates cautiously.")

render_section("Price Action, Moving Averages & Volume")
overlay_col1, overlay_col2, overlay_col3 = st.columns(3)
show_bb = overlay_col1.checkbox("Show Bollinger Bands (20,2)", value=True)
show_sma50 = overlay_col2.checkbox("Show SMA 50", value=True)
lookback = overlay_col3.selectbox("Chart Window", ["3M", "6M", "1Y", "All"], index=2)

cut_map = {"3M": 63, "6M": 126, "1Y": 252, "All": len(df)}
n_bars = cut_map[lookback]
df_view = df.tail(n_bars)
data_view = data.loc[df_view.index]

fig = make_subplots(
    rows=2,
    cols=1,
    shared_xaxes=True,
    vertical_spacing=0.05,
    row_heights=[0.74, 0.26],
)
fig.add_trace(
    go.Candlestick(
        x=df_view.index,
        open=df_view["Open"],
        high=df_view["High"],
        low=df_view["Low"],
        close=df_view["Close"],
        name="Price",
        increasing_line_color="#22c55e",
        decreasing_line_color="#ef4444",
    ),
    row=1,
    col=1,
)
fig.add_trace(
    go.Scatter(x=data_view.index, y=data_view["SMA20"], name="SMA 20", line=dict(color="#fbbf24", width=1.6)),
    row=1,
    col=1,
)
if show_sma50:
    fig.add_trace(
        go.Scatter(x=data_view.index, y=data_view["SMA50"], name="SMA 50", line=dict(color="#38bdf8", width=1.6)),
        row=1,
        col=1,
    )
if show_bb:
    fig.add_trace(
        go.Scatter(x=data_view.index, y=data_view["BB_Upper"], name="BB Upper", line=dict(color="rgba(148,163,184,0.45)", dash="dot", width=1)),
        row=1,
        col=1,
    )
    fig.add_trace(
        go.Scatter(
            x=data_view.index,
            y=data_view["BB_Lower"],
            name="BB Lower",
            line=dict(color="rgba(148,163,184,0.45)", dash="dot", width=1),
            fill="tonexty",
            fillcolor="rgba(56,189,248,0.06)",
        ),
        row=1,
        col=1,
    )

vol_colors = ["#22c55e" if c >= o else "#ef4444" for c, o in zip(df_view["Close"], df_view["Open"])]
fig.add_trace(
    go.Bar(x=df_view.index, y=df_view["Volume"], name="Volume", marker_color=vol_colors, opacity=0.7),
    row=2,
    col=1,
)
fig.update_layout(xaxis_rangeslider_visible=False)
apply_chart_theme(fig, height=540, title=f"{symbol} — Candlestick & Volume ({lookback})")
st.plotly_chart(fig, width="stretch")

render_section("Technical Indicator Snapshot")
t1, t2, t3, t4, t5 = st.columns(5)
rsi_val = float(latest["RSI"])
rsi_state = "Overbought" if rsi_val >= 70 else "Oversold" if rsi_val <= 30 else "Neutral"
t1.metric("RSI (14)", f"{rsi_val:.1f}", rsi_state, delta_color="off")
t2.metric("MACD (12,26)", f"{float(latest['MACD']):.2f}", f"Signal {float(latest['MACD_Signal']):.2f}", delta_color="off")
t3.metric("SMA 20", money(float(latest["SMA20"]), currency))
t4.metric("EMA 12", money(float(latest["EMA12"]), currency))
t5.metric("20D Volatility", f"{float(latest['Volatility']) * 100:.2f}%", "Daily σ", delta_color="off")

osc_col1, osc_col2 = st.columns(2)
with osc_col1:
    rsi_fig = go.Figure()
    rsi_fig.add_trace(go.Scatter(x=data_view.index, y=data_view["RSI"], name="RSI (14)", line=dict(color="#a78bfa", width=1.8)))
    rsi_fig.add_hline(y=70, line_dash="dash", line_color="#ef4444", opacity=0.6)
    rsi_fig.add_hline(y=30, line_dash="dash", line_color="#22c55e", opacity=0.6)
    rsi_fig.update_yaxes(range=[0, 100])
    apply_chart_theme(rsi_fig, height=280, title="RSI (14)")
    st.plotly_chart(rsi_fig, width="stretch")

with osc_col2:
    macd_hist = data_view["MACD"] - data_view["MACD_Signal"]
    macd_fig = go.Figure()
    macd_fig.add_trace(go.Bar(x=data_view.index, y=macd_hist, name="Histogram", marker_color=["#22c55e" if v >= 0 else "#ef4444" for v in macd_hist.fillna(0)], opacity=0.6))
    macd_fig.add_trace(go.Scatter(x=data_view.index, y=data_view["MACD"], name="MACD", line=dict(color="#38bdf8", width=1.6)))
    macd_fig.add_trace(go.Scatter(x=data_view.index, y=data_view["MACD_Signal"], name="Signal", line=dict(color="#f59e0b", width=1.4)))
    apply_chart_theme(macd_fig, height=280, title="MACD (12, 26, 9)")
    st.plotly_chart(macd_fig, width="stretch")

st.caption("Educational analytics only — AI predictions are statistical estimates, not guaranteed market outcomes.")
