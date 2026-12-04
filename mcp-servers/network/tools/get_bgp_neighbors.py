"""
MCP Tool: Get BGP Neighbors

Retrieves BGP neighbor status from a network device via Netmiko SSH.
"""

from typing import Dict, Any
from helpers.constants import VALID_DEVICES, DEVICE_TYPES, DEVICE_IPS
from helpers.netmiko_helpers import run_command


async def get_bgp_neighbors(device: str) -> Dict[str, Any]:
    """
    Retrieve BGP neighbor status from a network device.

    Args:
        device: Device name (spine1, spine2, leaf1, leaf2)

    Returns:
        Dictionary with BGP neighbor information
    """
    if device not in VALID_DEVICES:
        return {"error": f"Invalid device '{device}'. Valid devices: {VALID_DEVICES}"}

    device_type = DEVICE_TYPES[device]

    try:
        if device_type in ("linux", "frr"):
            summary = run_command(device, "vtysh -c 'show bgp summary'")
            neighbors = run_command(device, "vtysh -c 'show bgp neighbors'")
            return {
                "device": device,
                "ip": DEVICE_IPS[device],
                "bgp_summary": summary,
                "bgp_neighbors_detail": neighbors[:3000],
            }
        elif device_type in ("ceos", "arista_eos"):
            output = run_command(device, "show bgp summary | json")
            import json
            try:
                data = json.loads(output)
            except json.JSONDecodeError:
                return {"device": device, "raw_output": output[:1000]}

            vrf_data = data.get("vrfs", {}).get("default", {})
            peers = vrf_data.get("peers", {})

            neighbors = {}
            for peer_ip, peer_data in peers.items():
                neighbors[peer_ip] = {
                    "remote_asn": peer_data.get("asn", "unknown"),
                    "state": peer_data.get("peerState", "unknown"),
                    "prefixes_received": peer_data.get("prefixReceived", 0),
                }

            return {
                "device": device,
                "router_id": vrf_data.get("routerId", "unknown"),
                "local_asn": vrf_data.get("asn", "unknown"),
                "neighbor_count": len(neighbors),
                "neighbors": neighbors,
            }
        else:
            output = run_command(device, "show bgp summary")
            return {"device": device, "raw_output": output[:2000]}
    except Exception as e:
        return {"error": f"Failed to get BGP neighbors from {device}: {str(e)}"}


def register(mcp):
    """Register get_bgp_neighbors tool with the MCP server."""
    mcp.tool()(get_bgp_neighbors)
