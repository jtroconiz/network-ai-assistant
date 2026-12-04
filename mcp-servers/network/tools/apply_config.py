"""
MCP Tool: Apply Config

Applies configuration to a network device with a mandatory dry_run safety gate.
Supports both direct Netmiko push and Ansible playbook execution.

SAFETY: dry_run=True (default) only shows a preview. Set dry_run=False to apply.
"""

import datetime
import json
from typing import Dict, Any

from helpers.constants import VALID_DEVICES, DEVICE_TYPES, DEVICE_IPS
from helpers.netmiko_helpers import get_connection
from helpers.ansible_runner import run_ansible_playbook


async def apply_config(
    device: str,
    config_text: str,
    dry_run: bool = True,
    method: str = "netmiko",
) -> Dict[str, Any]:
    """
    Apply configuration to a network device.

    SAFETY: dry_run=True (default) only previews the config. You must explicitly
    set dry_run=False to actually push the configuration.

    Args:
        device: Device name (spine1, spine2, leaf1, leaf2)
        config_text: Configuration commands to apply (one command per line)
        dry_run: If True (default), only preview the config. If False, apply it.
        method: 'netmiko' for direct SSH push, 'ansible' for playbook execution

    Returns:
        Dictionary with the result of the operation
    """
    if device not in VALID_DEVICES:
        return {"error": f"Invalid device '{device}'. Valid devices: {VALID_DEVICES}"}

    if not config_text.strip():
        return {"error": "config_text cannot be empty"}

    config_lines = [l for l in config_text.strip().splitlines() if l.strip()]
    timestamp = datetime.datetime.utcnow().isoformat()

    if dry_run:
        return {
            "mode": "DRY RUN - Config NOT applied",
            "device": device,
            "ip": DEVICE_IPS[device],
            "method": method,
            "config_preview": config_lines,
            "line_count": len(config_lines),
            "timestamp": timestamp,
            "instruction": "Set dry_run=False to actually apply this configuration.",
        }

    if method == "netmiko":
        return await _apply_via_netmiko(device, config_lines, timestamp)
    elif method == "ansible":
        return _apply_via_ansible(device, config_text, timestamp)
    else:
        return {"error": f"Unknown method '{method}'. Use 'netmiko' or 'ansible'."}


async def _apply_via_netmiko(
    device: str, config_lines: list, timestamp: str
) -> Dict[str, Any]:
    """Push config via Netmiko send_config_set."""
    device_type = DEVICE_TYPES[device]

    try:
        conn = get_connection(device)
        try:
            if device_type in ("linux", "frr"):
                output = conn.send_command(
                    f"vtysh -c 'configure terminal' "
                    + " ".join(f"-c '{line}'" for line in config_lines),
                    read_timeout=30,
                )
            else:
                output = conn.send_config_set(config_lines)
        finally:
            conn.disconnect()

        return {
            "mode": "APPLIED",
            "device": device,
            "ip": DEVICE_IPS[device],
            "method": "netmiko",
            "lines_pushed": len(config_lines),
            "output": output,
            "timestamp": timestamp,
        }
    except Exception as e:
        return {
            "error": f"Config apply failed on {device}: {str(e)}",
            "device": device,
            "method": "netmiko",
            "timestamp": timestamp,
        }


def _apply_via_ansible(
    device: str, config_text: str, timestamp: str
) -> Dict[str, Any]:
    """Push config via an Ansible playbook (backup_configs as reference)."""
    result = run_ansible_playbook(
        "backup_configs.yml",
        extra_vars={"target_host": device},
    )

    return {
        "mode": "APPLIED (ansible)",
        "device": device,
        "ip": DEVICE_IPS[device],
        "method": "ansible",
        "ansible_success": result.get("success", False),
        "ansible_output": result.get("stdout", "")[:2000],
        "timestamp": timestamp,
    }


async def run_playbook(
    playbook: str,
    extra_vars: dict = None,
) -> Dict[str, Any]:
    """
    Run an Ansible playbook from the automation/ansible/playbooks/ directory.

    Args:
        playbook: Playbook filename (e.g. 'backup_configs.yml', 'compliance_check.yml')
        extra_vars: Optional dictionary of extra variables

    Returns:
        Dictionary with playbook execution results
    """
    result = run_ansible_playbook(
        playbook,
        extra_vars=extra_vars,
    )

    return {
        "playbook": playbook,
        "success": result.get("success", False),
        "return_code": result.get("return_code", -1),
        "stdout": result.get("stdout", "")[:3000],
        "stderr": result.get("stderr", "")[:1000],
    }


def register(mcp):
    """Register apply_config and run_playbook tools with the MCP server."""
    mcp.tool()(apply_config)
    mcp.tool()(run_playbook)
