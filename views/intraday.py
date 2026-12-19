"""Intraday candlestick, volume, and IST timestamp explorer."""

import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st

from core.config import currency_of, money
from core.context import get_active_ticker
from core.data import download_intraday
from core.styles import apply_chart_theme, render_page_header, render_section

ticker, _ = get_active_ticker()
currency = currency_of(ticker)

render_page_header(
    "INTRADAY INTELLIGENCE",
    f"⏱️ Intraday — {ticker}",
    "High-frequency candlestick bars displayed in Indian Standard Time (IST)",
    badge_label="TIMEZONE",
    badge_value="IST (UTC+5:30)",
    badge_sub="Yahoo Finance",
)

c1, c2, c3 = st.columns(3)
with c1:
    interval = st.selectbox("Interval", ["1m", "5m", "15m", "30m", "1h"], index=2)
period_map = {
    "1m": ["1d", "5d", "7d"],
    "5m": ["5d", "30d", "60d"],
    "15m": ["5d", "30d", "60d"],
    "30m": ["5d", "30d", "60d"],
    "1h": ["30d", "90d", "365d", "730d"],
}
with c2:
    intraday_period = st.selectbox("Period", period_map[interval])
with c3:
    show_vwap = st.checkbox("Show Session VWAP", value=True)

with st.spinner(f"Loading {interval} intraday data for {ticker}..."):
    intra = download_intraday(ticker, intraday_period, interval)

if intra.empty:
    st.warning(f"Intraday data is unavailable for `{ticker}` at `{interval}` / `{intraday_period}`.")
    st.stop()

last_bar = intra.iloc[-1]
first_open = float(intra["Open"].iloc[0])
period_chg = ((float(last_bar["Close"]) / first_open) - 1) * 100 if first_open else 0.0

m1, m2, m3, m4 = st.columns(4)
m1.metric("Latest Price", money(float(last_bar["Close"]), currency), f"{period_chg:+.2f}%")
m2.metric("Period High", money(float(intra["High"].max()), currency))
m3.metric("Period Low", money(float(intra["Low"].min()), currency))
m4.metric("Total Volume", f"{float(intra['Volume'].sum()):,.0f}")

st.success("Latest downloaded observation: **" + intra.index[-1].strftime("%d %B %Y | %I:%M:%S %p IST") + "**")

fig = make_subplots(rows=2, cols=1, shared_xaxes=True, vertical_spacing=0.05, row_heights=[0.74, 0.26])
fig.add_trace(
    go.Candlestick(
        x=intra.index,
        open=intra["Open"],
        high=intra["High"],
        low=intra["Low"],
        close=intra["Close"],
        name="Price",
        increasing_line_color="#22c55e",
        decreasing_line_color="#ef4444",
    ),
    row=1,
    col=1,
)
if show_vwap and intra["Volume"].sum() > 0:
    typical = (intra["High"] + intra["Low"] + intra["Close"]) / 3
    cum_vol = intra["Volume"].cumsum().replace(0, float("nan"))
    vwap = (typical * intra["Volume"]).cumsum() / cum_vol
    fig.add_trace(go.Scatter(x=intra.index, y=vwap, name="VWAP", line=dict(color="#fbbf24", width=1.6)), row=1, col=1)

vol_colors = ["#22c55e" if c >= o else "#ef4444" for c, o in zip(intra["Close"], intra["Open"])]
fig.add_trace(go.Bar(x=intra.index, y=intra["Volume"], name="Volume", marker_color=vol_colors, opacity=0.7), row=2, col=1)
fig.update_layout(xaxis_rangeslider_visible=False)
apply_chart_theme(fig, height=520, title=f"{ticker} Intraday ({interval}, {intraday_period})", xaxis_title="Trading Time (IST)")
st.plotly_chart(fig, width="stretch")

render_section("Recent Bars")
display = intra.copy()
display.index = display.index.strftime("%Y-%m-%d %I:%M:%S %p IST")
display.index.name = "Date & Time (IST)"
st.dataframe(display.tail(100), width="stretch")
st.download_button(
    "⬇️ Download Intraday CSV",
    data=display.to_csv().encode("utf-8"),
    file_name=f"{ticker}_intraday_{interval}.csv",
    mime="text/csv",
)
st.caption("Intraday availability is limited by Yahoo Finance and is not guaranteed to be exchange real-time.")
