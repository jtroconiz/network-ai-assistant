"""Topology profile selector (enterprise vs cEOS lab)."""

from __future__ import annotations

import os

import streamlit as st

from inventory_loader import get_profile, list_profiles, normalize_profile


def sidebar_topology_profile(key: str = "topology_profile", *, in_sidebar: bool = False) -> str:
    """Return selected profile id; syncs session state with TOPOLOGY_PROFILE env."""
    profiles = list_profiles()
    labels = {p["id"]: p["label"] for p in profiles}
    ids = [p["id"] for p in profiles]
    default = normalize_profile(os.environ.get("TOPOLOGY_PROFILE", get_profile()))
    if default not in ids:
        default = "enterprise"

    if key not in st.session_state:
        st.session_state[key] = default

    container = st.sidebar if in_sidebar else st
    container.caption("Inventory profile")
    choice = container.radio(
        "Data source",
        options=ids,
        format_func=lambda x: labels.get(x, x),
        index=ids.index(st.session_state[key]) if st.session_state[key] in ids else 0,
        key=f"{key}_radio",
        horizontal=True,
        label_visibility="collapsed",
    )
    st.session_state[key] = choice
    return choice
