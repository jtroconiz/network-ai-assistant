"""Local Drawbridge editor links.

The editor container (port 8571) draws in the browser. Topology text is built
here: the lab profile plus the network MCP (nal-mcp), or Ollama when the user
describes a network. Nothing is sent to Drawbridge's public site. The published
container is the editor only; it does not speak MCP.
"""

from __future__ import annotations

import base64
import os
import re
import zlib
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Any

import requests

from api_url import use_docker_internal_api_hostname

_IDENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def drawbridge_public_url() -> str:
    """URL the browser uses to open the editor container."""
    raw = (os.getenv("DRAWBRIDGE_PUBLIC_URL") or "").strip().rstrip("/")
    if raw:
        return raw
    port = (os.getenv("DRAWBRIDGE_PORT") or "8571").strip() or "8571"
    return f"http://127.0.0.1:{port}"


def drawbridge_internal_url() -> str:
    """URL the Streamlit process uses to see if the editor container is up."""
    raw = (os.getenv("DRAWBRIDGE_INTERNAL_URL") or "").strip().rstrip("/")
    if raw:
        return raw
    if use_docker_internal_api_hostname():
        return "http://drawbridge:8571"
    return drawbridge_public_url()


def lab_mcp_base() -> str:
    raw = (os.getenv("MCP_BASE_URL") or "").strip().rstrip("/")
    if raw:
        host = raw.split("://", 1)[-1].split("/", 1)[0].split(":")[0].lower()
        if host == "mcp" and not use_docker_internal_api_hostname():
            port = (os.getenv("MCP_PORT") or "5000").strip() or "5000"
            return f"http://127.0.0.1:{port}"
        return raw
    if use_docker_internal_api_hostname():
        return "http://mcp:5000"
    port = (os.getenv("MCP_PORT") or "5000").strip() or "5000"
    return f"http://127.0.0.1:{port}"


def quote_dot(value: str) -> str:
    escaped = value.replace("\\", "\\\\").replace('"', '\\"')
    return f'"{escaped}"'


def dot_id(name: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9_]", "_", name.strip())
    if not cleaned or not cleaned[0].isalpha() and not cleaned.startswith("_"):
        cleaned = f"n_{cleaned}"
    return cleaned if _IDENT.match(cleaned) else "n_device"


def looks_like_topology(text: str) -> bool:
    """True when the text is already something Drawbridge can import."""
    sample = text.lstrip()
    head = sample[:500].lower()
    if head.startswith(("digraph", "strict digraph", "strict graph", "graph ")):
        return True
    if head.startswith(("flowchart", "graph td", "graph lr", "graph bt")):
        return True
    if "local intf" in head or "capability codes" in head:
        return True
    lowered = sample.lower()
    if "lldp" in lowered and "neighbor" in lowered:
        return True
    if "topology:" in lowered and "nodes:" in lowered:
        return True
    return False


def extract_dot(text: str) -> str:
    """Pull the first digraph out of a model reply."""
    cleaned = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL | re.IGNORECASE)
    match = re.search(r"(?is)(strict\s+)?digraph\b", cleaned)
    if not match:
        raise ValueError("The model did not return a digraph.")
    body = cleaned[match.start() :]
    start = body.find("{")
    if start < 0:
        raise ValueError("The digraph has no body.")
    depth = 0
    for i, ch in enumerate(body[start:], start):
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return body[: i + 1].strip()
    raise ValueError("The digraph is missing its closing brace.")


def _kind_for_role(role: str) -> str:
    key = (role or "").lower()
    if "firewall" in key or key in {"fw", "palo"}:
        return "firewall"
    if "router" in key or key in {"wan", "edge"}:
        return "router"
    if "ap" in key or "wifi" in key:
        return "wifi-ap"
    if "server" in key:
        return "server"
    if key in {"spine", "leaf", "core", "dist", "distribution", "l3"}:
        return "l3-switch"
    if "switch" in key or "access" in key:
        return "switch"
    return "l3-switch"


def inventory_to_dot(inventory: dict[str, Any], live: dict[str, str] | None = None) -> str:
    """Build Drawbridge DOT from a topology profile. Arrows point downstream."""
    live = live or {}
    lines = ["digraph lab {"]
    spines: list[str] = []
    leaves: list[str] = []
    for device in inventory.get("devices") or []:
        raw_name = str(device.get("name") or "").strip()
        if not raw_name:
            continue
        ident = dot_id(raw_name)
        role = str(device.get("role") or "")
        bits = [raw_name]
        if device.get("asn"):
            bits.append(f"AS {device['asn']}")
        if raw_name in live and live[raw_name]:
            bits.append(live[raw_name])
        attrs = [f"kind={_kind_for_role(role)}", f"label={quote_dot(' | '.join(bits))}"]
        if device.get("mgmt_ip"):
            attrs.append(f"mgmtIp={quote_dot(str(device['mgmt_ip']))}")
        lines.append(f"  {ident} [{', '.join(attrs)}];")
        if role.lower() == "spine":
            spines.append(ident)
        elif role.lower() == "leaf":
            leaves.append(ident)
    if len(spines) > 1:
        lines.append("  {rank=same; " + " ".join(spines) + "}")
    if len(leaves) > 1:
        lines.append("  {rank=same; " + " ".join(leaves) + "}")
    for link in inventory.get("links") or []:
        if link.get("layer") != "physical":
            continue
        left = dot_id(str(link.get("from_device") or ""))
        right = dot_id(str(link.get("to_device") or ""))
        if not left or not right:
            continue
        src_port = str(link.get("from_port") or "").strip()
        dst_port = str(link.get("to_port") or "").strip()
        src = f"{left}:{src_port}" if src_port else left
        dst = f"{right}:{dst_port}" if dst_port else right
        lines.append(f"  {src} -> {dst} [speed=\"10G\"];")
    lines.append("}")
    return "\n".join(lines)


def editor_import_url(public_base: str, source: str) -> str:
    """Hash URL the editor opens with Import already filled. The fragment stays in the browser."""
    token = base64.urlsafe_b64encode(zlib.compress(source.encode("utf-8"), 9)).rstrip(b"=").decode("ascii")
    return f"{public_base.rstrip('/')}/#import=pako:{token}"


def _device_line(info: dict[str, Any], bgp: dict[str, Any]) -> str:
    if not info or info.get("error"):
        return "unreachable"
    neighbors = bgp.get("neighbors") if isinstance(bgp, dict) else None
    if not isinstance(neighbors, dict) or not neighbors:
        if isinstance(bgp, dict) and bgp.get("error"):
            return "up"
        return "up"
    established = sum(
        1
        for peer in neighbors.values()
        if isinstance(peer, dict) and str(peer.get("state") or "").lower() == "established"
    )
    return f"up BGP {established}/{len(neighbors)}"


def fetch_lab_status(devices: list[str]) -> dict[str, str]:
    """Read reachability and BGP counts from the network MCP. Raises if MCP is down."""
    base = lab_mcp_base()
    health = requests.get(f"{base}/health", timeout=3)
    health.raise_for_status()

    def one(device: str) -> tuple[str, str]:
        try:
            info = requests.post(
                f"{base}/api/call-tool",
                json={"tool_name": "get_device_info", "arguments": {"device": device}},
                timeout=12,
            ).json()
            bgp = requests.post(
                f"{base}/api/call-tool",
                json={"tool_name": "get_bgp_neighbors", "arguments": {"device": device}},
                timeout=12,
            ).json()
        except (requests.RequestException, ValueError):
            return device, "unreachable"
        return device, _device_line(info if isinstance(info, dict) else {}, bgp if isinstance(bgp, dict) else {})

    status: dict[str, str] = {}
    with ThreadPoolExecutor(max_workers=4) as pool:
        futures = [pool.submit(one, device) for device in devices]
        for future in as_completed(futures):
            device, line = future.result()
            status[device] = line
    return status


def ollama_dot(prompt: str, *, model: str, base_url: str) -> str:
    system = (
        "Produce a network topology as Graphviz DOT for Drawbridge. "
        "Output only the digraph, nothing else. "
        "Arrows point downstream (core at the tail, access at the head). "
        "One statement per device: id [kind=l3-switch, label=\"NAME\"]. "
        "kind is one of firewall, router, l3-switch, switch, server, wifi-ap, cloud. "
        "Links may carry speed=\"10G\". "
        "Do not set color, font, pos, width, or height."
    )
    response = requests.post(
        f"{base_url.rstrip('/')}/api/generate",
        json={
            "model": model,
            "system": system,
            "prompt": prompt,
            "stream": False,
            "options": {"temperature": 0.1, "num_predict": 1200},
        },
        timeout=180,
    )
    response.raise_for_status()
    data = response.json()
    if data.get("error"):
        raise RuntimeError(str(data["error"]))
    return extract_dot(str(data.get("response") or ""))
