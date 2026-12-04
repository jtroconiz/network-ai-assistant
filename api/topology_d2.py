"""Build D2 diagram text from validated topology inventory and render with local d2 CLI."""

from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Iterable

from pydantic import ValidationError

from topology_models import LinkLayer, TopologyInventory

DEFAULT_LAYOUT = "elk"


def _d2_token(s: str) -> str:
    """Safe D2 shape id segment (alphanumeric + underscore)."""
    out = []
    for ch in s:
        if ch.isalnum():
            out.append(ch)
        else:
            out.append("_")
    t = "".join(out).strip("_")
    return t or "node"


def device_d2_path(site_code: str, device_name: str) -> str:
    return f"{_d2_token(site_code)}.{_d2_token(device_name)}"


def _site_label(site) -> str:
    return f"{site.name} ({site.code})"


def _vlan_map(inv: TopologyInventory) -> dict[int, str]:
    return {v.id: v.name for v in inv.vlans}


# Local SVG icons (bundled under topology/icons/). Copied next to topology.d2 before d2 runs — no HTTPS at render time.
_ICON_SW = "https://svg.infrastructureascode.ch/square/green/sq_switch.svg"
_ICON_FW = "https://svg.infrastructureascode.ch/square/red/sq_firewall.svg"
_ICON_RTR = "https://svg.infrastructureascode.ch/square/red/sq_router.svg"


def _builtin_icons_src_dir() -> Path | None:
    """Where bundled icons live: Docker /app/topology/icons or repo topology/icons in dev."""
    here = Path(__file__).resolve().parent
    candidates = (
        here / "topology" / "icons",
        here.parent / "topology" / "icons",
    )
    for c in candidates:
        if (c / "sq_switch.svg").is_file():
            return c
    return None


def _copy_builtin_d2_icons(work_dir: Path) -> None:
    """Copy bundled SVGs beside topology.d2 so D2 resolves relative icon paths without network."""
    src = _builtin_icons_src_dir()
    if not src:
        return
    for name in ("sq_switch.svg", "sq_firewall.svg", "sq_router.svg"):
        p = src / name
        if p.is_file():
            shutil.copy2(p, work_dir / name)


def _device_icon_class(dev) -> str | None:
    """Return a D2 class name for device-type icons, or None to use status fill classes."""
    r = (dev.role or "").lower()
    name = (dev.name or "").lower()
    if r in ("firewall", "fw") or "fw" in name:
        return "icon_fw"
    if r in ("distribution", "access") or "switch" in r or "-sw" in name or name.startswith("sw"):
        return "icon_sw"
    if any(
        x in r
        for x in (
            "router",
            "rtr",
            "wan_edge",
            "edge_router",
            "core_router",
            "wan",
            "mpls",
            "pe",
        )
    ) or "rtr" in name:
        return "icon_rtr"
    return None


def _device_tooltip(dev) -> str:
    lines = [
        f"{dev.name}",
        f"role: {dev.role} | status: {dev.status}",
    ]
    if dev.platform:
        lines.append(f"platform: {dev.platform}")
    if dev.mgmt_ip:
        lines.append(f"mgmt: {dev.mgmt_ip}")
    if dev.asn is not None:
        lines.append(f"ASN: {dev.asn}")
    if getattr(dev, "zones", None):
        lines.append(f"zones: {', '.join(dev.zones)}")
    if dev.interfaces:
        ifaces = ", ".join(i.name for i in dev.interfaces[:6])
        if len(dev.interfaces) > 6:
            ifaces += ", …"
        lines.append(f"interfaces: {ifaces}")
    return "\\n".join(lines)


def inventory_to_d2(
    inv: TopologyInventory,
    layers: Iterable[LinkLayer] | None = None,
    layout_engine: str = DEFAULT_LAYOUT,
    sites: list[str] | None = None,
    devices: list[str] | None = None,
    roles: list[str] | None = None,
    protocols: list[str] | None = None,
) -> str:
    """Produce D2 source for selected link layers and optional node filters."""
    layer_set: set[LinkLayer] | None = None if layers is None else set(layers)
    site_set: set[str] | None = None if not sites else {s.lower() for s in sites}
    device_set: set[str] | None = None if not devices else {d.lower() for d in devices}
    role_set: set[str] | None = None if not roles else {r.lower() for r in roles}
    protocol_set: set[str] | None = None if not protocols else {p.lower() for p in protocols}

    site_by_id = {s.id: s for s in inv.sites}
    site_code_by_id = {s.id: s.code for s in inv.sites}
    vlan_names = _vlan_map(inv)

    def _keep_device(dev) -> bool:
        if site_set is not None:
            site = site_by_id.get(dev.site_id)
            code = (site.code if site else dev.site_id).lower()
            name = (site.name if site else dev.site_id).lower()
            if code not in site_set and name not in site_set and dev.site_id.lower() not in site_set:
                return False
        if device_set is not None and dev.name.lower() not in device_set:
            return False
        if role_set is not None and dev.role.lower() not in role_set:
            return False
        return True

    filtered_devices = [d for d in inv.devices if _keep_device(d)]
    included_names: set[str] = {d.name for d in filtered_devices}

    lines: list[str] = [
        "vars: {",
        "  d2-config: {",
        f"    layout-engine: {layout_engine}",
        "  }",
        "}",
        "",
        "classes: {",
        '  active: { style: { fill: "#d4edda"; stroke: "#155724" } }',
        '  maintenance: { style: { fill: "#fff3cd"; stroke: "#856404" } }',
        '  failed: { style: { fill: "#f8d7da"; stroke: "#721c24" } }',
        '  planned: { style: { fill: "#e2e3e5"; stroke: "#383d41" } }',
        '  firewall: { style: { fill: "#fde8d8"; stroke: "#c0392b"; stroke-width: 2 } }',
        f'  icon_fw: {{ shape: image; icon: "{_ICON_FW}" }}',
        f'  icon_sw: {{ shape: image; icon: "{_ICON_SW}" }}',
        f'  icon_rtr: {{ shape: image; icon: "{_ICON_RTR}" }}',
        "}",
        "",
    ]

    # Group filtered devices by site
    by_site: dict[str, list] = {}
    for d in filtered_devices:
        by_site.setdefault(d.site_id, []).append(d)

    def _site_sort_key(item: tuple[str, list]) -> str:
        sid, _ = item
        s = site_by_id.get(sid)
        return s.code if s else sid

    for site_id, site_devices in sorted(by_site.items(), key=_site_sort_key):
        site = site_by_id.get(site_id)
        code = site.code if site else site_id
        block_id = _d2_token(code)
        label = _site_label(site) if site else site_id
        lines.append(f'{block_id}: "{label}" {{')
        for dev in sorted(site_devices, key=lambda x: x.name):
            path = device_d2_path(code, dev.name)
            inner = path.split(".", 1)[1]
            tip = _device_tooltip(dev).replace('"', '\\"')
            icon_cls = _device_icon_class(dev)
            d2_class = icon_cls if icon_cls else dev.status
            lines.append(f"  {inner}: {{")
            lines.append(f'    class: {d2_class}')
            lines.append(f'    tooltip: "{tip}"')
            lines.append("  }")
        lines.append("}")
        lines.append("")

    name_to_path: dict[str, str] = {}
    for d in filtered_devices:
        code = site_code_by_id.get(d.site_id, d.site_id)
        name_to_path[d.name] = device_d2_path(code, d.name)

    for link in inv.links:
        if layer_set is not None and link.layer not in layer_set:
            continue
        # Skip links where either endpoint was filtered out
        if link.from_device not in included_names or link.to_device not in included_names:
            continue
        # Protocol sub-filter (only applies to routing_protocol layer)
        if link.layer == "routing_protocol" and protocol_set is not None:
            if link.protocol is None or link.protocol.lower() not in protocol_set:
                continue
        a = name_to_path.get(link.from_device)
        b = name_to_path.get(link.to_device)
        if not a or not b:
            continue
        parts = []
        if link.layer == "routing_protocol" and link.protocol:
            parts.append(link.protocol.upper())
        parts.append(link.link_type)
        if link.vlan_id is not None:
            vn = vlan_names.get(link.vlan_id, str(link.vlan_id))
            parts.append(f"vlan {link.vlan_id} ({vn})")
        parts.append(f"{link.from_port} → {link.to_port}")
        if link.notes:
            parts.append(link.notes.replace('"', "'"))
        edge_label = " | ".join(parts).replace('"', '\\"')
        if link.layer == "cdp_lldp":
            lines.append(f'{a} -> {b}: "{edge_label}" {{')
            lines.append("  style: {")
            lines.append("    stroke-dash: 5")
            lines.append("    stroke: \"#7f8c8d\"")
            lines.append("  }")
            lines.append("}")
        else:
            lines.append(f'{a} -> {b}: "{edge_label}"')

    return "\n".join(lines) + "\n"


def load_inventory(path: Path) -> TopologyInventory:
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        raise ValueError(f"Invalid JSON: {e}") from e
    try:
        return TopologyInventory.model_validate(raw)
    except ValidationError as e:
        raise ValueError(str(e)) from e


def render_d2_to_svg(d2_source: str, *, layout_engine: str = DEFAULT_LAYOUT) -> bytes:
    """Run terrastruct d2 locally; raises RuntimeError if d2 is missing or fails."""
    exe = shutil.which("d2")
    if not exe:
        raise RuntimeError(
            "d2 CLI not found on PATH. Install terrastruct/d2 or use the backend image with d2 installed."
        )
    with tempfile.TemporaryDirectory(prefix="d2topo_") as td:
        td_path = Path(td)
        _copy_builtin_d2_icons(td_path)
        src = td_path / "topology.d2"
        out = td_path / "topology.svg"
        # layout_engine is embedded in d2 source (vars.d2-config); avoid CLI flag drift across d2 versions.
        _ = layout_engine  # reserved for future override / POST body parity
        src.write_text(d2_source, encoding="utf-8")
        cmd = [exe, str(src), str(out)]
        try:
            proc = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=120,
                check=False,
            )
        except FileNotFoundError as e:
            raise RuntimeError("d2 executable not found") from e
        if proc.returncode != 0:
            err = (proc.stderr or proc.stdout or "").strip()
            raise RuntimeError(f"d2 failed (exit {proc.returncode}): {err}")
        if not out.is_file():
            raise RuntimeError("d2 did not produce output SVG")
        return out.read_bytes()


def available_layers(inv: TopologyInventory) -> list[LinkLayer]:
    seen: set[LinkLayer] = set()
    for link in inv.links:
        seen.add(link.layer)
    order: list[LinkLayer] = ["physical", "logical", "wan", "vpn", "l3vpn", "cdp_lldp", "routing_protocol"]
    return [x for x in order if x in seen]
