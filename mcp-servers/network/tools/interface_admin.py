"""
MCP Tools: Interface Shutdown / No Shutdown

Allows shutting down and re-enabling interfaces on lab devices.
Useful for simulating failures (e.g., breaking BGP peerings) during demos.

Arista cEOS interface naming: Ethernet1, Ethernet2, Ethernet3, etc.

Lab topology reference:
    spine1:Ethernet1 ↔ leaf1:Ethernet1
    spine1:Ethernet2 ↔ leaf2:Ethernet1
    spine2:Ethernet1 ↔ leaf1:Ethernet2
    spine2:Ethernet2 ↔ leaf2:Ethernet2
    spine1:Ethernet3 ↔ spine2:Ethernet3
    leaf1:Ethernet3  ↔ leaf2:Ethernet3
"""

from typing import Dict, Any
from helpers.constants import VALID_DEVICES, DEVICE_IPS
from helpers.netmiko_helpers import get_connection, run_command


async def shutdown_interface(device: str, interface: str) -> Dict[str, Any]:
    """
    Shutdown an interface on a lab device (simulates a link failure).

    Args:
        device: Device name (spine1, spine2, leaf1, leaf2)
        interface: Interface name (e.g., 'Ethernet1', 'Ethernet2')

    Returns:
        Dictionary with result and interface status after change
    """
    if device not in VALID_DEVICES:
        return {"error": f"Invalid device '{device}'. Valid devices: {VALID_DEVICES}"}

    interface = _normalize_interface(interface)

    try:
        conn = get_connection(device)
        try:
            conn.enable()
            output = conn.send_config_set(
                [f"interface {interface}", "shutdown"],
                read_timeout=30,
                cmd_verify=False,
            )
        finally:
            conn.disconnect()

        status = run_command(device, f"show interfaces {interface} status")

        return {
            "device": device,
            "interface": interface,
            "action": "shutdown",
            "success": True,
            "config_output": output.strip(),
            "current_status": status.strip(),
        }
    except Exception as e:
        return {"error": f"Failed to shutdown {interface} on {device}: {str(e)}"}


async def no_shutdown_interface(device: str, interface: str) -> Dict[str, Any]:
    """
    Re-enable (no shutdown) an interface on a lab device.

    Args:
        device: Device name (spine1, spine2, leaf1, leaf2)
        interface: Interface name (e.g., 'Ethernet1', 'Ethernet2')

    Returns:
        Dictionary with result and interface status after change
    """
    if device not in VALID_DEVICES:
        return {"error": f"Invalid device '{device}'. Valid devices: {VALID_DEVICES}"}

    interface = _normalize_interface(interface)

    try:
        conn = get_connection(device)
        try:
            conn.enable()
            output = conn.send_config_set(
                [f"interface {interface}", "no shutdown"],
                read_timeout=30,
                cmd_verify=False,
            )
        finally:
            conn.disconnect()

        status = run_command(device, f"show interfaces {interface} status")

        return {
            "device": device,
            "interface": interface,
            "action": "no shutdown",
            "success": True,
            "config_output": output.strip(),
            "current_status": status.strip(),
        }
    except Exception as e:
        return {"error": f"Failed to enable {interface} on {device}: {str(e)}"}


def _normalize_interface(interface: str) -> str:
    """Normalize shorthand interface names to full Arista format."""
    mapping = {
        "eth": "Ethernet",
        "et": "Ethernet",
        "lo": "Loopback",
        "ma": "Management",
    }
    lower = interface.lower()
    for short, full in mapping.items():
        if lower.startswith(short) and not lower.startswith(full.lower()):
            return full + interface[len(short):]
    return interface


def register(mcp):
    """Register interface admin tools with the MCP server."""
    mcp.tool()(shutdown_interface)
    mcp.tool()(no_shutdown_interface)
