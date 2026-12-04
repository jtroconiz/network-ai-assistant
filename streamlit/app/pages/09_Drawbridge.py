"""Draw a network in the local Drawbridge container. Lab facts come from nal-mcp; descriptions go to Ollama."""

from __future__ import annotations

import os

import requests
import streamlit as st

from components.branding import PAGE_ICON, render_sidebar_branding
from components.styles import apply_professional_styles
from drawbridge_client import (
    drawbridge_internal_url,
    drawbridge_public_url,
    editor_import_url,
    fetch_lab_status,
    inventory_to_dot,
    looks_like_topology,
    ollama_dot,
)
from inventory_loader import load_inventory_dict

st.set_page_config(page_title="Drawbridge - network-ai-lab", page_icon=PAGE_ICON, layout="wide")
apply_professional_styles()
st.title("Drawbridge")
st.markdown(
    '<div class="nal-card"><span class="nal-muted">'
    "Describe a network, or draw the cEOS lab from the local network MCP. "
    "Ollama writes the topology when you describe it. "
    "Draw opens the local Drawbridge editor in another tab. Nothing is sent to a public Drawbridge service."
    "</span></div>",
    unsafe_allow_html=True,
)

OLLAMA_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
DEFAULT_MODEL = os.getenv("OLLAMA_MODEL", "qwen3.5:4b")


@st.cache_data(ttl=20)
def _editor_up(url: str) -> bool:
    try:
        response = requests.get(url, timeout=2)
        return response.status_code < 500
    except requests.RequestException:
        return False


@st.cache_data(ttl=30)
def _models() -> list[str]:
    try:
        response = requests.get(f"{OLLAMA_URL}/api/tags", timeout=5)
        if response.status_code == 200:
            return [item["name"].removesuffix(":latest") for item in response.json().get("models", [])]
    except requests.RequestException:
        pass
    return []


editor_up = _editor_up(drawbridge_internal_url())
public_editor = drawbridge_public_url()

with st.expander("Editor container", expanded=not editor_up):
    if editor_up:
        st.markdown(f"Editor is up at [{public_editor}]({public_editor}).")
    else:
        st.markdown(
            "The editor container is not running. Drawbridge is not on Docker Hub: "
            "download the image from the [Drawbridge download page](https://drawbridge.fortiknight.com/download/), "
            "load it in WSL, then start the profile."
        )
        st.code(
            "docker load -i drawbridge-1.8.0-image-amd64.tar.gz\n"
            "docker compose --profile drawbridge up -d",
            language="bash",
        )
        st.caption(
            "The loaded tag has to match DRAWBRIDGE_IMAGE (default drawbridge:1.8.0-amd64). "
            "Diagrams stay in the browser for that exact address."
        )

mode = st.radio(
    "What to draw",
    ["cEOS lab (live MCP)", "Describe or paste"],
    horizontal=True,
)
st.caption(
    "Draw builds the topology here, then Open in the editor loads it in a new tab. "
    "The link fragment stays in the browser; the Drawbridge server never receives it."
)

source_text = ""
model = DEFAULT_MODEL
if mode == "Describe or paste":
    source_text = st.text_area(
        "Topology or description",
        height=160,
        placeholder="Paste show lldp neighbors, Containerlab YAML, or Graphviz DOT. Or describe the network in a sentence.",
    )
    models = _models()
    if models:
        index = models.index(DEFAULT_MODEL) if DEFAULT_MODEL in models else 0
        model = st.selectbox("Model for a description", models, index=index)
    else:
        model = st.text_input("Model for a description", value=DEFAULT_MODEL)

if st.button("Draw", type="primary"):
    warning = ""
    source = ""
    error = ""
    try:
        if mode == "cEOS lab (live MCP)":
            inventory = load_inventory_dict("lab")
            names = [str(d.get("name")) for d in inventory.get("devices") or [] if d.get("name")]
            live: dict[str, str] = {}
            try:
                live = fetch_lab_status(names)
            except requests.RequestException as exc:
                warning = f"Lab MCP did not answer ({exc}). The drawing uses the lab profile only."
            source = inventory_to_dot(inventory, live)
        else:
            text = source_text.strip()
            if not text:
                error = "Write a description or paste topology text."
            elif looks_like_topology(text):
                source = text
            else:
                source = ollama_dot(text, model=model, base_url=OLLAMA_URL)
        if source:
            st.session_state["db_source"] = source
            st.session_state["db_editor_url"] = editor_import_url(public_editor, source)
        st.session_state["db_warning"] = warning
        st.session_state["db_error"] = error
    except (RuntimeError, ValueError, requests.RequestException, FileNotFoundError) as exc:
        st.session_state["db_warning"] = ""
        st.session_state["db_error"] = str(exc)

if st.session_state.get("db_warning"):
    st.warning(st.session_state["db_warning"])
if st.session_state.get("db_error"):
    st.error(st.session_state["db_error"])

editor_url = st.session_state.get("db_editor_url") or public_editor
st.link_button("Open in the editor", editor_url)
if st.session_state.get("db_source"):
    with st.expander("Topology handed to the editor"):
        st.code(st.session_state.get("db_source") or "", language="dot")

render_sidebar_branding()
