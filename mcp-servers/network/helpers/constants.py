"""
Shared constants for MCP tools.

Device inventory, credentials, and topology metadata for the network-ai-lab cEOS lab.
Lab metadata is loaded from topology/profiles/lab.json when available.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Any

DEVICE_USERNAME = os.getenv("DEVICE_USERNAME", "admin")
DEVICE_PASSWORD = os.getenv("DEVICE_PASSWORD", "")

LAB_TYPE = os.getenv("LAB_TYPE", "ceos")

_default_type = "ceos" if LAB_TYPE == "ceos" else "linux"

NETMIKO_DEVICE_TYPE_MAP = {
    "linux": "linux",
    "frr": "linux",
    "ceos": "arista_eos",
    "arista_eos": "arista_eos",
    "cisco_ios": "cisco_ios",
    "cisco_nxos": "cisco_nxos",
}


def _load_lab_inventory() -> dict[str, Any] | None:
    roots = [
        Path(os.environ.get("TOPOLOGY_ROOT", "/app/topology")),
        Path(__file__).resolve().parent.parent.parent.parent / "topology",
    ]
    for root in roots:
        path = root / "profiles" / "lab.json"
        if path.is_file():
            with path.open(encoding="utf-8") as f:
                return json.load(f)
    # Inline loader fallback
    try:
        repo = Path(__file__).resolve().parents[3]
        if str(repo) not in sys.path:
            sys.path.insert(0, str(repo))
        from topology.inventory_loader import load_inventory_dict

        return load_inventory_dict("lab")
    except Exception:
        return None


def _build_from_inventory(inv: dict[str, Any]) -> tuple[dict, dict, dict, dict]:
    device_ips: dict[str, str] = {}
    device_types: dict[str, str] = {}
    device_asns: dict[str, int] = {}
    devices_out: list[dict[str, Any]] = []
    links_out: list[dict[str, str]] = []

    for d in inv.get("devices", []):
        name = d["name"]
        ip = d.get("mgmt_ip")
        if not ip:
            continue
        device_ips[name] = os.getenv(f"{name.upper()}_IP", ip)
        device_types[name] = os.getenv(f"{name.upper()}_TYPE", _default_type)
        if d.get("asn") is not None:
            device_asns[name] = int(d["asn"])
        devices_out.append({
            "name": name,
            "role": d.get("role", "unknown"),
            "ip": device_ips[name],
            "asn": device_asns.get(name),
            "device_type": device_types[name],
        })

    for lk in inv.get("links", []):
        if lk.get("layer") != "physical":
            continue
        links_out.append({
            "a": f"{lk['from_device']}:{lk['from_port']}",
            "b": f"{lk['to_device']}:{lk['to_port']}",
        })

    lab_topology = {
        "lab_name": inv.get("meta", {}).get("name", "network-ai-lab"),
        "description": inv.get("meta", {}).get("description", "Spine-leaf lab"),
        "lab_type": LAB_TYPE,
        "devices": devices_out,
        "links": links_out,
    }
    return device_ips, device_types, device_asns, lab_topology


_inv = _load_lab_inventory()

if _inv and _inv.get("devices"):
    DEVICE_IPS, DEVICE_TYPES, DEVICE_ASNS, LAB_TOPOLOGY = _build_from_inventory(_inv)
else:
    DEVICE_IPS = {
        "spine1": os.getenv("SPINE1_IP", "172.20.30.11"),
        "spine2": os.getenv("SPINE2_IP", "172.20.30.12"),
        "leaf1": os.getenv("LEAF1_IP", "172.20.30.21"),
        "leaf2": os.getenv("LEAF2_IP", "172.20.30.22"),
    }
    DEVICE_TYPES = {
        "spine1": os.getenv("SPINE1_TYPE", _default_type),
        "spine2": os.getenv("SPINE2_TYPE", _default_type),
        "leaf1": os.getenv("LEAF1_TYPE", _default_type),
        "leaf2": os.getenv("LEAF2_TYPE", _default_type),
    }
    DEVICE_ASNS = {
        "spine1": 65001,
        "spine2": 65002,
        "leaf1": 65011,
        "leaf2": 65012,
    }
    LAB_TOPOLOGY = {
        "lab_name": "network-ai-lab",
        "description": "Spine-leaf topology with 2 spines and 2 leaves running BGP",
        "lab_type": LAB_TYPE,
        "devices": [
            {
                "name": name,
                "role": "spine" if "spine" in name else "leaf",
                "ip": DEVICE_IPS[name],
                "asn": DEVICE_ASNS[name],
                "device_type": DEVICE_TYPES[name],
            }
            for name in DEVICE_IPS
        ],
        "links": [
            {"a": "spine1:eth1", "b": "leaf1:eth1"},
            {"a": "spine1:eth2", "b": "leaf2:eth1"},
            {"a": "spine2:eth1", "b": "leaf1:eth2"},
            {"a": "spine2:eth2", "b": "leaf2:eth2"},
            {"a": "spine1:eth3", "b": "spine2:eth3"},
            {"a": "leaf1:eth3", "b": "leaf2:eth3"},
        ],
    }

VALID_DEVICES = list(DEVICE_IPS.keys())

IP_TO_DEVICE = {ip: name for name, ip in DEVICE_IPS.items()}
