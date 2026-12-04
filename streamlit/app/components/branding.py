"""Shared brand helpers (page icon). Contact links now live on the Main page."""

from __future__ import annotations

from pathlib import Path

_ICON_FILE = Path(__file__).resolve().parent.parent / "assets" / "brain.png"


def page_icon() -> str:
    """Single brand icon (blue-green tech brain) used by every page.

    Falls back to a brain emoji if the image asset is missing.
    """
    return str(_ICON_FILE) if _ICON_FILE.is_file() else "🧠"


PAGE_ICON = page_icon()


def render_sidebar_branding() -> None:
    """No-op kept for backward compatibility (sidebar contact links removed)."""
    return None
