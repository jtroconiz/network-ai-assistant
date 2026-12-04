"""
Netmiko connection helpers for MCP tools.

Provides a connection factory and safe command runner for network devices.
"""

from netmiko import ConnectHandler
from helpers.constants import (
    DEVICE_IPS,
    DEVICE_TYPES,
    DEVICE_USERNAME,
    DEVICE_PASSWORD,
    NETMIKO_DEVICE_TYPE_MAP,
    VALID_DEVICES,
)


def get_connection(device: str) -> ConnectHandler:
    """Create a Netmiko connection to a lab device."""
    if device not in VALID_DEVICES:
        raise ValueError(f"Invalid device '{device}'. Valid: {VALID_DEVICES}")

    if not DEVICE_PASSWORD:
        raise ValueError("Set DEVICE_PASSWORD in the local environment before connecting.")

    device_type = NETMIKO_DEVICE_TYPE_MAP.get(DEVICE_TYPES[device], "linux")

    conn_params = {
        "device_type": device_type,
        "host": DEVICE_IPS[device],
        "username": DEVICE_USERNAME,
        "password": DEVICE_PASSWORD,
        "timeout": 30,
        "conn_timeout": 30,
        "auth_timeout": 30,
        "banner_timeout": 30,
        "fast_cli": False,
    }

    return ConnectHandler(**conn_params)


def run_command(device: str, command: str) -> str:
    """Run a single command on a device and return the output."""
    conn = get_connection(device)
    try:
        output = conn.send_command(command, read_timeout=30)
        return output
    finally:
        conn.disconnect()


SAFE_COMMAND_PREFIXES = ("show ", "display ", "get ", "ping ", "traceroute ")


def is_safe_command(command: str) -> bool:
    """Check if a command is read-only (safe to execute)."""
    return command.strip().lower().startswith(SAFE_COMMAND_PREFIXES)
