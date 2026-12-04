"""Load topology inventory profiles from JSON (shared by backend, Streamlit, MCP)."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

VALID_PROFILES: frozenset[str] = frozenset({"enterprise", "lab"})

# Backward-compatible API / UI aliases
PROFILE_ALIASES: dict[str, str] = {
    "mock": "enterprise",
    "sample": "lab",
}

PROFILE_FILES: dict[str, str] = {
    "enterprise": "profiles/enterprise.json",
    "lab": "profiles/lab.json",
}


def _topology_root() -> Path:
    env_root = os.environ.get("TOPOLOGY_ROOT")
    if env_root:
        return Path(env_root)
    here = Path(__file__).resolve().parent
    for candidate in (
        Path("/app/topology"),
        here / "topology",
        here.parent.parent / "topology",
        here,
    ):
        if (candidate / "profiles").is_dir():
            return candidate
    return here


def normalize_profile(profile: str) -> str:
    key = profile.strip().lower()
    key = PROFILE_ALIASES.get(key, key)
    if key not in VALID_PROFILES:
        return "enterprise"
    return key


def get_profile() -> str:
    return normalize_profile(os.environ.get("TOPOLOGY_PROFILE", "enterprise"))


def inventory_path(profile: str | None = None) -> Path:
    """Resolve JSON path for a profile (or TOPOLOGY_INVENTORY_PATH override)."""
    prof = normalize_profile(profile) if profile else get_profile()
    env_p = os.environ.get("TOPOLOGY_INVENTORY_PATH")
    if env_p and prof == get_profile():
        return Path(env_p)

    root = _topology_root()
    rel = PROFILE_FILES[prof]
    candidates = [
        root / rel,
        root.parent / "topology" / rel,
        Path("/app/topology") / rel,
    ]
    for path in candidates:
        if path.is_file():
            return path

    # Legacy fallbacks during migration
    legacy = {
        "enterprise": root / "mock_inventory.json",
        "lab": root / "sample_inventory.json",
    }
    leg = legacy.get(prof)
    if leg and leg.is_file():
        return leg

    return candidates[0]


def load_inventory_dict(profile: str | None = None) -> dict[str, Any]:
    path = inventory_path(profile)
    if not path.is_file():
        raise FileNotFoundError(f"Inventory profile not found: {path}")
    with path.open(encoding="utf-8") as f:
        return json.load(f)


def list_profiles() -> list[dict[str, str]]:
    return [
        {"id": "enterprise", "label": "Enterprise demo", "file": PROFILE_FILES["enterprise"]},
        {"id": "lab", "label": "cEOS lab", "file": PROFILE_FILES["lab"]},
    ]
