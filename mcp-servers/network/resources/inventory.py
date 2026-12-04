"""
MCP Resource: Device Inventory

Provides the device inventory including IPs, types, credentials, and ASNs.
"""

import json
from helpers.constants import (
    VALID_DEVICES,
    DEVICE_IPS,
    DEVICE_TYPES,
    DEVICE_ASNS,
    DEVICE_USERNAME,
)


def get_inventory() -> str:
    """Returns the device inventory for the network-ai-lab lab."""
    inventory = {
        "total_devices": len(VALID_DEVICES),
        "username": DEVICE_USERNAME,
        "devices": {
            name: {
                "ip": DEVICE_IPS[name],
                "device_type": DEVICE_TYPES[name],
                "asn": DEVICE_ASNS.get(name, "N/A"),
                "role": "spine" if "spine" in name else "leaf",
            }
            for name in VALID_DEVICES
        },
    }
    return json.dumps(inventory, indent=2)


def register(mcp):
    """Register the inventory resource with the MCP server."""
    mcp.resource("inventory://devices")(get_inventory)
