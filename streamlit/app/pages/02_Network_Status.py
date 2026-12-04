import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from components.branding import PAGE_ICON, render_sidebar_branding
from components.styles import apply_professional_styles
from mock_data import (
    generate_bgp_neighbors,
    generate_device_inventory,
    generate_eigrp_neighbors,
    generate_eigrp_topology,
    generate_firewall_sessions,
    generate_interface_metrics,
    generate_mpls_vpn_status,
    generate_ospf_neighbors,
    generate_syslog_events,
)
from profile_selector import sidebar_topology_profile

st.set_page_config(page_title="Network Status - network-ai-lab", page_icon=PAGE_ICON, layout="wide")
apply_professional_styles()
st.title("Network Status")

profile = sidebar_topology_profile()
st.caption(
    "Device inventory and routing tables come from the selected topology profile. "
    "Interface metrics, syslog, and firewall sessions are **simulated telemetry**."
)

# --- Device Inventory ---
st.header("Device Inventory")
df_devices = generate_device_inventory(profile)

col1, col2, col3, col4 = st.columns(4)
col1.metric("Total Devices", len(df_devices))
col2.metric("Active", len(df_devices[df_devices["status"] == "Active"]))
col3.metric("Vendors", df_devices["vendor"].nunique())
col4.metric("Sites", df_devices["site"].nunique())

tab_table, tab_chart = st.tabs(["Table", "Charts"])
with tab_table:
    st.dataframe(
        df_devices.style.apply(
            lambda row: ["background-color: #fff3cd; color: #11202f" if row["status"] == "Maintenance" else "" for _ in row],
            axis=1,
        ),
        use_container_width=True,
        hide_index=True,
    )
with tab_chart:
    c1, c2 = st.columns(2)
    with c1:
        fig = px.pie(df_devices, names="vendor", title="Devices by Vendor", hole=0.4)
        st.plotly_chart(fig, use_container_width=True)
    with c2:
        fig = px.pie(df_devices, names="role", title="Devices by Role", hole=0.4)
        st.plotly_chart(fig, use_container_width=True)

# --- BGP Neighbors ---
st.header("BGP Neighbors")
df_bgp = generate_bgp_neighbors(profile)

established = len(df_bgp[df_bgp["state"] == "Established"])
down = len(df_bgp[df_bgp["state"] != "Established"])
col1, col2, col3 = st.columns(3)
col1.metric("Total Peers", len(df_bgp))
col2.metric("Established", established)
col3.metric("Down / Not Established", down, delta=f"-{down}" if down > 0 else "0", delta_color="inverse")


def color_bgp_state(val):
    if val == "Established":
        return "background-color: #d4edda; color: #11202f"
    if val in ("Idle", "Active"):
        return "background-color: #f8d7da; color: #11202f"
    return ""


st.dataframe(
    df_bgp.style.map(color_bgp_state, subset=["state"]),
    use_container_width=True,
    hide_index=True,
)

# --- MPLS VPN Status ---
st.header("MPLS VPN Status")
df_mpls = generate_mpls_vpn_status(profile)


def color_mpls_status(val):
    if val == "Up":
        return "background-color: #d4edda; color: #11202f"
    if val == "Down":
        return "background-color: #f8d7da; color: #11202f"
    return ""


st.dataframe(
    df_mpls.style.map(color_mpls_status, subset=["status"]),
    use_container_width=True,
    hide_index=True,
)

# --- EIGRP Neighbors ---
st.header("EIGRP Neighbors")
df_eigrp = generate_eigrp_neighbors(profile)

eigrp_up = len(df_eigrp[df_eigrp["state"] == "Up"])
eigrp_down = len(df_eigrp[df_eigrp["state"] == "Down"])
col1, col2, col3, col4 = st.columns(4)
col1.metric("Total Neighbors", len(df_eigrp))
col2.metric("Up", eigrp_up)
col3.metric("Down", eigrp_down, delta=f"-{eigrp_down}" if eigrp_down > 0 else "0", delta_color="inverse")
eigrp_as = int(df_eigrp["as_number"].iloc[0]) if not df_eigrp.empty else "—"
col4.metric("AS Number", eigrp_as)

if df_eigrp.empty:
    st.caption("No EIGRP neighbors in this topology profile (lab uses BGP only).")


def color_eigrp_state(val):
    if val == "Up":
        return "background-color: #d4edda; color: #11202f"
    if val == "Down":
        return "background-color: #f8d7da; color: #11202f"
    return ""


st.dataframe(
    df_eigrp.style.map(color_eigrp_state, subset=["state"]),
    use_container_width=True,
    hide_index=True,
)

st.subheader("EIGRP Health Indicators")
if df_eigrp.empty:
    st.info("EIGRP health charts are not shown — no EIGRP data for the selected profile.")
else:
    c1, c2 = st.columns(2)
    with c1:
        fig = px.bar(
            df_eigrp[df_eigrp["state"] == "Up"].sort_values("srtt_ms", ascending=False),
            x="srtt_ms",
            y=df_eigrp[df_eigrp["state"] == "Up"].apply(lambda r: f"{r['device']} → {r['neighbor']}", axis=1),
            orientation="h",
            title="SRTT per Neighbor (ms) - Lower is Better",
            color="srtt_ms",
            color_continuous_scale=["green", "yellow", "red"],
        )
        fig.update_layout(height=350, yaxis_title="")
        st.plotly_chart(fig, use_container_width=True)
    with c2:
        fig = px.bar(
            df_eigrp.sort_values("queue_count", ascending=False),
            x="queue_count",
            y=df_eigrp.apply(lambda r: f"{r['device']} → {r['neighbor']}", axis=1),
            orientation="h",
            title="Queue Count per Neighbor - Should be 0",
            color="queue_count",
            color_continuous_scale=["green", "orange", "red"],
        )
        fig.update_layout(height=350, yaxis_title="")
        st.plotly_chart(fig, use_container_width=True)

st.subheader("EIGRP Topology Table")
df_eigrp_topo = generate_eigrp_topology(profile)


def color_eigrp_route_state(val):
    if val == "Passive":
        return "background-color: #d4edda; color: #11202f"
    if val == "Active":
        return "background-color: #fff3cd; color: #11202f"
    return ""


st.dataframe(
    df_eigrp_topo.style.map(color_eigrp_route_state, subset=["state"]),
    use_container_width=True,
    hide_index=True,
)

# --- OSPF Neighbors ---
st.header("OSPF Neighbors")
df_ospf = generate_ospf_neighbors(profile)

if df_ospf.empty:
    ospf_full = ospf_down = 0
    ospf_areas = 0
else:
    ospf_full = len(df_ospf[df_ospf["state"].str.startswith("FULL")])
    ospf_down = len(df_ospf[~df_ospf["state"].str.startswith("FULL")])
    ospf_areas = df_ospf["area"].nunique()

col1, col2, col3, col4 = st.columns(4)
col1.metric("Total Neighbors", len(df_ospf))
col2.metric("FULL", ospf_full)
col3.metric("Not FULL", ospf_down, delta=f"-{ospf_down}" if ospf_down > 0 else "0", delta_color="inverse")
col4.metric("Areas", ospf_areas)

if df_ospf.empty:
    st.caption("No OSPF neighbors in this topology profile (lab uses BGP only).")


def color_ospf_state(val):
    if val.startswith("FULL"):
        return "background-color: #d4edda; color: #11202f"
    if val.startswith("DOWN") or val.startswith("INIT"):
        return "background-color: #f8d7da; color: #11202f"
    return "background-color: #fff3cd; color: #11202f"


if df_ospf.empty:
    st.dataframe(df_ospf, use_container_width=True, hide_index=True)
else:
    st.dataframe(
        df_ospf.style.map(color_ospf_state, subset=["state"]),
        use_container_width=True,
        hide_index=True,
    )

st.subheader("OSPF Neighbors by Area")
if df_ospf.empty:
    st.info("OSPF area chart is not shown — no OSPF data for the selected profile.")
else:
    fig = px.histogram(df_ospf, x="area", color="state", barmode="group", title="Neighbor Count per Area")
    fig.update_layout(height=300)
    st.plotly_chart(fig, use_container_width=True)

# --- Firewall Sessions ---
st.header("Firewall Sessions")
df_fw = generate_firewall_sessions(profile)

col1, col2, col3, col4 = st.columns(4)
col1.metric("Total Sessions", len(df_fw))
col2.metric("Allowed", len(df_fw[df_fw["action"] == "allow"]))
col3.metric("Denied", len(df_fw[df_fw["action"] == "deny"]))
col4.metric("Dropped", len(df_fw[df_fw["action"] == "drop"]))

tab_table, tab_charts = st.tabs(["Session Log", "Analytics"])
with tab_table:
    if df_fw.empty:
        st.caption("No firewall devices in this topology profile.")
        st.dataframe(df_fw, use_container_width=True, hide_index=True)
    else:
        fw_filter = st.multiselect(
            "Filter by action",
            df_fw["action"].unique().tolist(),
            default=df_fw["action"].unique().tolist(),
            key="fw_action_filter",
        )
        df_fw_filtered = df_fw[df_fw["action"].isin(fw_filter)]

        def color_fw_action(val):
            if val == "allow":
                return "background-color: #d4edda; color: #11202f"
            if val == "deny":
                return "background-color: #fff3cd; color: #11202f"
            if val == "drop":
                return "background-color: #f8d7da; color: #11202f"
            return ""

        st.dataframe(
            df_fw_filtered.style.map(color_fw_action, subset=["action"]),
            use_container_width=True,
            hide_index=True,
        )
with tab_charts:
    if df_fw.empty:
        st.info("No firewall session analytics for the selected profile.")
    else:
        c1, c2 = st.columns(2)
        with c1:
            fig = px.pie(
                df_fw, names="action", title="Sessions by Action", hole=0.4,
                color="action",
                color_discrete_map={"allow": "#28a745", "deny": "#ffc107", "drop": "#dc3545"},
            )
            st.plotly_chart(fig, use_container_width=True)
        with c2:
            fig = px.histogram(df_fw, x="application", color="action", barmode="stack", title="Top Applications")
            fig.update_layout(height=400)
            st.plotly_chart(fig, use_container_width=True)
        c3, c4 = st.columns(2)
        with c3:
            zone_flow = df_fw.groupby(["source_zone", "destination_zone"]).size().reset_index(name="count")
            fig = px.treemap(zone_flow, path=["source_zone", "destination_zone"], values="count", title="Traffic Flow by Zone")
            st.plotly_chart(fig, use_container_width=True)
        with c4:
            fig = px.pie(df_fw, names="firewall", title="Sessions per Firewall", hole=0.4)
            st.plotly_chart(fig, use_container_width=True)

# --- Interface Utilization ---
st.header("Interface Utilization (Last 24h)")
df_metrics = generate_interface_metrics(hours=24, profile=profile)

devices = df_metrics["device"].unique().tolist()
selected_device = st.selectbox("Select device", devices)
df_device = df_metrics[df_metrics["device"] == selected_device]

interfaces = df_device["interface"].unique().tolist()
selected_iface = st.selectbox("Select interface", interfaces)
df_iface = df_device[df_device["interface"] == selected_iface]

fig = go.Figure()
fig.add_trace(go.Scatter(
    x=df_iface["timestamp"], y=df_iface["in_mbps"],
    name="Inbound (Mbps)", fill="tozeroy", line=dict(color="#1f77b4"),
))
fig.add_trace(go.Scatter(
    x=df_iface["timestamp"], y=df_iface["out_mbps"],
    name="Outbound (Mbps)", fill="tozeroy", line=dict(color="#ff7f0e"),
))
cap = df_iface["capacity_mbps"].iloc[0]
fig.add_hline(y=cap, line_dash="dash", line_color="red", annotation_text=f"Capacity: {cap} Mbps")
fig.update_layout(
    title=f"{selected_device} - {selected_iface}",
    xaxis_title="Time",
    yaxis_title="Mbps",
    height=400,
)
st.plotly_chart(fig, use_container_width=True)

col1, col2, col3, col4 = st.columns(4)
col1.metric("Avg In", f"{df_iface['in_mbps'].mean():.1f} Mbps")
col2.metric("Max In", f"{df_iface['in_mbps'].max():.1f} Mbps")
col3.metric("Avg Out", f"{df_iface['out_mbps'].mean():.1f} Mbps")
col4.metric("Max Out", f"{df_iface['out_mbps'].max():.1f} Mbps")

st.subheader("Utilization Heatmap (All Interfaces)")
df_latest = df_metrics.groupby(["device", "interface"]).agg(
    avg_in_pct=("in_utilization_pct", "mean"),
    avg_out_pct=("out_utilization_pct", "mean"),
    max_in_pct=("in_utilization_pct", "max"),
    total_errors=("in_errors", "sum"),
).reset_index()
df_latest["label"] = df_latest["device"] + " - " + df_latest["interface"]

fig = px.bar(
    df_latest.sort_values("avg_in_pct", ascending=True),
    x="avg_in_pct",
    y="label",
    orientation="h",
    title="Average Inbound Utilization (%)",
    color="avg_in_pct",
    color_continuous_scale=["green", "yellow", "red"],
    range_color=[0, 100],
)
fig.update_layout(height=400, yaxis_title="", xaxis_title="Utilization %")
st.plotly_chart(fig, use_container_width=True)

# --- Syslog Events ---
st.header("Recent Syslog Events")
df_syslog = generate_syslog_events(50, profile=profile)

available_severities = df_syslog["severity"].unique().tolist()
high_severities = [s for s in ["Emergency", "Alert", "Critical", "Error", "Warning"] if s in available_severities]
severity_filter = st.multiselect(
    "Filter by severity",
    available_severities,
    default=high_severities if high_severities else available_severities,
)
df_filtered = df_syslog[df_syslog["severity"].isin(severity_filter)]


def color_severity(val):
    colors = {
        "Emergency": "background-color: #721c24; color: white",
        "Alert": "background-color: #856404; color: white",
        "Critical": "background-color: #f8d7da; color: #11202f",
        "Error": "background-color: #f5c6cb; color: #11202f",
        "Warning": "background-color: #fff3cd; color: #11202f",
        "Notice": "background-color: #d4edda; color: #11202f",
        "Info": "",
    }
    return colors.get(val, "")


st.dataframe(
    df_filtered.style.map(color_severity, subset=["severity"]),
    use_container_width=True,
    hide_index=True,
)

render_sidebar_branding()
