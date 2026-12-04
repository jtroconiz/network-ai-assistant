"""Service Desk open incidents view (simulated mock data)."""

from datetime import datetime, timedelta, timezone

import streamlit as st

from components.branding import PAGE_ICON, render_sidebar_branding
from components.styles import apply_professional_styles
from incident_data import load_incidents, open_incidents_dataframe

st.set_page_config(page_title="Incidents - network-ai-lab", page_icon=PAGE_ICON, layout="wide")
apply_professional_styles()
st.title("Incidents")
st.markdown(
    '<div class="nal-card"><span class="nal-muted">'
    "Open <strong>Service Desk</strong> incidents (mock data). "
    "Priority, assigned group, engineer (ING), time open, last status and last update. "
    "Real ticketing integration — future phase."
    "</span></div>",
    unsafe_allow_html=True,
)

try:
    data = load_incidents()
except FileNotFoundError as e:
    st.error(str(e))
    st.stop()

df = open_incidents_dataframe(data)

# --- Metrics (before filters, full set) ---
p1_p2 = len(df[df["priority"].isin(["P1", "P2"])]) if not df.empty else 0
unassigned = len(df[~df["_has_assignee"]]) if not df.empty else 0
now = datetime.now(timezone.utc)
updated_24h = 0
for inc in data.get("incidents", []):
    if inc.get("state") != "Open":
        continue
    lu = datetime.fromisoformat(inc["last_update"].replace("Z", "+00:00"))
    if lu.tzinfo is None:
        lu = lu.replace(tzinfo=timezone.utc)
    if (now - lu) <= timedelta(hours=24):
        updated_24h += 1

col1, col2, col3, col4 = st.columns(4)
col1.metric("Open incidents", len(df))
col2.metric("P1 / P2", p1_p2)
col3.metric("Unassigned (no ING)", unassigned)
col4.metric("Updated last 24h", updated_24h)

# --- Filters ---
f1, f2, f3 = st.columns(3)
with f1:
    pri_options = ["All"] + sorted(df["priority"].unique().tolist()) if not df.empty else ["All"]
    selected_pri = st.selectbox("Priority", pri_options, key="inc_priority")
with f2:
    grp_options = ["All"] + sorted(df["assigned_group"].unique().tolist()) if not df.empty else ["All"]
    selected_grp = st.selectbox("Assigned group", grp_options, key="inc_group")
with f3:
    assignee_filter = st.selectbox(
        "Assigned engineer (ING)",
        ["All", "With assignee", "Unassigned"],
        key="inc_assignee",
    )

df_filtered = df.copy()
if selected_pri != "All":
    df_filtered = df_filtered[df_filtered["priority"] == selected_pri]
if selected_grp != "All":
    df_filtered = df_filtered[df_filtered["assigned_group"] == selected_grp]
if assignee_filter == "With assignee":
    df_filtered = df_filtered[df_filtered["_has_assignee"]]
elif assignee_filter == "Unassigned":
    df_filtered = df_filtered[~df_filtered["_has_assignee"]]

# --- Table ---
st.header("Open incidents")


def color_priority(val: str) -> str:
    if val == "P1":
        return "background-color: #f8d7da; color: #11202f"
    if val == "P2":
        return "background-color: #fff3cd; color: #11202f"
    return ""


display_cols = ["id", "summary", "priority", "assigned_group", "assignee", "time_open", "last_status", "last_update"]

if df_filtered.empty:
    st.info("No incidents match the selected filters.")
else:
    st.dataframe(
        df_filtered[display_cols].style.map(color_priority, subset=["priority"]),
        use_container_width=True,
        hide_index=True,
    )

render_sidebar_branding()
