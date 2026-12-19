"""Admin dashboard showing user accounts and true activity totals."""

import streamlit as st

from core.db import get_admin_snapshot
from core.styles import render_page_header, render_section

user = st.session_state.user

render_page_header(
    "SYSTEM ADMINISTRATION",
    "⚙️ Application Administration",
    "Manage visibility into registered accounts and recent platform activity",
)

if user["role"] != "admin":
    st.info("Administrator access is restricted to the first registered account.")
    st.stop()

users_df, activity_df, total_activity = get_admin_snapshot()

c1, c2, c3 = st.columns(3)
c1.metric("Registered Users", len(users_df))
c2.metric("Total Activity Events", total_activity)
c3.metric("Showing Latest", len(activity_df))

render_section("User Accounts")
st.dataframe(users_df, width="stretch", hide_index=True)

render_section("Recent Activity Log")
st.dataframe(activity_df, width="stretch", hide_index=True)
st.caption("Local SQLite administration view — harden authentication and HTTPS before public deployment.")
