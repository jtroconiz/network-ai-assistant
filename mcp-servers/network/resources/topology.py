"""
MCP Resource: Lab Topology

Provides the lab network topology information as a resource.
The AI can use this to understand what devices are available.
"""

import json
from helpers.constants import LAB_TOPOLOGY


def get_topology() -> str:
    """Returns the network-ai-lab lab topology information."""
    return json.dumps(LAB_TOPOLOGY, indent=2)


def register(mcp):
    """Register the topology resource with the MCP server."""
    mcp.resource("topology://lab")(get_topology)
