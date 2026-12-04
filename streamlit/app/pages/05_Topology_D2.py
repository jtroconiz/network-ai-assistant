"""Local D2 topology (inventory on disk + d2 CLI in api service). No Kroki / no public diagram APIs."""

from __future__ import annotations

import os
from urllib.parse import urlparse

import requests
import streamlit as st
import streamlit.components.v1 as components

from api_url import default_api_base_url, use_docker_internal_api_hostname
from components.branding import PAGE_ICON, render_sidebar_branding
from components.styles import apply_professional_styles
from inventory_loader import get_profile

st.set_page_config(page_title="Topology D2 - network-ai-lab", page_icon=PAGE_ICON, layout="wide")
apply_professional_styles()
st.title("Topology D2")
st.markdown(
    '<div class="nal-card"><span class="nal-muted">'
    "<strong>Older option, kept to compare solutions.</strong> "
    "Drawbridge is the current diagram tool. This page still renders a map from inventory "
    "so you can put the two approaches side by side."
    "</span></div>",
    unsafe_allow_html=True,
)


def _resolve_api_url() -> str:
    return default_api_base_url()


_ss_key = "topology_d2_api_url"
_in_compose_streamlit = use_docker_internal_api_hostname()

if _in_compose_streamlit:
    st.session_state[_ss_key] = default_api_base_url().rstrip("/")
else:
    _resolved = _resolve_api_url()
    if _ss_key not in st.session_state:
        st.session_state[_ss_key] = _resolved
    else:
        try:
            cur = urlparse(str(st.session_state[_ss_key]))
            h = (cur.hostname or "").lower()
            if h in ("api", "backend"):
                st.session_state[_ss_key] = _resolved
        except Exception:
            st.session_state[_ss_key] = _resolved

if not _in_compose_streamlit:
    with st.expander("Advanced: API URL", expanded=False):
        st.text_input("Base URL", key=_ss_key)
        if st.button("Reset to auto-detected URL"):
            st.session_state[_ss_key] = _resolve_api_url()
            st.rerun()

API_URL = (
    default_api_base_url().rstrip("/")
    if _in_compose_streamlit
    else str(st.session_state.get(_ss_key) or _resolve_api_url()).rstrip("/")
)

_SOURCE_OPTIONS = {
    "Enterprise demo": "enterprise",
    "cEOS lab": "lab",
}

# ── load meta from api service ────────────────────────────────────────────────
_DEFAULT_LAYERS = ["physical", "logical", "wan", "vpn", "l3vpn", "cdp_lldp", "routing_protocol"]

_profile_values = list(_SOURCE_OPTIONS.values())
_default_idx = _profile_values.index(get_profile()) if get_profile() in _profile_values else 0

source_label = st.radio(
    "Inventory source",
    options=list(_SOURCE_OPTIONS.keys()),
    index=_default_idx,
    horizontal=True,
)
source_key = _SOURCE_OPTIONS[source_label]

meta: dict = {}
_meta_error: str = ""
try:
    meta_resp = requests.get(
        f"{API_URL}/diagrams/d2/meta", params={"source": source_key}, timeout=10
    )
    meta_resp.raise_for_status()
    meta = meta_resp.json()
except Exception as _e:
    _meta_error = str(_e)
    err_str = _meta_error
    if "NameResolutionError" in err_str or "Name or service not known" in err_str or "Errno -5" in err_str:
        st.error(
            "**`api` service not found.** "
            "The FastAPI container is not running or not on the same Docker network.\n\n"
            "Run: `docker compose up -d api` then reload this page."
        )
    elif "Connection refused" in err_str or "Errno 111" in err_str:
        st.error(
            f"**API unreachable at `{API_URL}`** (Connection refused).\n\n"
            "If running via Compose: `docker compose up -d api`.\n"
            f"If running locally: start FastAPI on port {API_URL.split(':')[-1]}."
        )
    else:
        st.warning(f"Could not load /diagrams/d2/meta ({_e}); using defaults.")

layer_options  = meta.get("layers")   or _DEFAULT_LAYERS
site_options   = [s["code"] for s in meta.get("sites", [])]
role_options   = meta.get("roles",    [])
device_options = meta.get("devices",  [])
proto_options  = meta.get("protocols", [])

if meta:
    st.caption(f"Inventory: **{meta.get('inventory_meta', {}).get('name', '—')}**")

# ── filters ───────────────────────────────────────────────────────────────────
st.subheader("Filters")
fcol1, fcol2 = st.columns(2)
with fcol1:
    selected_layers = st.multiselect(
        "Layers (empty = all)",
        options=layer_options,
        default=layer_options,
        help="Link layers to include in the diagram.",
    )

    selected_sites = st.multiselect(
        "Sites (empty = all)",
        options=site_options,
        default=[],
        help="Filter by site code (DC1, DC2, BRN1…). Empty means all sites.",
    )

    selected_roles = st.multiselect(
        "Roles (empty = all)",
        options=role_options,
        default=[],
        help="Filter devices by role: core_router, distribution, access, firewall, wan_edge…",
    )

with fcol2:
    selected_devices = st.multiselect(
        "Devices (empty = all)",
        options=device_options,
        default=[],
        help="Pin specific devices. Empty means all devices (after site/role filters).",
    )

    # Protocol sub-filter — only shown when routing_protocol layer is active
    _show_proto = not selected_layers or "routing_protocol" in selected_layers
    selected_protocols: list[str] = []
    if _show_proto and proto_options:
        selected_protocols = st.multiselect(
            "Routing protocols (empty = all)",
            options=proto_options,
            default=[],
            help="Sub-filter routing_protocol edges by protocol: bgp, ospf, isis, eigrp…",
        )

    layout_engine = st.selectbox("Layout engine", options=["elk", "dagre"], index=0)

render = st.button("Render diagram", type="primary")
dl = st.empty()

# ── full-width preview ──────────────────────────────────────────────────────────
st.divider()
st.subheader("Preview")
if render:
    try:
        body: dict = {
            "source": source_key,
            "layers": selected_layers if selected_layers else None,
            "layout_engine": layout_engine,
            "sites": selected_sites if selected_sites else None,
            "devices": selected_devices if selected_devices else None,
            "roles": selected_roles if selected_roles else None,
            "protocols": selected_protocols if selected_protocols else None,
            "highlight": None,
        }
        r = requests.post(f"{API_URL}/diagrams/d2/render", json=body, timeout=120)
        r.raise_for_status()
        data = r.json()
        svg = data.get("svg") or ""
        d2_src = data.get("d2_source") or ""
        if "<svg" not in svg.lower():
            st.error("Backend returned a response without SVG content.")
            st.json(data if len(str(data)) < 4000 else {"error": "response too large"})
        else:
            h = min(1600, max(700, svg.lower().count("\n") + 600))
            wrapped = (
                "<div class=\"d2wrap\" style=\"width:100%;overflow:auto;\">"
                # Only stretch the OUTER svg; the nested d2 svg keeps its native size
                # (matched to the outer viewBox), otherwise the drawing shrinks.
                "<style>.d2wrap>svg{width:100%!important;height:auto!important;display:block;}</style>"
                f"{svg}"
                "</div>"
            )
            components.html(wrapped, height=h, scrolling=True)
            dl.download_button(
                label="Download SVG",
                data=svg.encode("utf-8"),
                file_name="topology-d2.svg",
                mime="image/svg+xml",
            )
        with st.expander("Raw D2 (debug)"):
            st.code(d2_src or "(empty)", language="text")
    except requests.HTTPError as e:
        detail = ""
        try:
            detail = e.response.json().get("detail", e.response.text)
        except Exception:
            detail = e.response.text
        st.error(f"HTTP {e.response.status_code}: {detail}")
    except Exception as e:
        st.error(f"Render failed: {e}")
else:
    st.caption("Pick your filters above and click **Render diagram**. The map appears here at full width.")

render_sidebar_branding()
