"""Shared visual styles for a professional Streamlit UI (navy / teal).

The dark navy/teal palette is the native default (see ``.streamlit/config.toml``),
which is what styles the ``st.dataframe`` canvas grid correctly. This module only
adds CSS for custom HTML components (hero, cards, sidebar contact).
"""

from __future__ import annotations

import streamlit as st


def apply_professional_styles() -> None:
    """Apply shared CSS utilities used across pages (native dark theme)."""
    st.markdown(
        """
<style>
.stApp {
    --nal-bg: #0b1220;
    --nal-bg2: #131d30;
    --nal-surface: #1a2740;
    --nal-text: #e6eef5;
    --nal-muted: #9fb3c8;
    --nal-accent: #34d399;
    --nal-accent-soft: #5eead4;
    --nal-heading: #f1f6fb;
    --nal-card-border: rgba(52, 211, 153, 0.28);
    --nal-card-bg1: rgba(19, 29, 48, 0.92);
    --nal-card-bg2: rgba(11, 18, 32, 0.92);
}

.block-container {
    padding-top: 4.75rem;
    padding-bottom: 1.5rem;
    max-width: 1100px;
}

section[data-testid="stSidebar"] [data-testid="stSidebarUserContent"] {
    min-height: calc(100vh - 4.5rem);
    display: flex !important;
    flex-direction: column !important;
}
section[data-testid="stSidebar"] .nal-sidebar-footer-anchor {
    flex: 1 1 auto;
    min-height: 1rem;
}

.stApp h1 {
    padding-top: 0.5rem;
    margin-top: 0;
    margin-bottom: 0.75rem;
    line-height: 1.25;
}

.nal-hero-block { margin-bottom: 0.5rem; padding-top: 0.25rem; }
.nal-card {
    border: 1px solid var(--nal-card-border);
    border-radius: 14px;
    padding: 1rem 1.15rem;
    background: linear-gradient(180deg, var(--nal-card-bg1), var(--nal-card-bg2));
    box-shadow: 0 4px 14px rgba(0, 0, 0, 0.08);
    margin-bottom: 0.8rem;
}
.nal-muted { color: var(--nal-muted); font-size: 0.95rem; line-height: 1.55; }
.nal-section { margin-top: 0.2rem; margin-bottom: 0.35rem; font-size: 1.1rem; font-weight: 600; color: var(--nal-heading); }
.nal-eyebrow { text-transform: uppercase; letter-spacing: 0.14em; font-size: 0.72rem; font-weight: 700; color: var(--nal-accent); margin-bottom: 0.35rem; }
.nal-hero-title { font-size: 1.95rem; font-weight: 800; color: var(--nal-heading); margin: 0 0 0.45rem 0; line-height: 1.2; }
.nal-hero-subtitle { color: var(--nal-muted); font-size: 1rem; line-height: 1.5; max-width: 52rem; }
.nal-page-list { margin: 0.5rem 0 0 0; padding-left: 1.1rem; color: var(--nal-muted); }
.nal-page-list li { margin-bottom: 0.65rem; line-height: 1.45; }
.nal-page-list strong { color: var(--nal-heading); }

.nal-notice {
    border: 1px solid var(--nal-card-border);
    border-left: 4px solid var(--nal-accent);
    border-radius: 12px;
    padding: 0.9rem 1.15rem;
    background: linear-gradient(180deg, rgba(52, 211, 153, 0.08), var(--nal-card-bg2));
    margin-top: 0.4rem;
    margin-bottom: 0.8rem;
}
.nal-badge {
    display: inline-block;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    font-size: 0.68rem;
    font-weight: 700;
    color: #0b1220;
    background: var(--nal-accent);
    border-radius: 999px;
    padding: 0.14rem 0.6rem;
    margin-bottom: 0.5rem;
}
.nal-notice p { color: var(--nal-muted); margin: 0; line-height: 1.55; font-size: 0.95rem; }
.nal-notice a { color: var(--nal-accent-soft); font-weight: 600; text-decoration: none; }
.nal-notice a:hover { text-decoration: underline; }

.nal-sidebar-contact {
    text-align: center !important;
    width: 100%;
    padding: 0.5rem 0 0.25rem;
}
.nal-sidebar-contact a {
    color: var(--nal-accent-soft) !important;
    text-decoration: none;
    font-weight: 600;
    font-size: 0.88rem;
    line-height: 1.8;
    display: inline-block;
}
.nal-sidebar-contact a:hover {
    text-decoration: underline;
}
</style>
""",
        unsafe_allow_html=True,
    )
