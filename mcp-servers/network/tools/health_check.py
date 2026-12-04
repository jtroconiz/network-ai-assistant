"""
MCP Tool: Health Check

Checks the health of all network devices in the lab topology.
"""

import asyncio
from typing import Dict, Any
from tools.get_device_info import get_device_info
from helpers.constants import VALID_DEVICES


async def health_check_all() -> Dict[str, Any]:
    """
    Check health of all devices in the topology.

    Returns:
        Dictionary with health summary and per-device status
    """
    results = await asyncio.gather(
        *[get_device_info(device) for device in VALID_DEVICES]
    )

    devices = {}
    healthy_count = 0

    for device, result in zip(VALID_DEVICES, results):
        if "error" in result:
            devices[device] = {"status": "unreachable", "error": result["error"]}
        else:
            devices[device] = {
                "status": "ok",
                "version": result.get("version", "unknown"),
                "device_type": result.get("device_type", "unknown"),
            }
            healthy_count += 1

    total = len(VALID_DEVICES)
    unhealthy_count = total - healthy_count

    if unhealthy_count == 0:
        status = "healthy"
    elif unhealthy_count > total / 2:
        status = "critical"
    else:
        status = "degraded"

    return {
        "total_devices": total,
        "healthy": healthy_count,
        "unhealthy": unhealthy_count,
        "status": status,
        "devices": devices,
    }


def register(mcp):
    """Register health_check_all tool with the MCP server."""
    mcp.tool()(health_check_all)
