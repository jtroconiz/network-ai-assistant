#!/usr/bin/env python3
"""
network-ai-lab - Network Operations MCP Server

FastMCP server with auto-discovery of tools and resources for network
automation, monitoring, and configuration management.

Serves both MCP SSE transport (for Cursor / Claude Desktop) and a REST API
(for FastAPI backend / LangChain agent) on a single port (default 5000).

Endpoints:
    GET  /sse               MCP SSE stream (for mcp-remote / Cursor)
    POST /messages/          MCP message endpoint (SSE transport)
    GET  /api/tools          List available tools
    POST /api/call-tool      Call a tool by name
    GET  /api/resources/{n}  Read a resource
    GET  /health             Health check
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

try:
    from mcp.server.fastmcp import FastMCP
except ModuleNotFoundError:
    from fastmcp import FastMCP

mcp = FastMCP("network-ai-lab Network Operations")


# ── Auto-discovery ───────────────────────────────────────────────────────────

print("\n=== Registering MCP Components ===")

print("\nTools:")
from tools import register_all_tools
registered_tools = register_all_tools(mcp)

print("\nResources:")
from resources import register_all_resources
registered_resources = register_all_resources(mcp)

print(f"\n=== Registration Complete ===")
print(f"Tools: {len(registered_tools)}, Resources: {len(registered_resources)}")
print()


# ── Prompts ──────────────────────────────────────────────────────────────────

@mcp.prompt()
def troubleshoot_bgp(device: str) -> str:
    """
    Generate a troubleshooting workflow for BGP issues.

    Args:
        device: Device name to troubleshoot (e.g., 'spine1')
    """
    from helpers.constants import DEVICE_IPS
    device_list = "\n".join(f"- {n}: {ip}" for n, ip in DEVICE_IPS.items())
    return f"""Help me troubleshoot BGP on {device}.

Please follow these steps:
1. Use get_device_info() to verify the device is responding
2. Use get_interfaces() to check interface status
3. Use get_bgp_neighbors() to check BGP peer state
4. Analyze the results:
   - Are all interfaces up?
   - Are BGP peers established?
   - Are prefixes being exchanged?
5. Suggest next steps based on findings

Device mapping:
{device_list}
"""


@mcp.prompt()
def network_health_report() -> str:
    """Generate a full network health report for the lab."""
    return """Generate a comprehensive health report for the network-ai-lab lab:

1. Run health_check_all() to get device status overview
2. For any device that is up, check get_bgp_neighbors() for BGP state
3. Summarize:
   - Overall health status
   - Per-device status
   - BGP peering health
   - Any issues found and recommended actions
"""


# ── REST API (for backend / LangChain integration) ───────────────────────────

import asyncio
import json
import importlib
from fastapi import FastAPI
from pydantic import BaseModel
import uvicorn

api = FastAPI(title="network-ai-lab MCP Network API", version="1.0.0")

_tool_registry = {}


def _discover_tool_functions():
    """Build a registry of tool_name -> async function from the tools/ directory."""
    tools_dir = Path(__file__).parent / "tools"
    for tool_file in sorted(tools_dir.glob("*.py")):
        module_name = tool_file.stem
        if module_name.startswith("_") or module_name == "__init__":
            continue
        try:
            module = importlib.import_module(f"tools.{module_name}")
            for attr_name in dir(module):
                obj = getattr(module, attr_name)
                if callable(obj) and asyncio.iscoroutinefunction(obj) and not attr_name.startswith("_"):
                    _tool_registry[attr_name] = obj
        except Exception:
            pass


_discover_tool_functions()


class ToolCallRequest(BaseModel):
    tool_name: str
    arguments: dict = {}


@api.get("/api/tools")
def list_tools():
    return {
        "tools": [
            {"name": name, "doc": (fn.__doc__ or "").strip()[:200]}
            for name, fn in _tool_registry.items()
        ]
    }


@api.post("/api/call-tool")
async def call_tool(req: ToolCallRequest):
    fn = _tool_registry.get(req.tool_name)
    if not fn:
        return {"error": f"Unknown tool '{req.tool_name}'. Available: {list(_tool_registry.keys())}"}
    try:
        result = await fn(**req.arguments)
        return result
    except Exception as e:
        return {"error": str(e)}


@api.get("/api/resources/{resource_name}")
def read_resource(resource_name: str):
    """Read a resource by short name (topology, inventory)."""
    try:
        module = importlib.import_module(f"resources.{resource_name}")
        for attr_name in dir(module):
            obj = getattr(module, attr_name)
            if callable(obj) and not attr_name.startswith("_") and attr_name != "register":
                data = obj()
                return json.loads(data) if isinstance(data, str) else data
        return {"error": f"No resource function found in {resource_name}"}
    except ModuleNotFoundError:
        return {"error": f"Resource '{resource_name}' not found"}


@api.get("/health")
def health():
    return {"status": "ok", "tools": len(_tool_registry), "resources": len(registered_resources)}


# ── Combined ASGI App (MCP SSE + REST on single port) ────────────────────────

from starlette.applications import Starlette
from starlette.routing import Route, Mount

try:
    from mcp.server.sse import SseServerTransport
except ImportError:
    SseServerTransport = None

_mcp_server = getattr(mcp, "_mcp_server", None) or getattr(mcp, "server", None)

if SseServerTransport and _mcp_server:
    _sse = SseServerTransport("/messages/")

    async def _handle_sse(request):
        async with _sse.connect_sse(
            request.scope, request.receive, request._send
        ) as (read_stream, write_stream):
            await _mcp_server.run(
                read_stream,
                write_stream,
                _mcp_server.create_initialization_options(),
            )

    app = Starlette(
        routes=[
            Route("/sse", endpoint=_handle_sse),
            Mount("/messages/", app=_sse.handle_post_message),
            Mount("/", app=api),
        ],
    )
    print("SSE transport enabled at /sse")
else:
    app = api
    print("WARNING: SSE transport unavailable, running REST-only mode")


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=5000)
