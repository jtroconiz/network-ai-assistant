"""Azure cloud inventory view (simulated mock data)."""

import streamlit as st

from cloud_data import load_cloud_inventory, nics_dataframe, nsgs_dataframe, vms_dataframe
from components.branding import PAGE_ICON, render_sidebar_branding
from components.styles import apply_professional_styles

st.set_page_config(page_title="Cloud - network-ai-lab", page_icon=PAGE_ICON, layout="wide")
apply_professional_styles()
st.title("Cloud")
st.markdown(
    '<div class="nal-card"><span class="nal-muted">'
    "Simulated <strong>Azure</strong> inventory (mock data). "
    "Shows VMs, NICs, and NSGs (Network Security Groups) with power state. "
    "Real Azure API integration — future phase."
    "</span></div>",
    unsafe_allow_html=True,
)

try:
    inv = load_cloud_inventory()
except FileNotFoundError as e:
    st.error(str(e))
    st.stop()

meta = inv.get("meta", {})
st.caption(
    f"Provider: {meta.get('provider', 'azure').upper()} · "
    f"Subscription: {meta.get('subscription', '—')} · "
    f"Default region: {meta.get('region_default', '—')}"
)

df_vms = vms_dataframe(inv)
df_nics = nics_dataframe(inv)
df_nsgs = nsgs_dataframe(inv)

# --- Filters ---
filter_col1, filter_col2 = st.columns(2)
with filter_col1:
    rg_options = ["All"] + sorted(df_vms["resource_group"].unique().tolist())
    selected_rg = st.selectbox("Resource group", rg_options, key="cloud_rg_filter")
with filter_col2:
    ps_options = ["All"] + sorted(df_vms["power_state"].unique().tolist())
    selected_ps = st.selectbox("Power state", ps_options, key="cloud_ps_filter")

if selected_rg != "All":
    df_vms = df_vms[df_vms["resource_group"] == selected_rg]
    vm_names = df_vms["name"].tolist()
    df_nics = df_nics[df_nics["vm_name"].isin(vm_names)]
    df_nsgs = df_nsgs[df_nsgs["resource_group"] == selected_rg]

if selected_ps != "All":
    df_vms = df_vms[df_vms["power_state"] == selected_ps]
    vm_names = df_vms["name"].tolist()
    df_nics = df_nics[df_nics["vm_name"].isin(vm_names)]

# --- Metrics ---
running = len(df_vms[df_vms["power_state"] == "Running"])
stopped = len(df_vms[df_vms["power_state"].isin(["Stopped", "Deallocated"])])
col1, col2, col3, col4 = st.columns(4)
col1.metric("Total VMs", len(df_vms))
col2.metric("Running", running)
col3.metric("Stopped / Deallocated", stopped, delta=f"-{stopped}" if stopped else "0", delta_color="inverse")
col4.metric("Total NICs", len(df_nics))

# --- VMs ---
st.header("Virtual Machines")


def color_power_state(val: str) -> str:
    if val == "Running":
        return "background-color: #d4edda; color: #11202f"
    if val in ("Stopped", "Deallocated"):
        return "background-color: #f8d7da; color: #11202f"
    return ""


if df_vms.empty:
    st.info("No VMs match the selected filters.")
else:
    st.dataframe(
        df_vms.style.map(color_power_state, subset=["power_state"]),
        use_container_width=True,
        hide_index=True,
    )

# --- NICs ---
st.header("Network Interfaces (NICs)")
if df_nics.empty:
    st.info("No NICs match the selected filters.")
else:
    st.dataframe(df_nics, use_container_width=True, hide_index=True)

# --- NSGs ---
st.header("Network Security Groups (NSG)")
st.caption("NSG = Network Security Group (Azure firewall rules attached to NICs or subnets).")
if df_nsgs.empty:
    st.info("No NSGs match the selected filters.")
else:
    st.dataframe(df_nsgs, use_container_width=True, hide_index=True)

render_sidebar_branding()
