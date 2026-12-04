"""Solution architecture diagrams (Mermaid): L1 context, dataflow, runtime ports."""

from __future__ import annotations

import html
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components

from components.branding import PAGE_ICON, render_sidebar_branding
from components.styles import apply_professional_styles

st.set_page_config(page_title="Solution Diagram - network-ai-lab", page_icon=PAGE_ICON, layout="wide")
apply_professional_styles()
st.title("Solution Diagram")
st.markdown(
    '<div class="nal-card"><span class="nal-muted">'
    "How this app is built: services, data flow, and ports."
    "</span></div>",
    unsafe_allow_html=True,
)

# Single source: repo docs/diagrams (copied into image at build; see streamlit/Dockerfile)
_DIAGRAMS_DIR = Path(__file__).resolve().parent.parent / "docs" / "diagrams"
if not _DIAGRAMS_DIR.is_dir():
    _DIAGRAMS_DIR = Path(__file__).resolve().parent.parent.parent.parent / "docs" / "diagrams"

_DIAGRAM_OPTIONS = {
    "Context (components + connections)": "l1_context.mmd",
    "Dataflow (what moves where)": "l1_dataflow.mmd",
    "Runtime / Ports (endpoints)": "l1_runtime_ports.mmd",
}


def _load_mermaid(filename: str) -> str:
    path = _DIAGRAMS_DIR / filename
    if not path.is_file():
        raise FileNotFoundError(f"Missing diagram file: {path}")
    return path.read_text(encoding="utf-8").strip()


def _render_mermaid(code: str, height: int = 720) -> None:
    safe = html.escape(code, quote=False)
    components.html(
        f"""<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8" />
  <script src="https://cdn.jsdelivr.net/npm/mermaid@10/dist/mermaid.min.js"></script>
  <style>
    body {{ margin: 0; padding: 8px; background: #0b1220; }}
    .mermaid {{ font-family: sans-serif; }}
  </style>
</head>
<body>
  <pre class="mermaid">{safe}</pre>
  <script>
    mermaid.initialize({{ startOnLoad: true, theme: "dark", securityLevel: "loose" }});
  </script>
</body>
</html>""",
        height=height,
        scrolling=True,
    )


choice = st.selectbox("Diagram", list(_DIAGRAM_OPTIONS.keys()))
try:
    mermaid_src = _load_mermaid(_DIAGRAM_OPTIONS[choice])
except FileNotFoundError as e:
    st.error(str(e))
    st.stop()

tab_view, tab_source = st.tabs(["Diagram", "Mermaid source"])

with tab_view:
    _render_mermaid(mermaid_src)

with tab_source:
    st.code(mermaid_src, language="text")
    st.markdown(
        "Copy the source into [Mermaid Live](https://mermaid.live) to edit or export SVG/PNG."
    )

render_sidebar_branding()
