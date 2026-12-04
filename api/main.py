"""
network-ai-lab FastAPI API service — web UI, JSON API, MCP/agent proxy, D2 diagrams.

Run:
    python main.py

Endpoints:
    GET  /           Web interface (HTML form)
    POST /web-ask    Handle form submission (returns HTML)
    POST /ask        JSON API endpoint
    GET  /history    Last 10 request records, without question or answer text
    GET  /stats      Question statistics
    GET  /devices    Supported device types
    GET  /health     Health check
    GET  /docs       Auto-generated API docs (FastAPI built-in)
"""

import html
from pathlib import Path
from typing import cast, get_args

from fastapi import FastAPI, Form, HTTPException, Query
from fastapi.responses import HTMLResponse, FileResponse, Response
from pydantic import BaseModel
import openai
import requests
import os
import logging
from datetime import datetime
from sqlalchemy import create_engine, Column, Integer, String, DateTime, func
from sqlalchemy.orm import declarative_base, sessionmaker
from graphviz import Graph
import tempfile

from topology_d2 import available_layers, inventory_to_d2, load_inventory, render_d2_to_svg
from topology_models import LinkLayer

logging.basicConfig(level=logging.INFO)

app = FastAPI(title="Network AI Assistant", version="1.0.0")

# Lazy: newer openai SDK rejects api_key="" at construction time.
# Only initialise when a non-empty key is present; Ollama path never calls this.
_openai_api_key = os.getenv("OPENAI_API_KEY") or None
try:
    client = openai.OpenAI(api_key=_openai_api_key) if _openai_api_key else None
except Exception:
    client = None

OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen3.5:4b")
AI_PROVIDER = os.getenv("AI_PROVIDER", "ollama")
BASE_SYSTEM_PROMPT = (
    "You are a senior network automation engineer assistant. "
    "You are strong in Python automation (Netmiko, NAPALM, Nornir, pyATS), "
    "Ansible playbooks/roles/inventory, and MCP tool orchestration patterns. "
    "You support multi-vendor environments including Cisco (IOS, IOS-XE, NX-OS), "
    "Palo Alto PAN-OS, Juniper Junos, Arista EOS, and Check Point Gaia. "
)

# --- Database setup ---
DB_PATH = os.getenv("DB_PATH", "sqlite:///questions.db")
engine = create_engine(DB_PATH)
Base = declarative_base()
Session = sessionmaker(bind=engine)


class Question(Base):
    __tablename__ = "questions"
    id = Column(Integer, primary_key=True)
    question = Column(String)
    answer = Column(String)
    device_type = Column(String)
    provider = Column(String, default="ollama")
    timestamp = Column(DateTime, default=datetime.now)


Base.metadata.create_all(engine)


DEVICE_PROMPTS = {
    "cisco": (
        "Focus on Cisco IOS/IOS-XE commands and syntax. "
        "Provide specific 'show' and 'configure' commands. "
    ),
    "juniper": (
        "Focus on Junos commands and syntax. "
        "Use 'show' and 'set' command formats. "
    ),
    "arista": (
        "Focus on Arista EOS commands and syntax. "
        "Use EOS-specific features and commands. "
    ),
    "palo alto": (
        "Focus on Palo Alto firewall commands and web interface guidance. "
    ),
    "checkpoint": (
        "Focus on Check Point Gaia OS and SmartConsole commands. "
        "Use 'cpstat', 'fw stat', and SmartConsole guidance. "
    ),
    "cisco_nxos": (
        "Focus on Cisco NX-OS commands for Nexus switches. "
        "Use NX-OS specific 'show' and 'configure' syntax. "
    ),
}


class QuestionRequest(BaseModel):
    question: str
    device_type: str = "generic"


# --- AI Functions ---


def get_ai_answer(question: str, device_type: str = "generic") -> str:
    system_msg = BASE_SYSTEM_PROMPT

    vendor_prompt = DEVICE_PROMPTS.get(device_type.lower())
    if vendor_prompt:
        system_msg += vendor_prompt
    else:
        system_msg += "Provide vendor-neutral network guidance. "

    system_msg += "Give concise, practical answers with specific commands when relevant."

    logging.info(f"Question received: {question} (device: {device_type}, provider: {AI_PROVIDER})")

    if AI_PROVIDER == "openai":
        return _ask_openai(question, system_msg)
    return _ask_ollama(question, system_msg)


def _ask_openai(question: str, system_msg: str) -> str:
    if not client:
        return "OpenAI client not initialised — set OPENAI_API_KEY to use this provider."
    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": system_msg},
                {"role": "user", "content": question},
            ],
            max_tokens=300,
        )
        return response.choices[0].message.content
    except Exception as e:
        return f"OpenAI service unavailable: {str(e)}"


def _ask_ollama(question: str, system_msg: str) -> str:
    try:
        resp = requests.post(
            f"{OLLAMA_BASE_URL}/api/chat",
            json={
                "model": OLLAMA_MODEL,
                "messages": [
                    {"role": "system", "content": system_msg},
                    {"role": "user", "content": question},
                ],
                "stream": False,
            },
            timeout=300,
        )
        resp.raise_for_status()
        return resp.json()["message"]["content"]
    except Exception as e:
        return f"Ollama service unavailable: {str(e)}"


def _save_to_db(question: str, answer: str, device_type: str):
    session = Session()
    session.add(
        Question(
            question=question,
            answer=answer,
            device_type=device_type,
            provider=AI_PROVIDER,
        )
    )
    session.commit()
    session.close()


# --- Web Interface ---

WEB_STYLE = """
    body { font-family: 'Segoe UI', Arial, sans-serif; margin: 0; padding: 40px;
           max-width: 900px; margin: 0 auto; background: #f8f9fa; color: #212529; }
    h1 { color: #0d6efd; border-bottom: 2px solid #0d6efd; padding-bottom: 10px; }
    .form-group { margin: 20px 0; }
    label { font-weight: bold; display: block; margin-bottom: 5px; }
    textarea, select { width: 100%; padding: 12px; font-size: 15px; border: 1px solid #ced4da;
                       border-radius: 6px; box-sizing: border-box; }
    textarea { resize: vertical; }
    button { background: #0d6efd; color: white; padding: 12px 28px; border: none;
             font-size: 16px; cursor: pointer; border-radius: 6px; margin-top: 10px; }
    button:hover { background: #0b5ed7; }
    .question { background: #cfe2ff; padding: 15px; margin: 10px 0; border-radius: 6px;
                border-left: 4px solid #0d6efd; }
    .answer { background: #fff; padding: 20px; margin: 10px 0; border-radius: 6px;
              border: 1px solid #dee2e6; white-space: pre-wrap; line-height: 1.6; }
    .back { margin: 20px 0; }
    a { color: #0d6efd; text-decoration: none; }
    a:hover { text-decoration: underline; }
    .badge { display: inline-block; background: #198754; color: white; padding: 3px 10px;
             border-radius: 12px; font-size: 12px; margin-left: 8px; }
    .info { background: #d1ecf1; padding: 10px 15px; border-radius: 6px; margin: 10px 0;
            font-size: 14px; border-left: 4px solid #0dcaf0; }
"""


@app.get("/", response_class=HTMLResponse)
def web_interface():
    device_options = "".join(
        f'<option value="{d}">{d.title()}</option>'
        for d in list(DEVICE_PROMPTS.keys()) + ["generic"]
    )

    return f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>Network AI Assistant</title>
        <style>{WEB_STYLE}</style>
    </head>
    <body>
        <h1>Network AI Assistant</h1>
        <div class="info">
            Provider: <strong>{AI_PROVIDER.upper()}</strong>
            <span class="badge">{OLLAMA_MODEL if AI_PROVIDER == 'ollama' else 'gpt-4o-mini'}</span>
        </div>

        <form method="post" action="/web-ask">
            <div class="form-group">
                <label>Ask your network question:</label>
                <textarea name="question" rows="3"
                    placeholder="e.g., How do I troubleshoot BGP neighbor down?"></textarea>
            </div>
            <div class="form-group">
                <label>Device Type:</label>
                <select name="device_type">{device_options}</select>
            </div>
            <button type="submit">Get AI Answer</button>
        </form>

        <div style="margin-top: 30px;">
            <h3>Quick Links</h3>
            <p><a href="/history">Recent requests (metadata only)</a></p>
            <p><a href="/stats">View statistics</a></p>
            <p><a href="/docs">API Documentation (Swagger)</a></p>
        </div>

        <script>
        document.querySelector('form').onsubmit = function() {{
            document.querySelector('button').innerHTML = 'Thinking...';
            document.querySelector('button').disabled = true;
        }};
        </script>
    </body>
    </html>
    """


@app.post("/web-ask", response_class=HTMLResponse)
def web_ask_question(
    question: str = Form(...),
    device_type: str = Form("generic"),
):
    answer = get_ai_answer(question, device_type)
    _save_to_db(question, answer, device_type)
    safe_device = html.escape(device_type)
    safe_question = html.escape(question)
    safe_answer = html.escape(answer)

    return f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>Network AI Assistant</title>
        <style>{WEB_STYLE}</style>
    </head>
    <body>
        <h1>Network AI Assistant</h1>

        <div class="question">
            <strong>Your Question ({safe_device}):</strong><br>
            {safe_question}
        </div>

        <div class="answer">
            <strong>AI Answer:</strong><br>
            {safe_answer}
        </div>

        <div class="back">
            <a href="/">Ask Another Question</a> |
            <a href="/history">Recent requests (metadata only)</a>
        </div>
    </body>
    </html>
    """


# --- JSON API Endpoints ---


@app.post("/ask")
def ask_question(request: QuestionRequest):
    answer = get_ai_answer(request.question, request.device_type)
    _save_to_db(request.question, answer, request.device_type)
    return {"answer": answer, "device_type": request.device_type}


@app.get("/history")
def get_history():
    session = Session()
    questions = (
        session.query(Question)
        .order_by(Question.timestamp.desc())
        .limit(10)
        .all()
    )
    session.close()
    return [
        {
            "id": q.id,
            "device_type": q.device_type,
            "provider": q.provider,
            "time": q.timestamp,
        }
        for q in questions
    ]


@app.get("/stats")
def get_stats():
    session = Session()
    total = session.query(Question).count()
    by_device = (
        session.query(Question.device_type, func.count())
        .group_by(Question.device_type)
        .all()
    )
    by_provider = (
        session.query(Question.provider, func.count())
        .group_by(Question.provider)
        .all()
    )
    session.close()
    return {
        "total_questions": total,
        "by_device": dict(by_device),
        "by_provider": dict(by_provider),
    }


@app.get("/devices")
def supported_devices():
    return {
        "supported_devices": list(DEVICE_PROMPTS.keys()) + ["generic"],
        "usage": "Include device_type in your JSON request for device-specific help",
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "provider": AI_PROVIDER,
        "model": OLLAMA_MODEL if AI_PROVIDER == "ollama" else "gpt-4o-mini",
        "ollama_url": OLLAMA_BASE_URL,
    }


# --- MCP Proxy Endpoints ---

MCP_BASE_URL = os.getenv("MCP_BASE_URL", "http://mcp:5000")


class MCPToolRequest(BaseModel):
    tool_name: str
    arguments: dict = {}


@app.post("/mcp/call-tool")
def mcp_call_tool(req: MCPToolRequest):
    """Proxy a tool call to the MCP server REST API."""
    try:
        resp = requests.post(
            f"{MCP_BASE_URL}/api/call-tool",
            json={"tool_name": req.tool_name, "arguments": req.arguments},
            timeout=60,
        )
        resp.raise_for_status()
        return resp.json()
    except requests.exceptions.ConnectionError:
        return {"error": f"MCP server unreachable at {MCP_BASE_URL}"}
    except Exception as e:
        return {"error": f"MCP call failed: {str(e)}"}


@app.get("/mcp/tools")
def mcp_list_tools():
    """List available MCP tools."""
    try:
        resp = requests.get(f"{MCP_BASE_URL}/api/tools", timeout=15)
        resp.raise_for_status()
        return resp.json()
    except requests.exceptions.ConnectionError:
        return {"error": f"MCP server unreachable at {MCP_BASE_URL}"}
    except Exception as e:
        return {"error": f"MCP list-tools failed: {str(e)}"}


@app.get("/mcp/resource/{resource_name}")
def mcp_read_resource(resource_name: str):
    """Read an MCP resource (topology, inventory)."""
    try:
        resp = requests.get(f"{MCP_BASE_URL}/api/resources/{resource_name}", timeout=15)
        resp.raise_for_status()
        return resp.json()
    except requests.exceptions.ConnectionError:
        return {"error": f"MCP server unreachable at {MCP_BASE_URL}"}
    except Exception as e:
        return {"error": f"MCP read-resource failed: {str(e)}"}


# --- Diagram Endpoints (PNG) ---

@app.get("/diagrams/topology.png")
def diagram_topology_png():
    """
    Render the lab topology as a PNG image.

    Source of truth is the MCP resource: /api/resources/topology
    """
    try:
        topo_resp = requests.get(f"{MCP_BASE_URL}/api/resources/topology", timeout=15)
        topo_resp.raise_for_status()
        topo = topo_resp.json()

        g = Graph("network_ai_lab", engine="neato")
        g.attr(overlap="false", splines="true")

        # Nodes
        for dev in topo.get("devices", []):
            name = dev.get("name", "unknown")
            role = dev.get("role", "")
            ip = dev.get("ip", "")
            asn = dev.get("asn", "")
            label = f"{name}\\n{role}\\n{ip}\\nAS{asn}"
            g.node(name, label=label)

        # Links
        for link in topo.get("links", []):
            a = (link.get("a") or "").split(":")[0]
            b = (link.get("b") or "").split(":")[0]
            if a and b:
                g.edge(a, b)

        with tempfile.TemporaryDirectory() as td:
            out_path = g.render(directory=td, format="png", cleanup=True)
            return FileResponse(out_path, media_type="image/png", filename="topology.png")
    except Exception as e:
        # Return a simple text error if something fails
        return {"error": f"Failed to render topology diagram: {str(e)}"}


# --- D2 topology (local inventory + d2 CLI, no external renderers) ---

_LINK_LAYER_VALUES: frozenset[str] = frozenset(get_args(LinkLayer))


def _topology_inventory_path(source: str = "enterprise") -> Path:
    import sys

    root = Path(__file__).resolve().parent
    topo = root / "topology"
    if str(topo.parent) not in sys.path:
        sys.path.insert(0, str(root))
    if not topo.is_dir():
        sys.path.insert(0, str(root.parent))
    from topology.inventory_loader import inventory_path

    return inventory_path(source)


def _load_topology_inventory(source: str = "enterprise"):
    path = _topology_inventory_path(source)
    if not path.is_file():
        raise HTTPException(
            status_code=500,
            detail=f"Topology inventory '{source}' not found at {path}.",
        )
    try:
        return load_inventory(path)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=f"Invalid inventory: {e}") from e


def _parse_layers_csv(layers: str | None) -> list[LinkLayer] | None:
    if layers is None or not layers.strip():
        return None
    out: list[LinkLayer] = []
    for raw in layers.split(","):
        p = raw.strip().lower()
        if not p:
            continue
        if p not in _LINK_LAYER_VALUES:
            raise HTTPException(status_code=400, detail=f"Invalid layer: {p}")
        out.append(cast(LinkLayer, p))
    return out or None


def _parse_layers_list(values: list[str] | None) -> list[LinkLayer] | None:
    if values is None:
        return None
    out: list[LinkLayer] = []
    for raw in values:
        p = raw.strip().lower()
        if not p:
            continue
        if p not in _LINK_LAYER_VALUES:
            raise HTTPException(status_code=400, detail=f"Invalid layer: {p}")
        out.append(cast(LinkLayer, p))
    return out or None


def _inventory_meta_payload(inv) -> dict:
    """Build the full meta dict returned by GET /diagrams/d2/meta."""
    sites = [{"id": s.id, "name": s.name, "code": s.code} for s in inv.sites]
    roles = sorted({d.role for d in inv.devices})
    device_names = sorted(d.name for d in inv.devices)
    protocols = sorted(
        {lnk.protocol for lnk in inv.links if lnk.layer == "routing_protocol" and lnk.protocol}
    )
    return {
        "inventory_meta": inv.meta.model_dump(),
        "layers": list(available_layers(inv)),
        "sites": sites,
        "roles": roles,
        "devices": device_names,
        "protocols": protocols,
    }


@app.get("/diagrams/d2/meta")
def diagrams_d2_meta(source: str = Query(default="enterprise", description="Inventory source: enterprise | lab (aliases: mock, sample)")):
    """Layers, sites, roles, devices and protocols present in the selected inventory."""
    inv = _load_topology_inventory(source)
    return _inventory_meta_payload(inv)


@app.get("/diagrams/d2.svg")
def diagrams_d2_svg(
    layers: str | None = Query(default=None, description="Comma-separated layer keys (omit for all)"),
    layout_engine: str = Query(default="elk"),
    source: str = Query(default="enterprise", description="Inventory source: enterprise | lab (aliases: mock, sample)"),
    sites: str | None = Query(default=None, description="Comma-separated site codes to include"),
    devices: str | None = Query(default=None, description="Comma-separated device names to include"),
    roles: str | None = Query(default=None, description="Comma-separated roles to include"),
    protocols: str | None = Query(default=None, description="Comma-separated routing protocols: bgp,ospf,isis,eigrp"),
):
    inv = _load_topology_inventory(source)
    layer_filter = _parse_layers_csv(layers)
    _csv = lambda v: [x.strip() for x in v.split(",") if x.strip()] if v else None
    d2_src = inventory_to_d2(
        inv,
        layers=layer_filter,
        layout_engine=layout_engine,
        sites=_csv(sites),
        devices=_csv(devices),
        roles=_csv(roles),
        protocols=_csv(protocols),
    )
    try:
        svg_bytes = render_d2_to_svg(d2_src, layout_engine=layout_engine)
    except RuntimeError as e:
        raise HTTPException(status_code=500, detail=str(e)) from e
    return Response(content=svg_bytes, media_type="image/svg+xml")


class D2RenderRequest(BaseModel):
    source: str | None = "enterprise"
    layers: list[str] | None = None
    layout_engine: str | None = "elk"
    sites: list[str] | None = None
    devices: list[str] | None = None
    roles: list[str] | None = None
    protocols: list[str] | None = None
    highlight: dict | None = None


@app.post("/diagrams/d2/render")
def diagrams_d2_render(req: D2RenderRequest):
    """Render topology SVG with optional layer, site, device, role and protocol filters."""
    src = (req.source or "enterprise").strip() or "enterprise"
    inv = _load_topology_inventory(src)
    layer_filter = _parse_layers_list(req.layers)
    layout = (req.layout_engine or "elk").strip() or "elk"
    _ = req.highlight  # reserved for future use
    d2_src = inventory_to_d2(
        inv,
        layers=layer_filter,
        layout_engine=layout,
        sites=req.sites or None,
        devices=req.devices or None,
        roles=req.roles or None,
        protocols=req.protocols or None,
    )
    try:
        svg_bytes = render_d2_to_svg(d2_src, layout_engine=layout)
    except RuntimeError as e:
        raise HTTPException(status_code=500, detail=str(e)) from e
    text = svg_bytes.decode("utf-8", errors="replace")
    return {"svg": text, "d2_source": d2_src}


class D2RawRenderRequest(BaseModel):
    d2_source: str
    layout_engine: str | None = "elk"


@app.post("/diagrams/d2/render-raw")
def diagrams_d2_render_raw(req: D2RawRenderRequest):
    """Render arbitrary D2 source text to SVG. Used by the AI diagram chat page."""
    if not req.d2_source or not req.d2_source.strip():
        raise HTTPException(status_code=400, detail="d2_source must not be empty")
    layout = (req.layout_engine or "elk").strip() or "elk"
    try:
        svg_bytes = render_d2_to_svg(req.d2_source, layout_engine=layout)
    except RuntimeError as e:
        raise HTTPException(status_code=500, detail=str(e)) from e
    return {"svg": svg_bytes.decode("utf-8", errors="replace"), "d2_source": req.d2_source}


# --- LangChain Agent Proxy ---

AGENT_URL = os.getenv("AGENT_URL", os.getenv("AGENT_URL", "http://agent:8100"))


class AgentAskRequest(BaseModel):
    question: str


@app.post("/agent/ask")
def agent_ask(req: AgentAskRequest):
    """Send a question to the LangChain ReAct agent (Ollama + MCP tools)."""
    try:
        resp = requests.post(
            f"{AGENT_URL}/agent/run",
            json={"question": req.question},
            timeout=540,
        )
        resp.raise_for_status()
        data = resp.json()
        _save_to_db(req.question, data.get("answer", ""), "agent")
        return data
    except requests.exceptions.ConnectionError as e:
        return {"error": f"Agent service unreachable at {AGENT_URL}"}
    except Exception as e:
        return {"error": f"Agent call failed: {str(e)}"}


@app.post("/agent/review-config")
def agent_review_config(config: str = Form(...), device_type: str = Form("cisco_ios")):
    """Send a config to the LangChain config reviewer."""
    try:
        resp = requests.post(
            f"{AGENT_URL}/review-config",
            json={"config": config, "device_type": device_type},
            timeout=540,
        )
        resp.raise_for_status()
        return resp.json()
    except requests.exceptions.ConnectionError:
        return {"error": f"Agent service unreachable at {AGENT_URL}"}
    except Exception as e:
        return {"error": f"Config review failed: {str(e)}"}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)
