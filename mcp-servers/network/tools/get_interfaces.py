"""
MCP Tool: Get Interfaces

Retrieves interface status from a network device via Netmiko SSH.
"""

from typing import Dict, Any
from helpers.constants import VALID_DEVICES, DEVICE_TYPES, DEVICE_IPS
from helpers.netmiko_helpers import run_command


async def get_interfaces(device: str) -> Dict[str, Any]:
    """
    Get status of all interfaces on a device.

    Args:
        device: Device name (spine1, spine2, leaf1, leaf2)

    Returns:
        Dictionary with interface names and their status
    """
    if device not in VALID_DEVICES:
        return {"error": f"Invalid device '{device}'. Valid devices: {VALID_DEVICES}"}

    device_type = DEVICE_TYPES[device]

    try:
        if device_type in ("linux", "frr"):
            output = run_command(device, "vtysh -c 'show interface brief'")
            iface_out = run_command(device, "ip -br addr")
            return {
                "device": device,
                "ip": DEVICE_IPS[device],
                "frr_interfaces": output,
                "linux_interfaces": iface_out,
            }
        elif device_type in ("ceos", "arista_eos"):
            output = run_command(device, "show interfaces status | json")
            import json
            try:
                data = json.loads(output)
            except json.JSONDecodeError:
                return {"device": device, "raw_output": output[:1000]}

            interface_statuses = data.get("interfaceStatuses", {})
            interfaces = {}
            for name, info in interface_statuses.items():
                interfaces[name] = {
                    "status": info.get("linkStatus", "unknown"),
                    "description": info.get("description", ""),
                    "line_protocol": info.get("lineProtocolStatus", "unknown"),
                }
            return {
                "device": device,
                "interface_count": len(interfaces),
                "interfaces": interfaces,
            }
        else:
            output = run_command(device, "show interfaces status")
            return {"device": device, "raw_output": output[:2000]}
    except Exception as e:
        return {"error": f"Failed to get interfaces from {device}: {str(e)}"}


def register(mcp):
    """Register get_interfaces tool with the MCP server."""
    mcp.tool()(get_interfaces)
