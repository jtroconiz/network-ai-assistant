import streamlit as st

from components.branding import render_sidebar_branding
from components.styles import apply_professional_styles

apply_professional_styles()

st.markdown(
    """
<div class="nal-hero-block">
  <div class="nal-eyebrow">Network AI</div>
  <div class="nal-hero-title">Next-Generation Network Engineering Support</div>
  <div class="nal-hero-subtitle">
    AI-assisted operations for design, troubleshooting, and automation — built for real network teams.
  </div>
</div>
""",
    unsafe_allow_html=True,
)

st.markdown('<div class="nal-section" style="margin-top:1rem;">What you can do here</div>', unsafe_allow_html=True)
st.markdown(
    """
<div class="nal-card">
  <ul class="nal-page-list">
    <li><strong>Network Status</strong> — Quick health view: how many devices you have and whether routing (BGP, OSPF, MPLS) looks OK.</li>
    <li><strong>Network Tools</strong> — Everyday helpers: show commands, build configs, compare changes, and review security.</li>
    <li><strong>Cloud</strong> — Azure view: VMs, NICs (name and IP), and NSGs with power-state status (mock inventory).</li>
    <li><strong>Incidents</strong> — Open Service Desk tickets: priority, group, engineer (ING), time open, last status and update.</li>
    <li><strong>Chat</strong> — A local model (Qwen, Gemma, or Arista), with MCP tools on or off. The lab agent uses <code>OLLAMA_MODEL</code>. Enterprise demo analyzes sample inventory. You can also set an API key and pick a model, for example OpenAI.</li>
    <li><strong>Drawbridge</strong> — Current way to draw a topology. Describe the network or load the live lab, then open the editor.</li>
    <li><strong>Topology D2 (older)</strong> — Kept so you can compare solutions. It still draws the inventory, but Drawbridge is the diagram tool to use.</li>
    <li><strong>Solution Diagram</strong> — See how this app fits together: services, data flow, and ports.</li>
  </ul>
</div>
""",
    unsafe_allow_html=True,
)
st.markdown(
    """
<div class="nal-notice">
  <span class="nal-badge">Diagrams</span>
  <p>
    Drawbridge is the current way to draw a network. Topology D2 stays in the menu as the older
    option so you can compare the two solutions on the same inventory.
  </p>
</div>
""",
    unsafe_allow_html=True,
)

render_sidebar_branding()
