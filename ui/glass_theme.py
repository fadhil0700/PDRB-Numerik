"""Lapisan tema Frosted Glassmorphism (Obsidian-Emerald Dark & Frosted-Mint Light) untuk Streamlit 1.68."""

from __future__ import annotations

import streamlit as st

_DARK_TOKENS = """
    --glass-app-bg:
        radial-gradient(62% 48% at 10% 4%, rgba(20, 184, 166, 0.14) 0%, rgba(20, 184, 166, 0.0) 70%),
        radial-gradient(50% 46% at 92% 16%, rgba(14, 165, 233, 0.09) 0%, rgba(14, 165, 233, 0.0) 72%),
        radial-gradient(58% 52% at 78% 96%, rgba(16, 185, 129, 0.10) 0%, rgba(16, 185, 129, 0.0) 70%),
        linear-gradient(180deg, #080d10 0%, #0a1216 100%);
    --glass-surface: rgba(16, 26, 31, 0.62);
    --glass-surface-hover: rgba(20, 34, 40, 0.72);
    --glass-sidebar-bg: rgba(11, 18, 22, 0.74);
    --glass-header-bg: rgba(8, 13, 16, 0.56);
    --glass-control-bg: rgba(16, 26, 31, 0.68);
    --glass-control-hover: rgba(24, 39, 46, 0.82);
    --glass-popover-bg: rgba(15, 24, 29, 0.88);
    --glass-border: rgba(148, 210, 200, 0.16);
    --glass-border-hover: rgba(45, 212, 191, 0.42);
    --glass-border-subtle: rgba(148, 210, 200, 0.11);
    --glass-inner-highlight: rgba(255, 255, 255, 0.06);
    --glass-inner-highlight-hover: rgba(255, 255, 255, 0.10);
    --glass-shadow: 0 8px 28px rgba(0, 0, 0, 0.30);
    --glass-shadow-hover: 0 12px 34px rgba(0, 0, 0, 0.38);
    --glass-btn-primary-shadow: 0 6px 20px rgba(20, 184, 166, 0.24);
"""

_LIGHT_TOKENS = """
    --glass-app-bg:
        radial-gradient(60% 46% at 10% 4%, rgba(15, 118, 110, 0.085) 0%, rgba(15, 118, 110, 0.0) 70%),
        radial-gradient(48% 44% at 92% 14%, rgba(14, 165, 233, 0.065) 0%, rgba(14, 165, 233, 0.0) 72%),
        radial-gradient(56% 50% at 80% 96%, rgba(16, 185, 129, 0.075) 0%, rgba(16, 185, 129, 0.0) 70%),
        linear-gradient(180deg, #f4f8f7 0%, #edf4f3 100%);
    --glass-surface: rgba(255, 255, 255, 0.72);
    --glass-surface-hover: rgba(255, 255, 255, 0.86);
    --glass-sidebar-bg: rgba(242, 247, 246, 0.78);
    --glass-header-bg: rgba(244, 248, 247, 0.64);
    --glass-control-bg: rgba(255, 255, 255, 0.78);
    --glass-control-hover: rgba(255, 255, 255, 0.94);
    --glass-popover-bg: rgba(255, 255, 255, 0.92);
    --glass-border: rgba(15, 118, 110, 0.16);
    --glass-border-hover: rgba(15, 118, 110, 0.40);
    --glass-border-subtle: rgba(15, 118, 110, 0.11);
    --glass-inner-highlight: rgba(255, 255, 255, 0.85);
    --glass-inner-highlight-hover: rgba(255, 255, 255, 0.96);
    --glass-shadow: 0 8px 24px rgba(15, 23, 42, 0.06);
    --glass-shadow-hover: 0 12px 28px rgba(15, 23, 42, 0.10);
    --glass-btn-primary-shadow: 0 6px 18px rgba(15, 118, 110, 0.20);
"""


def _detect_theme_type() -> str | None:
    """Deteksi mode tema aktif ('light' atau 'dark') dari st.context.theme bila tersedia."""
    try:
        theme = getattr(st.context, "theme", None)
        t_type = getattr(theme, "type", None)
        if isinstance(t_type, str) and t_type.lower() in ("light", "dark"):
            return t_type.lower()
    except Exception:
        return None
    return None


def inject_glass_theme() -> None:
    """Suntikkan CSS Frosted Glassmorphism adaptif untuk dark & light mode via st.html."""
    theme_type = _detect_theme_type()

    if theme_type == "light":
        token_css = f":root, [data-testid='stAppViewContainer'] {{{_LIGHT_TOKENS}}}"
    elif theme_type == "dark":
        token_css = f":root, [data-testid='stAppViewContainer'] {{{_DARK_TOKENS}}}"
    else:
        token_css = (
            f":root, [data-testid='stAppViewContainer'] {{{_DARK_TOKENS}}}\n"
            f"@media (prefers-color-scheme: light) {{\n"
            f"  :root, [data-testid='stAppViewContainer'] {{{_LIGHT_TOKENS}}}\n"
            f"}}"
        )

    css = f"""
<style>
{token_css}

@keyframes glassFadeIn {{
    from {{
        opacity: 0;
        transform: translateY(4px);
    }}
    to {{
        opacity: 1;
        transform: translateY(0);
    }}
}}

/* Latar belakang kanvas dengan ambient emerald-teal mesh glow */
[data-testid="stAppViewContainer"] {{
    background: var(--glass-app-bg) !important;
    background-attachment: fixed !important;
}}

/* Header atas frosted translucent */
[data-testid="stHeader"] {{
    background: var(--glass-header-bg) !important;
    backdrop-filter: blur(12px) saturate(130%);
    -webkit-backdrop-filter: blur(12px) saturate(130%);
    border-bottom: 1px solid var(--glass-border-subtle);
}}

/* Transisi masuk halus untuk konten utama */
[data-testid="stMainBlockContainer"] {{
    animation: glassFadeIn 240ms cubic-bezier(0.22, 1, 0.36, 1);
}}

/* Sidebar frosted glass */
[data-testid="stSidebar"] > div:first-child {{
    background: var(--glass-sidebar-bg) !important;
    backdrop-filter: blur(18px) saturate(140%);
    -webkit-backdrop-filter: blur(18px) saturate(140%);
    border-right: 1px solid var(--glass-border-subtle);
}}

/* Kartu container berbingkai (border=True) bergaya frosted glass */
[data-testid="stVerticalBlockBorderWrapper"] {{
    background: var(--glass-surface) !important;
    backdrop-filter: blur(16px) saturate(135%);
    -webkit-backdrop-filter: blur(16px) saturate(135%);
    border: 1px solid var(--glass-border) !important;
    box-shadow: var(--glass-shadow), inset 0 1px 0 var(--glass-inner-highlight);
    transition:
        transform 180ms cubic-bezier(0.22, 1, 0.36, 1),
        border-color 180ms ease,
        background-color 180ms ease,
        box-shadow 180ms ease;
}}

[data-testid="stVerticalBlockBorderWrapper"]:hover {{
    background: var(--glass-surface-hover) !important;
    border-color: var(--glass-border-hover) !important;
    box-shadow: var(--glass-shadow-hover), inset 0 1px 0 var(--glass-inner-highlight-hover);
    transform: translateY(-2px);
}}

/* Tombol frosted glass dengan hover halus */
[data-testid="stBaseButton-secondary"],
[data-testid="stBaseButton-primary"] {{
    transition:
        transform 160ms cubic-bezier(0.22, 1, 0.36, 1),
        border-color 160ms ease,
        box-shadow 160ms ease,
        background-color 160ms ease;
}}

[data-testid="stBaseButton-secondary"] {{
    background: var(--glass-control-bg) !important;
    backdrop-filter: blur(12px) saturate(130%);
    -webkit-backdrop-filter: blur(12px) saturate(130%);
    border: 1px solid var(--glass-border) !important;
    box-shadow: inset 0 1px 0 var(--glass-inner-highlight);
}}

[data-testid="stBaseButton-secondary"]:hover {{
    background: var(--glass-control-hover) !important;
    border-color: var(--glass-border-hover) !important;
    transform: translateY(-1px);
}}

[data-testid="stBaseButton-primary"] {{
    box-shadow: var(--glass-btn-primary-shadow), inset 0 1px 0 rgba(255, 255, 255, 0.16);
}}

[data-testid="stBaseButton-primary"]:hover {{
    transform: translateY(-1px);
}}

/* Input, selectbox, dan multiselect bergaya glass */
[data-baseweb="select"] > div,
[data-baseweb="input"] > div,
[data-baseweb="textarea"] > div {{
    background: var(--glass-control-bg) !important;
    backdrop-filter: blur(10px) saturate(125%);
    -webkit-backdrop-filter: blur(10px) saturate(125%);
    border-color: var(--glass-border) !important;
    transition: border-color 150ms ease, background-color 150ms ease;
}}

[data-baseweb="select"] > div:hover,
[data-baseweb="input"] > div:hover,
[data-baseweb="textarea"] > div:hover {{
    border-color: var(--glass-border-hover) !important;
}}

/* Popover dan expander berbingkai */
[data-testid="stPopoverBody"] {{
    background: var(--glass-popover-bg) !important;
    backdrop-filter: blur(18px) saturate(140%);
    -webkit-backdrop-filter: blur(18px) saturate(140%);
    border: 1px solid var(--glass-border) !important;
    box-shadow: var(--glass-shadow-hover);
}}

[data-testid="stExpander"] {{
    background: var(--glass-surface) !important;
    backdrop-filter: blur(14px) saturate(130%);
    -webkit-backdrop-filter: blur(14px) saturate(130%);
    border: 1px solid var(--glass-border) !important;
    box-shadow: inset 0 1px 0 var(--glass-inner-highlight);
}}

/* Hormati preferensi aksesibilitas reduced-motion */
@media (prefers-reduced-motion: reduce) {{
    [data-testid="stMainBlockContainer"] {{
        animation: none !important;
    }}
    [data-testid="stVerticalBlockBorderWrapper"],
    [data-testid="stBaseButton-secondary"],
    [data-testid="stBaseButton-primary"] {{
        transition: none !important;
    }}
    [data-testid="stVerticalBlockBorderWrapper"]:hover,
    [data-testid="stBaseButton-secondary"]:hover,
    [data-testid="stBaseButton-primary"]:hover {{
        transform: none !important;
    }}
}}
</style>
"""
    st.html(css)
