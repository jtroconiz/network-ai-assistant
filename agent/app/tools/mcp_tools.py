"""
MCP-backed tools for the LangChain agent.

These tools proxy requests to the MCP server (nal-mcp container),
making MCP capabilities available to the LangChain ReAct agent.
"""

import os
import json
import requests
from langchain.tools import tool

MCP_BASE_URL = os.getenv("MCP_BASE_URL", "http://mcp:5000")


def _call_mcp_proxy(tool_name: str, params: dict) -> str:
    """Call an MCP tool through the MCP server REST API."""
    try:
        resp = requests.post(
            f"{MCP_BASE_URL}/api/call-tool",
            json={"tool_name": tool_name, "arguments": params},
            timeout=60,
        )
        resp.raise_for_status()
        result = json.dumps(resp.json(), indent=2)
        return result
    except requests.exceptions.ConnectionError as e:
        return f"ERROR: Cannot connect to MCP server at {MCP_BASE_URL}"
    except Exception as e:
        return f"ERROR calling MCP tool '{tool_name}': {str(e)}"


@tool
def get_device_info(device: str) -> str:
    """
    Get basic info (hostname, version, uptime) from a network device.

    Args:
        device: Device name (spine1, spine2, leaf1, leaf2)
    """
    return _call_mcp_proxy("get_device_info", {"device": device})


@tool
def get_interfaces(device: str) -> str:
    """
    Get interface status from a network device.

    Args:
        device: Device name (spine1, spine2, leaf1, leaf2)
    """
    return _call_mcp_proxy("get_interfaces", {"device": device})


@tool
def get_bgp_neighbors(device: str) -> str:
    """
    Get BGP neighbor status from a network device.

    Args:
        device: Device name (spine1, spine2, leaf1, leaf2)
    """
    return _call_mcp_proxy("get_bgp_neighbors", {"device": device})


@tool
def health_check_all() -> str:
    """Check health of all devices in the lab topology."""
    return _call_mcp_proxy("health_check_all", {})


@tool
def run_show_command(query: str) -> str:
    """
    Execute a safe read-only show command on a network device.
    Only show/display commands are allowed.

    Args:
        query: Device name followed by the show command, separated by a space.
               Format: "<device> <show command>"
               Examples:
                 "spine1 show version"
                 "leaf2 show ip route"
                 "spine2 show bgp summary"
    """
    parts = query.strip().split(None, 1)
    if len(parts) < 2:
        return "ERROR: Provide device and command. Example: 'spine1 show version'"
    device, command = parts[0], parts[1].strip().strip('"').strip("'")
    return _call_mcp_proxy("run_show_command", {"device": device, "command": command})


@tool
def generate_config(config_type: str, parameters: str) -> str:
    """
    Generate device config from Jinja2 templates. Does NOT apply it.

    Args:
        config_type: Template type (cisco_bgp, cisco_acl, cisco_eigrp, cisco_mpls,
                     cisco_nxos_bgp, cisco_nxos_vxlan, paloalto_security, checkpoint_policy)
        parameters: JSON string with template variables
    """
    try:
        params = json.loads(parameters)
    except json.JSONDecodeError:
        return "ERROR: parameters must be a valid JSON string"
    return _call_mcp_proxy("generate_config", {"config_type": config_type, "parameters": params})


MCP_TOOLS = [
    get_device_info,
    get_interfaces,
    get_bgp_neighbors,
    health_check_all,
    run_show_command,
    generate_config,
]
