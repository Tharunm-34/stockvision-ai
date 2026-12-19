"""SMA crossover strategy backtesting lab with trade markers and side-by-side comparison."""

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from core.analytics import backtest, calculate_sharpe, max_drawdown_pct
from core.config import money
from core.context import load_ticker_bundle
from core.styles import apply_chart_theme, render_page_header, render_section

render_page_header(
    "STRATEGY VALIDATION",
    "🧪 Strategy Backtesting Lab",
    "Test an SMA crossover long-or-cash strategy with transaction costs against Buy & Hold",
)

bundle = load_ticker_bundle(with_ai=False)
if not bundle:
    st.stop()

symbol = bundle["symbol"]
currency = bundle["currency"]
df = bundle["df"]

c1, c2, c3, c4 = st.columns(4)
capital = c1.number_input(f"Initial Capital ({currency})", min_value=1000.0, value=100_000.0, step=10_000.0)
fast = c2.number_input("Fast SMA", min_value=2, max_value=100, value=10)
slow = c3.number_input("Slow SMA", min_value=3, max_value=250, value=30)
cost_bps = c4.slider("Tx Cost (bps)", 0, 100, 10)

if fast >= slow:
    st.warning("Fast SMA must be strictly smaller than Slow SMA.")
    st.stop()

bt = backtest(df, capital, int(fast), int(slow), cost_bps / 10_000)

strat_final = float(bt["Strategy"].iloc[-1])
bh_final = float(bt["Buy Hold"].iloc[-1])
strat_ret = ((strat_final / capital) - 1) * 100
bh_ret = ((bh_final / capital) - 1) * 100
strat_dd = max_drawdown_pct(bt["Strategy"])
bh_dd = max_drawdown_pct(bt["Buy Hold"])
strat_sharpe = calculate_sharpe(bt["Returns"])
bh_sharpe = calculate_sharpe(bt["BH_Returns"])
trades = int((bt["Turnover"] > 0).sum())

m1, m2, m3, m4 = st.columns(4)
m1.metric("Strategy Final Value", money(strat_final, currency), f"{strat_ret:+.1f}%")
m2.metric("Buy & Hold Value", money(bh_final, currency), f"{bh_ret:+.1f}%")
m3.metric("Strategy Sharpe", f"{strat_sharpe:.2f}", f"B&H {bh_sharpe:.2f}", delta_color="off")
m4.metric("Max Drawdown", f"{strat_dd:.2f}%", f"{trades} trades", delta_color="off")

fig = go.Figure()
fig.add_trace(go.Scatter(x=bt.index, y=bt["Strategy"], name=f"SMA {int(fast)}/{int(slow)} Strategy", line=dict(color="#14b8a6", width=2.2)))
fig.add_trace(go.Scatter(x=bt.index, y=bt["Buy Hold"], name="Buy & Hold", line=dict(color="#38bdf8", width=2, dash="dash")))
apply_chart_theme(fig, height=420, title=f"{symbol} — Equity Curve Comparison")
st.plotly_chart(fig, width="stretch")

render_section("Side-by-Side Metrics")
comp_df = pd.DataFrame(
    [
        {"Metric": "Final Value", "Strategy": money(strat_final, currency), "Buy & Hold": money(bh_final, currency)},
        {"Metric": "Total Return %", "Strategy": f"{strat_ret:+.2f}%", "Buy & Hold": f"{bh_ret:+.2f}%"},
        {"Metric": "Sharpe Ratio", "Strategy": f"{strat_sharpe:.2f}", "Buy & Hold": f"{bh_sharpe:.2f}"},
        {"Metric": "Max Drawdown %", "Strategy": f"{strat_dd:.2f}%", "Buy & Hold": f"{bh_dd:.2f}%"},
        {"Metric": "Total Rebalances / Trades", "Strategy": str(trades), "Buy & Hold": "1"},
    ]
)
st.dataframe(comp_df, width="stretch", hide_index=True)

st.download_button(
    "⬇️ Download Backtest CSV",
    data=bt.to_csv().encode("utf-8"),
    file_name=f"{symbol}_backtest_{int(fast)}_{int(slow)}.csv",
    mime="text/csv",
)
st.caption("Simplified daily close simulation. Slippage, dividends, taxes, and market impact are excluded.")
