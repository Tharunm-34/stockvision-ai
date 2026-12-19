"""Personal portfolio CRUD with live pricing, allocation donut, and P&L chart."""

import plotly.express as px
import streamlit as st

from core.config import currency_of, money
from core.data import download_daily, portfolio_calculation
from core.db import delete_holding, log_activity, read_user_table, save_holding
from core.styles import apply_chart_theme, render_page_header, render_section

uid = st.session_state.user["id"]

render_page_header(
    "HOLDINGS TRACKER",
    "💼 Personal Portfolio Management",
    "Track live market value, unrealized P&L, and allocation across your equity holdings",
)

holdings = read_user_table("holdings", uid)

render_section("Add or Update Holding")
with st.form("holding_form"):
    c1, c2, c3 = st.columns(3)
    symbol = c1.text_input("Stock Symbol", "RELIANCE.NS").strip().upper()
    quantity = c2.number_input("Quantity", min_value=0.001, value=1.0, format="%.3f")
    purchase = c3.number_input("Avg Purchase Price", min_value=0.01, value=1000.0)
    submitted = st.form_submit_button("💾 Save Holding", type="primary")

    if submitted:
        if not symbol:
            st.error("Enter a valid stock symbol.")
        elif not holdings.empty and currency_of(symbol) != currency_of(holdings.iloc[0]["symbol"]):
            st.error("Mixed currencies are not supported in a single portfolio. Keep all holdings in INR or all in USD.")
        elif download_daily(symbol, "5d").empty:
            st.error(f"Could not validate `{symbol}` on Yahoo Finance.")
        else:
            save_holding(uid, symbol, quantity, purchase)
            log_activity(uid, f"Saved holding {symbol}")
            st.success(f"Saved **{symbol}** ({quantity:g} shares @ {money(purchase, currency_of(symbol))}).")
            st.rerun()

holdings = read_user_table("holdings", uid)
if holdings.empty:
    st.info("Your portfolio is currently empty. Add your first stock above.")
    st.stop()

with st.spinner("Pricing portfolio holdings..."):
    portfolio = portfolio_calculation(holdings)

if portfolio.empty:
    st.warning("Unable to retrieve market prices for your holdings right now.")
    st.stop()

curr = portfolio["Currency"].iloc[0]
investment = float(portfolio["Investment"].sum())
value = float(portfolio["Current Value"].sum())
profit = value - investment
ret_pct = (profit / investment * 100) if investment else 0.0

m1, m2, m3, m4 = st.columns(4)
m1.metric("Total Invested", money(investment, curr))
m2.metric("Current Value", money(value, curr))
m3.metric("Total Profit / Loss", money(profit, curr), f"{ret_pct:+.2f}%")
m4.metric("Holdings Count", len(portfolio))

left, right = st.columns(2)
with left:
    pie = px.pie(portfolio, names="Stock", values="Current Value", hole=0.52)
    apply_chart_theme(pie, height=340, title="Portfolio Allocation by Value")
    st.plotly_chart(pie, width="stretch")
with right:
    bar = px.bar(
        portfolio,
        x="Stock",
        y="Profit/Loss",
        color="Profit/Loss",
        color_continuous_scale="RdYlGn",
        color_continuous_midpoint=0,
    )
    apply_chart_theme(bar, height=340, title=f"Unrealized P&L ({curr})")
    st.plotly_chart(bar, width="stretch")

render_section("Holdings Detail")
st.dataframe(portfolio.drop(columns=["ID"]), width="stretch", hide_index=True)

d1, d2 = st.columns([2, 1])
selected_id = d1.selectbox(
    "Select holding to remove",
    portfolio["ID"].tolist(),
    format_func=lambda x: str(portfolio.loc[portfolio["ID"] == x, "Stock"].iloc[0]),
)
d2.write("")
d2.write("")
if d2.button("🗑️ Delete Holding", width="stretch"):
    sym_name = str(portfolio.loc[portfolio["ID"] == selected_id, "Stock"].iloc[0])
    delete_holding(uid, selected_id)
    log_activity(uid, f"Deleted holding {sym_name}")
    st.rerun()

st.download_button(
    "⬇️ Download Portfolio CSV",
    data=portfolio.drop(columns=["ID"]).to_csv(index=False).encode("utf-8"),
    file_name="stockvision_portfolio.csv",
    mime="text/csv",
)
