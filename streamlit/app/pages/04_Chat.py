import json
import os

import requests
import streamlit as st
from requests.exceptions import ChunkedEncodingError

from api_url import default_api_base_url
from components.branding import PAGE_ICON, render_sidebar_branding
from components.styles import apply_professional_styles
from mock_data import (
    generate_bgp_neighbors,
    generate_device_inventory,
    generate_eigrp_neighbors,
    generate_firewall_sessions,
    generate_mpls_vpn_status,
    generate_ospf_neighbors,
    generate_syslog_events,
)
from profile_selector import sidebar_topology_profile

st.set_page_config(page_title="Chat - network-ai-lab", page_icon=PAGE_ICON, layout="wide")
apply_professional_styles()
st.title("Chat")
st.markdown(
    '<div class="nal-card"><span class="nal-muted">'
    "Direct chat uses a local model. Turn MCP tools on when you want the lab agent. "
    "Enterprise demo analyzes sample inventory. For a hosted model, add an API key and pick one — OpenAI is the example."
    "</span></div>",
    unsafe_allow_html=True,
)

OLLAMA_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
API_URL = default_api_base_url()
OPENAI_MODELS = ["gpt-4o-mini", "gpt-4.1-mini", "gpt-4.1", "gpt-4o"]
LOCAL_MODELS = [
    "qwen3:0.6b",
    "qwen3.5:4b",
    "gemma3:4b",
    "arista-specialist",
]
PRESET_DEVICES = ["All", "spine1", "spine2", "leaf1", "leaf2"]
PRESET_QUESTIONS = [
    ("Is it up?", "Check management connectivity to {devices}. Say whether each device is up."),
    ("Uptime", "How long has {devices} been up? Report the uptime."),
    ("BGP neighbors", "Show BGP neighbors on {devices}. Report each peer state and which ones are not established."),
    ("Latest logs", "Collect the latest logs from {devices} and summarize recent errors or warnings."),
    ("Interfaces down", "Which interfaces are down on {devices}?"),
]


@st.cache_data(ttl=30)
def get_ollama_models():
    try:
        resp = requests.get(f"{OLLAMA_URL}/api/tags", timeout=5)
        if resp.status_code == 200:
            return [m["name"].removesuffix(":latest") for m in resp.json().get("models", [])]
    except Exception:
        pass
    return []


def _stream_ollama(model: str, prompt: str, placeholder) -> str:
    placeholder.markdown("*Calling the local model...*")
    resp = requests.post(
        f"{OLLAMA_URL}/api/generate",
        json={
            "model": model,
            "prompt": prompt,
            "stream": True,
            "options": {"temperature": 0.3, "num_predict": 1024, "num_ctx": 4096},
        },
        stream=True,
        timeout=(10, 600),
    )
    resp.raise_for_status()
    full = ""
    try:
        for line in resp.iter_lines(chunk_size=1):
            if not line:
                continue
            try:
                chunk = json.loads(line)
            except Exception:
                continue
            if chunk.get("error"):
                raise RuntimeError(f"Ollama error: {chunk['error']}")
            token = chunk.get("response", "")
            if token:
                full += token
                placeholder.markdown(full + "▌")
            if chunk.get("done", False):
                break
    except ChunkedEncodingError as exc:
        full += f"\n\n---\nStream ended unexpectedly. Partial output shown.\nDetails: {exc}\n"
    placeholder.markdown(full or "No response from model.")
    return full or "No response from model."


def _ask_openai(api_key: str, model: str, prompt: str) -> str:
    resp = requests.post(
        "https://api.openai.com/v1/chat/completions",
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        json={
            "model": model,
            "temperature": 0.3,
            "messages": [
                {
                    "role": "system",
                    "content": "You are a senior network engineer. Be specific and practical.",
                },
                {"role": "user", "content": prompt},
            ],
        },
        timeout=120,
    )
    if resp.status_code == 401:
        raise RuntimeError("OpenAI rejected the API key.")
    resp.raise_for_status()
    return resp.json()["choices"][0]["message"]["content"] or "No response from model."


available_models = get_ollama_models()
default_local = os.getenv("OLLAMA_MODEL", "qwen3:0.6b")
if default_local not in LOCAL_MODELS:
    default_local = LOCAL_MODELS[0]

with st.expander("Chat settings", expanded=True):
    chat_mode = st.radio(
        "Mode",
        ["Chat", "Enterprise demo"],
        horizontal=True,
        help="Enterprise demo asks about sample inventory. Chat is a normal question.",
    )
    use_mcp = False
    if chat_mode == "Chat":
        if "use_mcp" not in st.session_state:
            st.session_state.use_mcp = False
        use_mcp = st.checkbox(
            "Use MCP tools",
            key="use_mcp",
            help="On: the lab agent queries spine1, spine2, leaf1 and leaf2. Off: the selected model answers directly.",
        )
    provider = st.radio("Provider", ["Local", "OpenAI"], horizontal=True)
    local_model = default_local
    openai_model = OPENAI_MODELS[0]
    if provider == "Local":
        local_model = st.selectbox(
            "Model",
            LOCAL_MODELS,
            index=LOCAL_MODELS.index(default_local),
        )
        if local_model not in available_models:
            if local_model.endswith("-specialist"):
                st.caption("Not installed yet. Build it from the matching file in `ollama/`.")
            else:
                st.caption(f"Not installed yet: `docker exec nal-ollama ollama pull {local_model}`")
    else:
        openai_choice = st.selectbox("OpenAI model", OPENAI_MODELS + ["Other"])
        if openai_choice == "Other":
            openai_model = st.text_input("Model name", value="gpt-4o-mini").strip() or "gpt-4o-mini"
        else:
            openai_model = openai_choice
        st.text_input(
            "OpenAI API key",
            type="password",
            key="openai_api_key",
            help="Used only for this browser session. Example provider: OpenAI.",
        )
        st.caption("Example: model `gpt-4o-mini` with an OpenAI API key.")
    if use_mcp:
        lab_model = os.getenv("OLLAMA_MODEL", "qwen3.5:4b")
        st.caption(
            f"MCP tools use the lab agent ({lab_model}). "
            "The provider above is for direct answers and Enterprise demo."
        )
    if st.button("Clear chat"):
        st.session_state.pop("messages_chat", None)
        st.session_state.pop("messages_demo", None)
        st.rerun()

demo_sources: list[str] = []
demo_frames = {}
if chat_mode == "Enterprise demo":
    aa_profile = sidebar_topology_profile()
    data_sources = {
        "Device Inventory": lambda: generate_device_inventory(aa_profile),
        "BGP Neighbors": lambda: generate_bgp_neighbors(aa_profile),
        "EIGRP Neighbors": lambda: generate_eigrp_neighbors(aa_profile),
        "OSPF Neighbors": lambda: generate_ospf_neighbors(aa_profile),
        "MPLS VPN Status": lambda: generate_mpls_vpn_status(aa_profile),
        "Firewall Sessions": lambda: generate_firewall_sessions(aa_profile),
        "Syslog Events": lambda: generate_syslog_events(50, profile=aa_profile),
    }
    demo_sources = st.multiselect(
        "Demo data to include",
        list(data_sources.keys()),
        default=["BGP Neighbors"],
    )
    demo_frames = {name: data_sources[name]() for name in demo_sources}
    if demo_sources:
        with st.expander("Preview selected data", expanded=False):
            for name, frame in demo_frames.items():
                st.caption(name)
                st.dataframe(frame, use_container_width=True, hide_index=True)

def _device_phrase(device: str) -> str:
    if device == "All":
        return "spine1, spine2, leaf1, and leaf2"
    return device


def _queue_preset(template: str) -> None:
    device = st.session_state.get("lab_device", "All")
    st.session_state.pending_prompt = template.format(devices=_device_phrase(device))
    st.session_state.use_mcp = True


if chat_mode == "Chat":
    st.caption("Lab questions. Each button turns MCP tools on and asks the selected device.")
    preset_device = st.selectbox("Device", PRESET_DEVICES, key="lab_device")
    preset_cols = st.columns(3)
    for index, (label, template) in enumerate(PRESET_QUESTIONS):
        preset_cols[index % 3].button(
            label,
            key=f"preset_{index}",
            use_container_width=True,
            on_click=_queue_preset,
            args=(template,),
        )
    if preset_device == "All":
        st.caption("All queries spine1, spine2, leaf1, and leaf2.")

history_key = "messages_demo" if chat_mode == "Enterprise demo" else "messages_chat"
if history_key not in st.session_state:
    st.session_state[history_key] = []

for msg in st.session_state[history_key]:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

placeholder_text = (
    "Ask about the selected demo data..."
    if chat_mode == "Enterprise demo"
    else "Ask a networking question..."
)
typed_prompt = st.chat_input(placeholder_text)
prompt = typed_prompt or st.session_state.pop("pending_prompt", None)
if prompt:
    if chat_mode == "Enterprise demo" and not demo_sources:
        st.warning("Choose at least one demo dataset.")
    elif provider == "OpenAI" and not use_mcp and not (st.session_state.get("openai_api_key") or "").strip():
        st.warning("Enter an OpenAI API key in Chat settings.")
    else:
        st.session_state[history_key].append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        with st.chat_message("assistant"):
            box = st.empty()
            full_response = ""
            try:
                if chat_mode == "Chat" and use_mcp:
                    box.markdown("*Agent thinking... querying devices...*")
                    resp = requests.post(
                        f"{API_URL}/agent/ask",
                        json={"question": prompt},
                        timeout=600,
                    )
                    resp.raise_for_status()
                    data = resp.json()
                    if "error" in data:
                        full_response = f"**Agent error:** {data['error']}"
                    else:
                        full_response = data.get("answer", "No response from agent")
                    box.markdown(full_response)
                else:
                    question = prompt
                    if chat_mode == "Enterprise demo":
                        context = ""
                        for name, frame in demo_frames.items():
                            context += f"\n### {name}\n{frame.to_markdown(index=False)}\n"
                        question = f"""You are a senior network engineer analyzing demo inventory and simulated telemetry.
Flag issues with severity (CRITICAL, HIGH, MEDIUM, LOW) and include concrete commands when you suggest a fix.

## Network Data
{context}

## Question
{prompt}

Provide:
1. Summary of findings
2. Issues found (with severity)
3. Recommended actions
"""
                    if provider == "OpenAI":
                        box.markdown("*Calling OpenAI...*")
                        full_response = _ask_openai(
                            st.session_state.get("openai_api_key", "").strip(),
                            openai_model,
                            question,
                        )
                        box.markdown(full_response)
                    else:
                        full_response = _stream_ollama(local_model, question, box)
            except requests.exceptions.ConnectionError as exc:
                full_response = f"Error: could not reach the model service.\n\nDetails: {exc}"
                box.markdown(full_response)
            except Exception as exc:
                full_response = f"Error: {exc}"
                box.markdown(full_response)
            st.session_state[history_key].append({"role": "assistant", "content": full_response})

render_sidebar_branding()
