"""Load simulated Azure cloud inventory and expose as pandas DataFrames."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

import pandas as pd

_CLOUD_FILE = "cloud/azure_demo.json"


def _cloud_root() -> Path:
    env_root = os.environ.get("TOPOLOGY_ROOT")
    if env_root:
        return Path(env_root)
    here = Path(__file__).resolve().parent
    for candidate in (
        Path("/app/topology"),
        here / "topology",
        here.parent.parent / "topology",
    ):
        if (candidate / "cloud").is_dir():
            return candidate
    return here.parent.parent / "topology"


def load_cloud_inventory() -> dict[str, Any]:
    path = _cloud_root() / _CLOUD_FILE
    if not path.is_file():
        raise FileNotFoundError(f"Cloud inventory not found: {path}")
    with path.open(encoding="utf-8") as f:
        return json.load(f)


def vms_dataframe(inv: dict[str, Any] | None = None) -> pd.DataFrame:
    inv = inv or load_cloud_inventory()
    rows = []
    for vm in inv.get("virtual_machines", []):
        rows.append({
            "name": vm["name"],
            "resource_group": vm["resource_group"],
            "location": vm["location"],
            "size": vm["size"],
            "power_state": vm["power_state"],
            "provisioning_state": vm.get("provisioning_state", ""),
            "os": vm.get("os", ""),
            "nic_count": len(vm.get("nics", [])),
        })
    return pd.DataFrame(rows)


def nics_dataframe(inv: dict[str, Any] | None = None) -> pd.DataFrame:
    inv = inv or load_cloud_inventory()
    rows = []
    for vm in inv.get("virtual_machines", []):
        for nic in vm.get("nics", []):
            rows.append({
                "vm_name": vm["name"],
                "resource_group": vm["resource_group"],
                "nic_name": nic["name"],
                "private_ip": nic.get("private_ip") or "—",
                "public_ip": nic.get("public_ip") or "—",
                "subnet": nic.get("subnet", ""),
                "nsg": nic.get("nsg", ""),
            })
    return pd.DataFrame(rows)


def nsgs_dataframe(inv: dict[str, Any] | None = None) -> pd.DataFrame:
    inv = inv or load_cloud_inventory()
    rows = []
    for nsg in inv.get("network_security_groups", []):
        associated = nsg.get("associated_nics") or []
        rows.append({
            "name": nsg["name"],
            "resource_group": nsg["resource_group"],
            "location": nsg.get("location", ""),
            "rules_count": nsg.get("rules_count", 0),
            "associated_nics": ", ".join(associated),
            "nic_count": len(associated),
        })
    return pd.DataFrame(rows)
