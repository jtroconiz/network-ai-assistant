"""
MCP Tool: Get Device Info

Retrieves basic information (hostname, version, uptime) from a network device.
Uses Netmiko SSH for direct device access.
"""

from typing import Dict, Any
from helpers.constants import VALID_DEVICES, DEVICE_TYPES, DEVICE_IPS
from helpers.netmiko_helpers import run_command


async def get_device_info(device: str) -> Dict[str, Any]:
    """
    Retrieve basic information from a network device.

    Args:
        device: Device name (spine1, spine2, leaf1, leaf2)

    Returns:
        Dictionary with hostname, version, uptime, device_type
    """
    if device not in VALID_DEVICES:
        return {"error": f"Invalid device '{device}'. Valid devices: {VALID_DEVICES}"}

    device_type = DEVICE_TYPES[device]

    try:
        if device_type in ("linux", "frr"):
            hostname_out = run_command(device, "hostname")
            version_out = run_command(device, "vtysh -c 'show version'")
            uptime_out = run_command(device, "uptime -s")
            return {
                "device": device,
                "ip": DEVICE_IPS[device],
                "hostname": hostname_out.strip(),
                "version": _parse_frr_version(version_out),
                "uptime_since": uptime_out.strip(),
                "device_type": "FRR",
            }
        elif device_type in ("ceos", "arista_eos"):
            version_out = run_command(device, "show version | json")
            import json
            try:
                data = json.loads(version_out)
            except json.JSONDecodeError:
                data = {}
            return {
                "device": device,
                "ip": DEVICE_IPS[device],
                "hostname": data.get("hostname", "unknown"),
                "model": data.get("modelName", "unknown"),
                "version": data.get("version", "unknown"),
                "uptime_seconds": data.get("uptime", 0),
                "serial_number": data.get("serialNumber", "unknown"),
                "device_type": "Arista cEOS",
            }
        else:
            version_out = run_command(device, "show version")
            return {
                "device": device,
                "ip": DEVICE_IPS[device],
                "version_output": version_out[:500],
                "device_type": device_type,
            }
    except Exception as e:
        return {"error": f"Failed to get info from {device}: {str(e)}"}


def _parse_frr_version(output: str) -> str:
    for line in output.splitlines():
        if "FRRouting" in line or "frr" in line.lower():
            return line.strip()
    return output.strip()[:100]


def register(mcp):
    """Register get_device_info tool with the MCP server."""
    mcp.tool()(get_device_info)
