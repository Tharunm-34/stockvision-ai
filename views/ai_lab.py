"""AI Prediction Laboratory: model comparison, actual vs predicted, residuals, and leak-free feature importance."""

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from core.config import money
from core.context import load_ticker_bundle
from core.styles import apply_chart_theme, render_page_header, render_section

render_page_header(
    "MACHINE LEARNING LAB",
    "🤖 AI Prediction Laboratory",
    "Chronological train/validation/test split across 3 ensemble regressors with leak-free explainability",
)

bundle = load_ticker_bundle(with_ai=True)
if not bundle:
    st.stop()

symbol = bundle["symbol"]
currency = bundle["currency"]
ai = bundle["ai"]
m = ai["metrics"]

c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Selected Model", ai["name"])
c2.metric("Test MAE", f"{m['MAE']:.2f}")
c3.metric("Test RMSE", f"{m['RMSE']:.2f}")
c4.metric("Test R²", f"{m['R2']:.4f}")
c5.metric("Baseline MAE", f"{m['Baseline MAE']:.2f}", f"MAPE {m['MAPE %']:.2f}%", delta_color="off")

if m["MAE"] < m["Baseline MAE"]:
    st.success(f"Next-day estimate: **{money(bundle['next_price'], currency)}**. Model beat the naive baseline on holdout MAE.")
else:
    st.warning(f"Next-day estimate: **{money(bundle['next_price'], currency)}**. Model did NOT beat the naive persistence baseline on holdout MAE.")

render_section("Holdout Actual vs Predicted Close")
fig = go.Figure()
fig.add_trace(go.Scatter(x=ai["y_test"].index, y=ai["y_test"].values, name="Actual Close", line=dict(color="#38bdf8", width=2)))
fig.add_trace(go.Scatter(x=ai["y_test"].index, y=ai["predictions"], name=f"Predicted ({ai['name']})", line=dict(color="#14b8a6", width=2, dash="dash")))
apply_chart_theme(fig, height=410, title=f"{symbol} — Holdout Test Predictions")
st.plotly_chart(fig, width="stretch")

left, right = st.columns(2)
with left:
    render_section("Validation Model Comparison")
    val_rows = [{"Model": k, **v} for k, v in ai["val_scores"].items()]
    val_df = pd.DataFrame(val_rows).sort_values("MAE")
    st.dataframe(val_df, width="stretch", hide_index=True)
    bar_fig = px.bar(
        val_df,
        x="Model",
        y="MAE",
        color="Model",
        text=val_df["MAE"].map(lambda v: f"{v:.2f}"),
    )
    bar_fig.update_traces(textposition="outside")
    apply_chart_theme(bar_fig, height=300, title="Validation MAE (Lower is Better)")
    st.plotly_chart(bar_fig, width="stretch")

with right:
    render_section("Prediction Error Residuals")
    residuals = ai["y_test"].values - ai["predictions"]
    res_fig = px.histogram(
        x=residuals,
        nbins=30,
        labels={"x": "Error (Actual − Predicted)"},
        color_discrete_sequence=["#f59e0b"],
    )
    apply_chart_theme(res_fig, height=300, title="Holdout Residual Distribution")
    st.plotly_chart(res_fig, width="stretch")
    st.caption(f"Mean error: {np.mean(residuals):+.2f} · Std dev: {np.std(residuals):.2f}")

render_section("Explainable AI — Leak-Free Permutation Importance")
imp_fig = px.bar(
    ai["importance"],
    x="Importance",
    y="Feature",
    orientation="h",
    color="Importance",
    color_continuous_scale="Tealgrn",
)
apply_chart_theme(imp_fig, height=380, title="Feature Importance on Isolated Holdout Model")
st.plotly_chart(imp_fig, width="stretch")
st.caption("Permutation importance is computed on the isolated evaluation model trained strictly before the test window (no data leakage).")
