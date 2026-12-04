"""Resolve FastAPI (api service) base URL for Streamlit."""

from __future__ import annotations

import os
import sys
from pathlib import Path
from urllib.parse import urlparse

_INTERNAL_API_PORT = 8000


def _cgroup_suggests_linux_container() -> bool:
    try:
        cg = Path("/proc/self/cgroup").read_text(errors="ignore")
    except OSError:
        return False
    return any(x in cg for x in ("docker", "containerd", "kubepods", "libpod"))


def _mountinfo_suggests_container() -> bool:
    try:
        mi = Path("/proc/self/mountinfo").read_text(errors="ignore").lower()
    except OSError:
        return False
    return any(
        n in mi
        for n in (
            "/docker/containers/",
            "docker/containers/",
            "/var/lib/docker/",
            "/podman/",
            "buildkit",
        )
    )


def use_docker_internal_api_hostname() -> bool:
    """True when Streamlit runs inside Docker (use api:8000, not 127.0.0.1)."""
    if sys.platform == "win32":
        return False
    return (
        Path("/.dockerenv").exists()
        or _cgroup_suggests_linux_container()
        or _mountinfo_suggests_container()
    )


def default_api_base_url() -> str:
    raw = (os.getenv("API_URL") or os.getenv("BACKEND_URL") or "").strip().rstrip("/")
    published = (os.getenv("API_PORT") or os.getenv("BACKEND_PORT") or "9000").strip() or "9000"
    in_container = use_docker_internal_api_hostname()

    if not raw:
        if in_container:
            return f"http://api:{_INTERNAL_API_PORT}"
        return f"http://127.0.0.1:{published}"

    try:
        parsed = urlparse(raw)
        host = (parsed.hostname or "").lower()
    except ValueError:
        return raw

    if host in ("api", "backend"):
        if in_container:
            return f"http://api:{_INTERNAL_API_PORT}"
        return f"http://127.0.0.1:{published}"

    return raw
