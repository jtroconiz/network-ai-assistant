"""
Demo network data derived from topology inventory profiles.

Device inventory and routing tables come from topology/profiles/*.json.
Metrics, syslog, firewall sessions, MPLS/EIGRP extras are simulated telemetry.
"""

from __future__ import annotations

import random
import sys
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

import pandas as pd

# inventory_loader.py is copied next to this module in Docker; fall back to repo topology/
try:
    from inventory_loader import get_profile, load_inventory_dict, normalize_profile
except ImportError:
    _repo_topo = Path(__file__).resolve().parent.parent.parent / "topology"
    sys.path.insert(0, str(_repo_topo.parent))
    from topology.inventory_loader import get_profile, load_inventory_dict, normalize_profile  # type: ignore[no-redef]


def _inv(profile: str | None = None) -> dict[str, Any]:
    return load_inventory_dict(profile or get_profile())


def _device_by_name(inv: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {d["name"]: d for d in inv.get("devices", [])}


def _site_name(inv: dict[str, Any], site_id: str) -> str:
    for s in inv.get("sites", []):
        if s["id"] == site_id:
            return s.get("name", site_id)
    return site_id


def _parse_platform(platform: str | None) -> tuple[str, str]:
    if not platform:
        return "Unknown", ""
    if "(" in platform and platform.endswith(")"):
        base, _, rest = platform.partition("(")
        return base.strip(), rest.rstrip(")").strip()
    parts = platform.split(None, 1)
    return parts[0], parts[1] if len(parts) > 1 else ""


def generate_device_inventory(profile: str | None = None) -> pd.DataFrame:
    inv = _inv(profile)
    rows = []
    for d in inv.get("devices", []):
        vendor, os_ver = _parse_platform(d.get("platform"))
        status = d.get("status", "active")
        rows.append({
            "hostname": d["name"],
            "ip": d.get("mgmt_ip") or "",
            "vendor": vendor,
            "model": vendor,
            "os": os_ver or d.get("platform", ""),
            "role": d.get("role", "").replace("_", " ").title(),
            "site": _site_name(inv, d.get("site_id", "")),
            "status": status.title() if isinstance(status, str) else status,
            "uptime_days": random.randint(30, 300),
        })
    return pd.DataFrame(rows)


def _routing_links(inv: dict[str, Any], protocol: str) -> list[dict[str, Any]]:
    return [
        lk for lk in inv.get("links", [])
        if lk.get("layer") == "routing_protocol" and lk.get("protocol") == protocol
    ]


def generate_bgp_neighbors(profile: str | None = None) -> pd.DataFrame:
    inv = _inv(profile)
    by_name = _device_by_name(inv)
    rows = []
    states = ["Established", "Established", "Established", "Idle", "Active"]
    for lk in _routing_links(inv, "bgp"):
        local = by_name.get(lk["from_device"])
        remote = by_name.get(lk["to_device"])
        if not local or not remote:
            continue
        remote_as = remote.get("asn") or 0
        state = random.choice(states)
        rows.append({
            "device": local["name"],
            "neighbor": remote.get("mgmt_ip") or f"10.0.0.{random.randint(1, 254)}",
            "remote_as": remote_as,
            "description": lk.get("notes") or f"BGP to {remote['name']}",
            "state": state,
            "uptime_days": random.randint(5, 90) if state == "Established" else 0,
            "prefixes_received": random.randint(10, 500) if state == "Established" else 0,
            "prefixes_sent": random.randint(5, 120) if state == "Established" else 0,
        })
    if not rows and profile != "lab":
        return _legacy_bgp_fallback()
    return pd.DataFrame(rows)


def _legacy_bgp_fallback() -> pd.DataFrame:
    """Minimal fallback if inventory has no BGP links."""
    return pd.DataFrame(columns=[
        "device", "neighbor", "remote_as", "description", "state",
        "uptime_days", "prefixes_received", "prefixes_sent",
    ])


def generate_ospf_neighbors(profile: str | None = None) -> pd.DataFrame:
    inv = _inv(profile)
    by_name = _device_by_name(inv)
    rows = []
    for lk in _routing_links(inv, "ospf"):
        local = by_name.get(lk["from_device"])
        remote = by_name.get(lk["to_device"])
        if not local or not remote:
            continue
        area = "0.0.0.0"
        if lk.get("notes") and "area" in lk["notes"].lower():
            area = lk["notes"].split()[-1]
        state = random.choice(["FULL/DR", "FULL/BDR", "FULL/DROTHER", "DOWN/DROTHER"])
        rows.append({
            "device": local["name"],
            "neighbor_id": remote.get("mgmt_ip") or remote["name"],
            "neighbor_ip": remote.get("mgmt_ip") or "10.0.0.1",
            "area": area,
            "interface": lk.get("from_port", ""),
            "state": state,
            "priority": random.choice([0, 1]),
            "dead_timer_sec": random.randint(30, 40) if "FULL" in state else 0,
            "uptime": f"{random.randint(0, 5)}d{random.randint(0, 23)}h",
            "lsa_count": random.randint(0, 50),
        })
    return pd.DataFrame(rows)


def generate_eigrp_neighbors(profile: str | None = None) -> pd.DataFrame:
    if normalize_profile(profile or get_profile()) == "lab":
        return pd.DataFrame(columns=[
            "device", "neighbor", "neighbor_id", "interface", "hold_time_sec", "uptime",
            "srtt_ms", "rto_ms", "queue_count", "seq_num", "as_number", "state",
        ])
    inv = _inv(profile)
    devices = [d["name"] for d in inv.get("devices", []) if "core" in d.get("role", "") or "dist" in d.get("role", "")]
    rows = []
    for i, dev in enumerate(devices[:4]):
        state = "Up" if i < 3 else "Down"
        rows.append({
            "device": dev,
            "neighbor": f"10.1.{i}.2",
            "neighbor_id": f"10.255.0.{i + 1}",
            "interface": "GigabitEthernet0/0/0",
            "hold_time_sec": random.randint(10, 14) if state == "Up" else 0,
            "uptime": f"1d05h" if state == "Up" else "0d00h",
            "srtt_ms": random.randint(2, 8),
            "rto_ms": 200,
            "queue_count": 0 if state == "Up" else random.randint(2, 8),
            "seq_num": random.randint(50, 200) if state == "Up" else 0,
            "as_number": 100,
            "state": state,
        })
    return pd.DataFrame(rows)


def generate_eigrp_topology(profile: str | None = None) -> pd.DataFrame:
    if normalize_profile(profile or get_profile()) == "lab":
        return pd.DataFrame(columns=[
            "device", "as_number", "network", "next_hop", "interface", "fd", "rd", "state", "successors",
        ])
    inv = _inv(profile)
    devices = [d["name"] for d in inv.get("devices", []) if "core" in d.get("role", "")]
    rows = []
    for dev in devices[:2]:
        rows.append({
            "device": dev,
            "as_number": 100,
            "network": "10.0.0.0/24",
            "next_hop": "Connected",
            "interface": "Gi0/0/0",
            "fd": 2816,
            "rd": 0,
            "state": "Passive",
            "successors": 1,
        })
    return pd.DataFrame(rows)


def generate_mpls_vpn_status(profile: str | None = None) -> pd.DataFrame:
    if normalize_profile(profile or get_profile()) == "lab":
        return pd.DataFrame(columns=[
            "vrf", "rd", "rt_import", "rt_export", "pe_device", "ce_device", "ce_ip", "status", "prefixes",
        ])
    inv = _inv(profile)
    pe_devices = [d["name"] for d in inv.get("devices", []) if "wan" in d.get("role", "") or "core" in d.get("role", "")]
    rows = []
    for i, pe in enumerate(pe_devices[:3]):
        rows.append({
            "vrf": f"CUSTOMER-{chr(65 + i)}",
            "rd": f"65100:{100 + i * 100}",
            "rt_import": f"65100:{100 + i * 100}",
            "rt_export": f"65100:{100 + i * 100}",
            "pe_device": pe,
            "ce_device": f"ce-rtr-{chr(97 + i)}1",
            "ce_ip": f"172.30.{i + 1}.2",
            "status": random.choice(["Up", "Up", "Down"]),
            "prefixes": random.randint(0, 25),
        })
    return pd.DataFrame(rows)


def _interfaces_for_metrics(inv: dict[str, Any]) -> list[dict[str, Any]]:
    out = []
    for d in inv.get("devices", []):
        for iface in d.get("interfaces", [])[:3]:
            cap = 10000 if "Ten" in iface.get("name", "") or iface.get("name", "").startswith("Ethernet") else 1000
            out.append({
                "device": d["name"],
                "interface": iface.get("name", ""),
                "description": iface.get("description") or "",
                "capacity_mbps": cap,
            })
    return out[:12]


def generate_interface_metrics(
    hours: int = 24,
    interval_min: int = 5,
    profile: str | None = None,
) -> pd.DataFrame:
    interfaces = _interfaces_for_metrics(_inv(profile))
    if not interfaces:
        return pd.DataFrame()

    now = datetime.now()
    start = now - timedelta(hours=hours)
    timestamps = pd.date_range(start=start, end=now, freq=f"{interval_min}min")

    rows = []
    for ts in timestamps:
        hour = ts.hour
        if 8 <= hour <= 18:
            load_factor = random.uniform(0.4, 0.85)
        elif 6 <= hour <= 8 or 18 <= hour <= 22:
            load_factor = random.uniform(0.15, 0.45)
        else:
            load_factor = random.uniform(0.02, 0.15)

        for iface in interfaces:
            cap = iface["capacity_mbps"]
            in_mbps = round(cap * load_factor * random.uniform(0.8, 1.2), 2)
            out_mbps = round(cap * load_factor * random.uniform(0.5, 0.9), 2)
            in_mbps = min(in_mbps, cap)
            out_mbps = min(out_mbps, cap)

            rows.append({
                "timestamp": ts,
                "device": iface["device"],
                "interface": iface["interface"],
                "description": iface["description"],
                "capacity_mbps": cap,
                "in_mbps": in_mbps,
                "out_mbps": out_mbps,
                "in_utilization_pct": round(in_mbps / cap * 100, 1),
                "out_utilization_pct": round(out_mbps / cap * 100, 1),
                "in_errors": random.choice([0] * 20 + [1, 2, 3]),
                "out_errors": random.choice([0] * 25 + [1]),
                "in_discards": random.choice([0] * 15 + [1, 2, 5, 10]),
                "out_discards": random.choice([0] * 20 + [1, 2]),
            })

    return pd.DataFrame(rows)


def generate_syslog_events(count: int = 50, profile: str | None = None) -> pd.DataFrame:
    now = datetime.now()
    inv = _inv(profile)
    devices = [d["name"] for d in inv.get("devices", [])]
    if not devices:
        devices = ["spine1"]

    event_templates = [
        ("Warning", "{device}", "BGP-5-ADJCHANGE", "neighbor {peer} Down BGP Notification sent"),
        ("Error", "{device}", "LINEPROTO-5-UPDOWN", "Interface {iface}, changed state to down"),
        ("Notice", "{device}", "SYS-5-CONFIG_I", "Configured from console by admin on vty0"),
        ("Info", "{device}", "BGP-5-ADJCHANGE", "neighbor {peer} Up"),
    ]

    rows = []
    for _ in range(count):
        ts = now - timedelta(minutes=random.randint(0, 1440))
        template = random.choice(event_templates)
        device = random.choice(devices)
        peer = f"10.{random.randint(0, 255)}.{random.randint(0, 255)}.{random.randint(1, 254)}"
        iface = random.choice(["Ethernet1", "Ethernet2", "Gi0/0/0", "Loopback0"])

        rows.append({
            "timestamp": ts,
            "severity": template[0],
            "device": device,
            "facility": template[2],
            "message": template[3].format(device=device, peer=peer, iface=iface),
        })

    return pd.DataFrame(rows).sort_values("timestamp", ascending=False).reset_index(drop=True)


def generate_firewall_sessions(profile: str | None = None) -> pd.DataFrame:
    inv = _inv(profile)
    firewalls = [d["name"] for d in inv.get("devices", []) if "fw" in d.get("role", "") or "firewall" in d.get("platform", "").lower()]
    if not firewalls:
        return pd.DataFrame(columns=[
            "timestamp", "firewall", "source_zone", "destination_zone", "source_ip",
            "destination_ip", "application", "source_port", "destination_port",
            "protocol", "action", "bytes_sent", "bytes_received", "rule_name",
        ])

    now = datetime.now()
    apps = ["ssl", "web-browsing", "dns", "ssh", "icmp"]
    zones_pairs = [("Trust", "Untrust"), ("Trust", "DMZ"), ("DMZ", "Untrust")]
    actions = ["allow", "allow", "allow", "deny", "drop"]
    sessions = []

    for _ in range(80):
        src_zone, dst_zone = random.choice(zones_pairs)
        sessions.append({
            "timestamp": now - timedelta(minutes=random.randint(0, 720)),
            "firewall": random.choice(firewalls),
            "source_zone": src_zone,
            "destination_zone": dst_zone,
            "source_ip": f"10.{random.randint(0, 255)}.{random.randint(0, 255)}.{random.randint(1, 254)}",
            "destination_ip": f"8.8.8.{random.randint(1, 8)}",
            "application": random.choice(apps),
            "source_port": random.randint(1024, 65535),
            "destination_port": random.choice([443, 80, 53, 22]),
            "protocol": "TCP",
            "action": random.choice(actions),
            "bytes_sent": random.randint(100, 5000000),
            "bytes_received": random.randint(100, 8000000),
            "rule_name": f"Rule-{random.randint(1, 50)}",
        })

    return pd.DataFrame(sessions).sort_values("timestamp", ascending=False).reset_index(drop=True)
