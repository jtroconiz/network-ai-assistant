"""
MCP Tool: Run Show Command

Executes a safe (read-only) show command on a network device.
Only commands starting with whitelisted prefixes are allowed.
"""

from typing import Dict, Any
from helpers.constants import VALID_DEVICES, DEVICE_TYPES, DEVICE_IPS
from helpers.netmiko_helpers import run_command, is_safe_command, SAFE_COMMAND_PREFIXES


async def run_show_command(device: str, command: str) -> Dict[str, Any]:
    """
    Execute a safe show/display command on a network device.

    Only read-only commands are allowed (show, display, get, ping, traceroute).

    Args:
        device: Device name (spine1, spine2, leaf1, leaf2)
        command: The show command to execute (e.g. 'show ip route', 'show bgp summary')

    Returns:
        Dictionary with the command output
    """
    if device not in VALID_DEVICES:
        return {"error": f"Invalid device '{device}'. Valid devices: {VALID_DEVICES}"}

    if not is_safe_command(command):
        return {
            "error": f"Command not allowed. Only these prefixes are permitted: "
                     f"{SAFE_COMMAND_PREFIXES}"
        }

    device_type = DEVICE_TYPES[device]

    try:
        if device_type in ("linux", "frr"):
            actual_cmd = f"vtysh -c '{command}'"
        else:
            actual_cmd = command

        output = run_command(device, actual_cmd)
        return {
            "device": device,
            "ip": DEVICE_IPS[device],
            "command": command,
            "output": output,
        }
    except Exception as e:
        return {"error": f"Failed to run '{command}' on {device}: {str(e)}"}


def register(mcp):
    """Register run_show_command tool with the MCP server."""
    mcp.tool()(run_show_command)
