"""Lapisan tema Awwwards Executive Liquid Glass (adaptif real-time Light & Dark) untuk Streamlit 1.68."""

from __future__ import annotations

import streamlit as st


def inject_glass_theme() -> None:
    """
    Suntikkan CSS Awwwards-grade Liquid Glass yang merespons pergantian tema Light/Dark
    Streamlit secara real-time melalui `light-dark(...)` dan token tema aktif Streamlit.
    Menyertakan ambient aurora drift, staggered spatial entrance, spring micro-interactions,
    sidebar pill navigation, focus-visible ring WCAG AA, dan fallback prefers-reduced-motion.
    """
    css = """
<style>
/* ==========================================================================
   0. DESIGN TOKENS (4px/8px scale, dual Light/Dark adaptive)
   ========================================================================== */
[data-testid="stApp"],
[data-testid="stAppViewContainer"],
[data-testid="stSidebar"],
[data-testid="stHeader"],
[data-testid="stPopoverBody"] {
    --glass-bg-1: light-dark(#f4f7fb, #0b0f19);
    --glass-bg-2: light-dark(#eef5f3, #0f1624);
    --glass-bg-3: light-dark(#f1f4fb, #0d1220);

    --glass-orb-1: light-dark(rgba(16, 185, 129, 0.16), rgba(16, 185, 129, 0.22));
    --glass-orb-2: light-dark(rgba(56, 189, 248, 0.16), rgba(56, 189, 248, 0.18));
    --glass-orb-3: light-dark(rgba(99, 102, 241, 0.12), rgba(99, 102, 241, 0.16));
    --glass-orb-4: light-dark(rgba(52, 211, 153, 0.12), rgba(52, 211, 153, 0.14));
    --glass-grid-dot: light-dark(rgba(15, 23, 42, 0.045), rgba(148, 163, 184, 0.065));

    --glass-card-top: light-dark(rgba(255, 255, 255, 0.88), rgba(255, 255, 255, 0.065));
    --glass-card-mid: light-dark(rgba(255, 255, 255, 0.72), rgba(255, 255, 255, 0.035));
    --glass-card-bot: light-dark(rgba(255, 255, 255, 0.84), rgba(16, 185, 129, 0.045));

    --glass-card-hover-top: light-dark(rgba(255, 255, 255, 0.96), rgba(255, 255, 255, 0.10));
    --glass-card-hover-mid: light-dark(rgba(255, 255, 255, 0.86), rgba(255, 255, 255, 0.055));
    --glass-card-hover-bot: light-dark(rgba(248, 252, 255, 0.94), rgba(16, 185, 129, 0.08));

    --glass-sidebar-top: light-dark(rgba(255, 255, 255, 0.82), rgba(13, 18, 30, 0.86));
    --glass-sidebar-bot: light-dark(rgba(244, 248, 252, 0.78), rgba(9, 13, 23, 0.92));
    --glass-header-bg: light-dark(rgba(248, 250, 252, 0.72), rgba(11, 15, 25, 0.68));

    --glass-control-bg: light-dark(rgba(255, 255, 255, 0.84), rgba(255, 255, 255, 0.055));
    --glass-control-hover: light-dark(rgba(255, 255, 255, 0.98), rgba(255, 255, 255, 0.11));

    --glass-border: light-dark(rgba(15, 23, 42, 0.09), rgba(255, 255, 255, 0.10));
    --glass-border-hover: light-dark(rgba(5, 150, 105, 0.42), rgba(52, 211, 153, 0.48));
    --glass-border-subtle: light-dark(rgba(15, 23, 42, 0.07), rgba(255, 255, 255, 0.08));
    --glass-outer-ring: light-dark(rgba(15, 23, 42, 0.03), rgba(255, 255, 255, 0.02));
    --glass-specular-top: light-dark(rgba(255, 255, 255, 1.0), rgba(255, 255, 255, 0.18));
    --glass-specular-bottom: light-dark(rgba(15, 23, 42, 0.04), rgba(16, 185, 129, 0.08));

    --glass-shadow-color: light-dark(rgba(15, 23, 42, 0.06), rgba(0, 0, 0, 0.36));
    --glass-shadow-hover-color: light-dark(rgba(15, 23, 42, 0.11), rgba(0, 0, 0, 0.48));
    --glass-glow-hover: light-dark(rgba(5, 150, 105, 0.12), rgba(16, 185, 129, 0.16));

    --glass-primary-1: light-dark(#059669, #10b981);
    --glass-primary-2: light-dark(#0284c7, #0ea5e9);
    --glass-primary-shadow: light-dark(rgba(5, 150, 105, 0.24), rgba(16, 185, 129, 0.34));
    --glass-focus-ring: light-dark(#059669, #34d399);

    --glass-seg-hover: light-dark(rgba(15, 23, 42, 0.05), rgba(255, 255, 255, 0.08));
    --glass-code-bg: light-dark(rgba(5, 150, 105, 0.08), rgba(16, 185, 129, 0.12));
    --glass-code-text: light-dark(#065f46, #a7f3d0);
    --glass-table-header-bg: light-dark(rgba(15, 23, 42, 0.04), rgba(255, 255, 255, 0.05));
    --glass-text: light-dark(#0f172a, #f8fafc);
    --glass-text-muted: light-dark(#475569, #94a3b8);

    --ease-spring: cubic-bezier(0.16, 1, 0.3, 1);
    --ease-snappy: cubic-bezier(0.22, 1, 0.36, 1);
}

/* ==========================================================================
   1. MOTION KEYFRAMES (Primary reveal, staggered cards, ambient aurora)
   ========================================================================== */
@keyframes glassReveal {
    from {
        opacity: 0;
        transform: translateY(12px) scale(0.99);
    }
    to {
        opacity: 1;
        transform: translateY(0) scale(1);
    }
}

@keyframes cardStaggerIn {
    from {
        opacity: 0;
        transform: translateY(14px) scale(0.985);
    }
    to {
        opacity: 1;
        transform: translateY(0) scale(1);
    }
}

@keyframes auroraDrift {
    0%, 100% {
        transform: translate3d(0, 0, 0) scale(1);
    }
    50% {
        transform: translate3d(2%, -2%, 0) scale(1.04);
    }
}

/* ==========================================================================
   2. AMBIENT DEPTH CANVAS (Aurora mesh + subtle architectural dot grid)
   ========================================================================== */
[data-testid="stApp"],
[data-testid="stAppViewContainer"] {
    background: linear-gradient(155deg, var(--glass-bg-1) 0%, var(--glass-bg-2) 50%, var(--glass-bg-3) 100%) !important;
    background-attachment: fixed !important;
    color: var(--glass-text) !important;
    position: relative;
}

[data-testid="stApp"]::before {
    content: "";
    position: fixed;
    inset: -12%;
    pointer-events: none;
    z-index: 0;
    background:
        radial-gradient(46% 42% at 12% 10%, var(--glass-orb-1) 0%, transparent 66%),
        radial-gradient(44% 44% at 88% 14%, var(--glass-orb-2) 0%, transparent 68%),
        radial-gradient(46% 44% at 78% 86%, var(--glass-orb-3) 0%, transparent 70%),
        radial-gradient(40% 38% at 18% 84%, var(--glass-orb-4) 0%, transparent 68%);
    animation: auroraDrift 20s ease-in-out infinite;
    will-change: transform;
}

[data-testid="stApp"]::after {
    content: "";
    position: fixed;
    inset: 0;
    pointer-events: none;
    z-index: 0;
    background-image: radial-gradient(var(--glass-grid-dot) 1px, transparent 1px);
    background-size: 28px 28px;
    mask-image: radial-gradient(ellipse 80% 75% at 50% 35%, #000 35%, transparent 100%);
    -webkit-mask-image: radial-gradient(ellipse 80% 75% at 50% 35%, #000 35%, transparent 100%);
}

[data-testid="stAppViewContainer"] > * {
    position: relative;
    z-index: 1;
}

/* ==========================================================================
   3. HEADER & MAIN CONTAINER
   ========================================================================== */
[data-testid="stHeader"] {
    background: var(--glass-header-bg) !important;
    backdrop-filter: blur(24px) saturate(180%) !important;
    -webkit-backdrop-filter: blur(24px) saturate(180%) !important;
    border-bottom: 1px solid var(--glass-border-subtle) !important;
}

[data-testid="stMainBlockContainer"] {
    max-width: 1320px !important;
    padding-top: 3.4rem !important;
    padding-left: clamp(1.25rem, 2.5vw, 2.5rem) !important;
    padding-right: clamp(1.25rem, 2.5vw, 2.5rem) !important;
    padding-bottom: 3.5rem !important;
    animation: glassReveal 420ms var(--ease-spring) both;
}

/* ==========================================================================
   4. EDITORIAL TYPOGRAPHY HIERARCHY (Outfit Display + Plus Jakarta Sans)
   ========================================================================== */
[data-testid="stMainBlockContainer"] h1 {
    font-size: clamp(1.78rem, 2.5vw, 2.25rem) !important;
    font-weight: 700 !important;
    letter-spacing: -0.025em !important;
    line-height: 1.16 !important;
    margin-top: 0 !important;
    padding-top: 0.1rem !important;
    color: var(--glass-text) !important;
}

[data-testid="stMainBlockContainer"] h2 {
    font-size: 1.32rem !important;
    font-weight: 650 !important;
    letter-spacing: -0.015em !important;
    line-height: 1.28 !important;
    color: var(--glass-text) !important;
}

[data-testid="stMainBlockContainer"] h3 {
    font-size: 1.06rem !important;
    font-weight: 600 !important;
    line-height: 1.35 !important;
    color: var(--glass-text) !important;
}

[data-testid="stMainBlockContainer"] [data-testid="stMarkdownContainer"] p,
[data-testid="stMainBlockContainer"] [data-testid="stMarkdownContainer"] li {
    font-size: 0.92rem;
    line-height: 1.62;
}

[data-testid="stCaptionContainer"],
[data-testid="stCaptionContainer"] p {
    font-size: 0.81rem !important;
    line-height: 1.5 !important;
    color: var(--glass-text-muted) !important;
}

[data-testid="stMetricLabel"],
[data-testid="stMetricLabel"] p {
    font-size: 0.78rem !important;
    font-weight: 600 !important;
    letter-spacing: 0.01em !important;
    color: var(--glass-text-muted) !important;
}

[data-testid="stMetricValue"],
[data-testid="stMetricValue"] > div {
    font-size: 1.56rem !important;
    font-weight: 700 !important;
    font-variant-numeric: tabular-nums !important;
    letter-spacing: -0.02em !important;
    line-height: 1.18 !important;
    color: var(--glass-text) !important;
}

[data-testid="stMetricDelta"] {
    font-variant-numeric: tabular-nums !important;
    font-weight: 600 !important;
}

/* ==========================================================================
   5. SIDEBAR LIQUID GLASS + FLOATING PILL NAVIGATION
   ========================================================================== */
[data-testid="stSidebar"],
[data-testid="stSidebar"] > div:first-child {
    background: linear-gradient(180deg, var(--glass-sidebar-top) 0%, var(--glass-sidebar-bot) 100%) !important;
    backdrop-filter: blur(32px) saturate(190%) !important;
    -webkit-backdrop-filter: blur(32px) saturate(190%) !important;
}

[data-testid="stSidebar"] {
    border-right: 1px solid var(--glass-border) !important;
    box-shadow:
        8px 0 36px var(--glass-shadow-color),
        inset -1px 0 0 var(--glass-specular-bottom);
}

[data-testid="stSidebar"] h3 {
    font-size: 1.18rem !important;
    font-weight: 700 !important;
    letter-spacing: -0.02em !important;
    line-height: 1.25 !important;
    color: var(--glass-text) !important;
}

[data-testid="stSidebar"] [data-testid="stRadio"] div[role="radiogroup"] {
    gap: 6px !important;
}

[data-testid="stSidebar"] [data-testid="stRadio"] label {
    padding: 0.56rem 0.85rem !important;
    border-radius: 12px !important;
    border: 1px solid transparent !important;
    transition:
        background 180ms var(--ease-snappy),
        border-color 180ms var(--ease-snappy),
        transform 180ms var(--ease-spring) !important;
}

[data-testid="stSidebar"] [data-testid="stRadio"] label:hover {
    background: var(--glass-seg-hover) !important;
    border-color: var(--glass-border-subtle) !important;
    transform: translateX(3px);
}

[data-testid="stSidebar"] [data-testid="stRadio"] label:has(input:checked) {
    background: linear-gradient(135deg, color-mix(in srgb, var(--glass-primary-1) 20%, transparent), color-mix(in srgb, var(--glass-primary-2) 14%, transparent)) !important;
    border-color: var(--glass-border-hover) !important;
    box-shadow:
        0 6px 18px var(--glass-shadow-color),
        inset 0 1px 0 var(--glass-specular-top) !important;
}

/* ==========================================================================
   6. BENTO GLASS CARDS + STAGGERED ENTRANCE + SPRING HOVER
   ========================================================================== */
[data-testid="stGridCellContent"] > [data-testid="stLayoutWrapper"] > [data-testid="stVerticalBlock"],
[data-testid="stColumn"] > [data-testid="stVerticalBlock"] > [data-testid="stLayoutWrapper"] > [data-testid="stVerticalBlock"],
[data-testid="stMainBlockContainer"] > [data-testid="stVerticalBlock"] > [data-testid="stLayoutWrapper"] > [data-testid="stVerticalBlock"],
[data-testid="stVerticalBlockBorderWrapper"],
[data-testid="stMetric"] {
    background: linear-gradient(
        145deg,
        var(--glass-card-top) 0%,
        var(--glass-card-mid) 54%,
        var(--glass-card-bot) 100%
    ) !important;
    backdrop-filter: blur(32px) saturate(210%) !important;
    -webkit-backdrop-filter: blur(32px) saturate(210%) !important;
    border: 1px solid var(--glass-border) !important;
    border-radius: 22px !important;
    box-shadow:
        0 14px 38px var(--glass-shadow-color),
        0 0 0 0.5px var(--glass-outer-ring),
        inset 0 1.5px 0 var(--glass-specular-top),
        inset 1px 0 0 color-mix(in srgb, var(--glass-specular-top) 55%, transparent),
        inset 0 -1.5px 0 var(--glass-specular-bottom) !important;
    transition:
        transform 320ms var(--ease-spring),
        border-color 240ms ease,
        background 260ms ease,
        box-shadow 300ms var(--ease-spring) !important;
}

[data-testid="stGridCellContent"] {
    animation: cardStaggerIn 460ms var(--ease-spring) both;
}
[data-testid="stGridCellContent"]:nth-child(2) { animation-delay: 50ms; }
[data-testid="stGridCellContent"]:nth-child(3) { animation-delay: 100ms; }
[data-testid="stGridCellContent"]:nth-child(4) { animation-delay: 150ms; }
[data-testid="stGridCellContent"]:nth-child(5) { animation-delay: 190ms; }
[data-testid="stGridCellContent"]:nth-child(6) { animation-delay: 230ms; }

[data-testid="stGridCellContent"] > [data-testid="stLayoutWrapper"] > [data-testid="stVerticalBlock"]:hover,
[data-testid="stColumn"] > [data-testid="stVerticalBlock"] > [data-testid="stLayoutWrapper"] > [data-testid="stVerticalBlock"]:hover,
[data-testid="stVerticalBlockBorderWrapper"]:hover,
[data-testid="stMetric"]:hover {
    background: linear-gradient(
        145deg,
        var(--glass-card-hover-top) 0%,
        var(--glass-card-hover-mid) 54%,
        var(--glass-card-hover-bot) 100%
    ) !important;
    border-color: var(--glass-border-hover) !important;
    box-shadow:
        0 20px 44px var(--glass-shadow-hover-color),
        0 0 0 1px var(--glass-outer-ring),
        0 0 28px var(--glass-glow-hover),
        inset 0 1.5px 0 var(--glass-specular-top),
        inset 0 -1px 0 var(--glass-specular-bottom) !important;
    transform: translateY(-4px) scale(1.005);
}

/* Hapus latar hitam solid pada sparkline st.metric */
[data-testid="stMetricChart"],
[data-testid="stMetricChart"] > div,
[data-testid="stMetricChart"] .vega-embed,
[data-testid="stMetricChart"] svg,
[data-testid="stMetricChart"] canvas {
    background: transparent !important;
    background-color: transparent !important;
    border: none !important;
}

[data-testid="stMetricChart"] svg rect.background,
[data-testid="stMetricChart"] svg path.background,
[data-testid="stMetricChart"] .marks rect:first-child {
    fill: transparent !important;
    stroke: transparent !important;
}

/* ==========================================================================
   7. TACTILE SPRING BUTTONS + LIQUID SHEEN + FOCUS-VISIBLE RING (WCAG AA)
   ========================================================================== */
[data-testid="stBaseButton-secondary"],
[data-testid="stBaseButton-primary"] {
    border-radius: 14px !important;
    position: relative;
    overflow: hidden;
    transition:
        transform 220ms var(--ease-spring),
        border-color 180ms ease,
        box-shadow 220ms var(--ease-spring),
        background 180ms ease,
        filter 180ms ease !important;
}

[data-testid="stBaseButton-secondary"] {
    background: var(--glass-control-bg) !important;
    color: var(--glass-text) !important;
    backdrop-filter: blur(18px) saturate(170%) !important;
    -webkit-backdrop-filter: blur(18px) saturate(170%) !important;
    border: 1px solid var(--glass-border) !important;
    box-shadow:
        0 4px 12px var(--glass-shadow-color),
        inset 0 1px 0 var(--glass-specular-top) !important;
}

[data-testid="stBaseButton-secondary"]:hover {
    background: var(--glass-control-hover) !important;
    border-color: var(--glass-border-hover) !important;
    transform: translateY(-2px);
}

[data-testid="stBaseButton-primary"] {
    background: linear-gradient(135deg, var(--glass-primary-1) 0%, var(--glass-primary-2) 100%) !important;
    color: #ffffff !important;
    border: 1px solid rgba(255, 255, 255, 0.34) !important;
    box-shadow:
        0 10px 26px var(--glass-primary-shadow),
        inset 0 1.5px 0 rgba(255, 255, 255, 0.42) !important;
}

[data-testid="stBaseButton-primary"]::after {
    content: "";
    position: absolute;
    inset: 0;
    background: linear-gradient(115deg, transparent 30%, rgba(255, 255, 255, 0.28) 50%, transparent 70%);
    transform: translateX(-120%);
    transition: transform 520ms var(--ease-spring);
    pointer-events: none;
}

[data-testid="stBaseButton-primary"]:hover {
    transform: translateY(-2px);
    filter: brightness(1.06);
    box-shadow:
        0 14px 32px var(--glass-primary-shadow),
        inset 0 1.5px 0 rgba(255, 255, 255, 0.5) !important;
}

[data-testid="stBaseButton-primary"]:hover::after {
    transform: translateX(120%);
}

[data-testid="stBaseButton-secondary"]:active,
[data-testid="stBaseButton-primary"]:active {
    transform: translateY(0) scale(0.98) !important;
}

button:focus-visible,
a:focus-visible,
input:focus-visible,
[tabindex]:focus-visible {
    outline: 2px solid var(--glass-focus-ring) !important;
    outline-offset: 2px !important;
}

/* ==========================================================================
   8. INPUTS, SEGMENTED CONTROLS, TABLES, TABS, EXPANDER & POPOVER KELOLA
   ========================================================================== */
[data-baseweb="select"] > div,
[data-baseweb="input"] > div,
[data-baseweb="textarea"] > div {
    background: var(--glass-control-bg) !important;
    backdrop-filter: blur(18px) saturate(170%) !important;
    -webkit-backdrop-filter: blur(18px) saturate(170%) !important;
    border: 1px solid var(--glass-border) !important;
    border-radius: 14px !important;
    box-shadow:
        0 0 0 1px var(--glass-outer-ring),
        inset 0 1px 0 var(--glass-specular-top);
    transition: border-color 180ms ease, box-shadow 180ms ease !important;
}

[data-baseweb="select"] > div:hover,
[data-baseweb="input"] > div:hover,
[data-baseweb="textarea"] > div:hover {
    border-color: var(--glass-border-hover) !important;
}

[data-testid="stButtonGroup"] [data-baseweb="button-group"],
[data-testid="stButtonGroup"] > div:last-child {
    background: var(--glass-control-bg) !important;
    background-color: var(--glass-control-bg) !important;
    backdrop-filter: blur(22px) saturate(185%) !important;
    -webkit-backdrop-filter: blur(22px) saturate(185%) !important;
    border: 1px solid var(--glass-border) !important;
    border-radius: 16px !important;
    padding: 4px !important;
    gap: 4px !important;
    box-shadow:
        0 6px 20px var(--glass-shadow-color),
        0 0 0 0.5px var(--glass-outer-ring),
        inset 0 1px 0 var(--glass-specular-top) !important;
}

[data-testid="stButtonGroup"] button,
[data-testid="stBaseButton-segmented_control"] {
    background: transparent !important;
    background-color: transparent !important;
    color: var(--glass-text) !important;
    border: 1px solid transparent !important;
    border-radius: 11px !important;
    box-shadow: none !important;
    transition: background 180ms ease, color 180ms ease, transform 180ms var(--ease-spring) !important;
}

[data-testid="stButtonGroup"] button:hover,
[data-testid="stBaseButton-segmented_control"]:hover {
    background: var(--glass-seg-hover) !important;
    background-color: var(--glass-seg-hover) !important;
}

[data-testid="stButtonGroup"] button[aria-pressed="true"],
[data-testid="stBaseButton-segmented_controlActive"] {
    background: linear-gradient(135deg, var(--glass-primary-1) 0%, var(--glass-primary-2) 100%) !important;
    color: #ffffff !important;
    border: 1px solid rgba(255, 255, 255, 0.36) !important;
    border-radius: 11px !important;
    box-shadow: 0 4px 14px var(--glass-primary-shadow), inset 0 1px 0 rgba(255, 255, 255, 0.42) !important;
}

[data-testid="stMarkdownContainer"] code,
code {
    background: var(--glass-code-bg) !important;
    color: var(--glass-code-text) !important;
    border: 1px solid var(--glass-border-subtle) !important;
    border-radius: 7px !important;
    padding: 0.12em 0.44em !important;
}

[data-testid="stCode"],
pre {
    background: var(--glass-control-bg) !important;
    border: 1px solid var(--glass-border-subtle) !important;
    border-radius: 12px !important;
}

[data-testid="stCode"] > div,
[data-testid="stCode"] pre,
pre code {
    background: transparent !important;
    border: none !important;
}

pre code {
    padding: 0 !important;
}

[data-testid="stTable"] {
    background: transparent !important;
    border-radius: 14px !important;
    overflow: hidden !important;
    border: 1px solid var(--glass-border-subtle) !important;
}

[data-testid="stTable"] table,
[data-testid="stTable"] thead,
[data-testid="stTable"] tbody,
[data-testid="stTable"] tr,
[data-testid="stTable"] td {
    background: transparent !important;
    border-color: var(--glass-border-subtle) !important;
    color: var(--glass-text) !important;
}

[data-testid="stTable"] th {
    background: var(--glass-table-header-bg) !important;
    border-color: var(--glass-border-subtle) !important;
    color: var(--glass-text) !important;
}

[data-testid="stDataFrame"] {
    border-radius: 16px !important;
    overflow: hidden !important;
    border: 1px solid var(--glass-border) !important;
    box-shadow:
        0 10px 28px var(--glass-shadow-color),
        0 0 0 1px var(--glass-outer-ring);
}

.katex-display {
    margin: 0.55rem 0 !important;
    overflow-x: auto;
    overflow-y: hidden;
}

.katex,
.katex-display {
    color: var(--glass-text) !important;
}

/* Popover Kelola (portal BaseWeb): selalu selaras dengan tema aktif Streamlit (Light/Dark) */
[data-baseweb="popover"] > div,
[data-testid="stPopoverBody"] {
    background: color-mix(in srgb, var(--secondary-background-color, #0f1b2d) 92%, transparent) !important;
    backdrop-filter: blur(28px) saturate(190%) !important;
    -webkit-backdrop-filter: blur(28px) saturate(190%) !important;
    border: 1px solid color-mix(in srgb, var(--text-color, #eef4f7) 18%, transparent) !important;
    border-radius: 18px !important;
    color: var(--text-color, #eef4f7) !important;
    box-shadow:
        0 22px 52px rgba(0, 0, 0, 0.38),
        inset 0 1px 0 color-mix(in srgb, var(--text-color, #ffffff) 16%, transparent) !important;
}

[data-testid="stPopoverBody"] label,
[data-testid="stPopoverBody"] [data-testid="stWidgetLabel"] p,
[data-testid="stPopoverBody"] [data-testid="stMarkdownContainer"] p,
[data-testid="stPopoverBody"] [data-testid="stMarkdownContainer"] strong {
    color: var(--text-color, #eef4f7) !important;
}

[data-testid="stPopoverBody"] [data-testid="stCaptionContainer"],
[data-testid="stPopoverBody"] [data-testid="stCaptionContainer"] p {
    color: color-mix(in srgb, var(--text-color, #eef4f7) 72%, transparent) !important;
}

[data-testid="stPopoverBody"] [data-testid="stBaseButton-secondary"] {
    background: color-mix(in srgb, var(--background-color, #081320) 68%, transparent) !important;
    color: var(--text-color, #eef4f7) !important;
    border: 1px solid color-mix(in srgb, var(--text-color, #eef4f7) 20%, transparent) !important;
}

[data-testid="stPopoverBody"] [data-testid="stBaseButton-secondary"]:hover {
    background: color-mix(in srgb, var(--text-color, #eef4f7) 14%, transparent) !important;
    border-color: color-mix(in srgb, var(--text-color, #eef4f7) 36%, transparent) !important;
}

[data-testid="stPopoverBody"] [data-baseweb="input"] > div,
[data-testid="stPopoverBody"] [data-baseweb="select"] > div {
    background: color-mix(in srgb, var(--background-color, #081320) 76%, transparent) !important;
    border: 1px solid color-mix(in srgb, var(--text-color, #eef4f7) 18%, transparent) !important;
    color: var(--text-color, #eef4f7) !important;
}

[data-testid="stPopoverBody"] [data-testid="stButtonGroup"] [data-baseweb="button-group"],
[data-testid="stPopoverBody"] [data-testid="stButtonGroup"] > div:last-child {
    background: color-mix(in srgb, var(--background-color, #081320) 76%, transparent) !important;
    border: 1px solid color-mix(in srgb, var(--text-color, #eef4f7) 18%, transparent) !important;
}

[data-testid="stPopoverBody"] [data-testid="stBaseButton-segmented_control"] {
    color: var(--text-color, #eef4f7) !important;
}

[data-testid="stExpander"] {
    background: linear-gradient(
        145deg,
        var(--glass-card-top) 0%,
        var(--glass-card-mid) 55%,
        var(--glass-card-bot) 100%
    ) !important;
    backdrop-filter: blur(22px) saturate(180%) !important;
    -webkit-backdrop-filter: blur(22px) saturate(180%) !important;
    border: 1px solid var(--glass-border) !important;
    border-radius: 18px !important;
    box-shadow:
        0 12px 34px var(--glass-shadow-color),
        0 0 0 1px var(--glass-outer-ring),
        inset 0 1.5px 0 var(--glass-specular-top),
        inset 0 -1px 0 var(--glass-specular-bottom) !important;
    overflow: hidden !important;
}

[data-testid="stExpander"] details {
    border: none !important;
    background: transparent !important;
}

[data-testid="stAlert"] {
    border-radius: 16px !important;
    backdrop-filter: blur(16px) saturate(160%) !important;
    -webkit-backdrop-filter: blur(16px) saturate(160%) !important;
    border: 1px solid var(--glass-border-subtle) !important;
    box-shadow:
        0 8px 24px var(--glass-shadow-color),
        inset 0 1px 0 var(--glass-specular-top) !important;
}

[data-testid="stFileUploaderDropzone"] {
    background: var(--glass-control-bg) !important;
    backdrop-filter: blur(18px) saturate(170%) !important;
    -webkit-backdrop-filter: blur(18px) saturate(170%) !important;
    border: 1.5px dashed var(--glass-border-hover) !important;
    border-radius: 16px !important;
    box-shadow:
        0 8px 24px var(--glass-shadow-color),
        inset 0 1px 0 var(--glass-specular-top) !important;
    transition: background 180ms ease, border-color 180ms ease !important;
}

[data-testid="stFileUploaderDropzone"]:hover {
    background: var(--glass-control-hover) !important;
}

[data-testid="stTabs"] [data-baseweb="tab-list"] {
    background: var(--glass-control-bg) !important;
    backdrop-filter: blur(18px) saturate(170%) !important;
    -webkit-backdrop-filter: blur(18px) saturate(170%) !important;
    border: 1px solid var(--glass-border) !important;
    border-radius: 14px !important;
    padding: 4px !important;
    gap: 4px !important;
    box-shadow:
        0 0 0 1px var(--glass-outer-ring),
        inset 0 1px 0 var(--glass-specular-top) !important;
}

[data-testid="stTabs"] [data-baseweb="tab"] {
    border-radius: 10px !important;
    color: var(--glass-text-muted) !important;
    padding: 0.45rem 0.9rem !important;
    transition: background 160ms ease, color 160ms ease !important;
}

[data-testid="stTabs"] [data-baseweb="tab"]:hover {
    background: var(--glass-seg-hover) !important;
    color: var(--glass-text) !important;
}

[data-testid="stTabs"] [data-baseweb="tab"][aria-selected="true"] {
    background: linear-gradient(135deg, var(--glass-primary-1) 0%, var(--glass-primary-2) 100%) !important;
    color: #ffffff !important;
    box-shadow: 0 4px 14px var(--glass-primary-shadow), inset 0 1px 0 rgba(255, 255, 255, 0.36) !important;
}

[data-testid="stTabs"] [data-baseweb="tab-highlight"] {
    display: none !important;
}

/* ==========================================================================
   9. ACCESSIBILITY: REDUCED MOTION FALLBACK
   ========================================================================== */
@media (prefers-reduced-motion: reduce) {
    [data-testid="stApp"]::before,
    [data-testid="stMainBlockContainer"],
    [data-testid="stGridCellContent"],
    [data-testid="stGridCellContent"] > [data-testid="stLayoutWrapper"] > [data-testid="stVerticalBlock"],
    [data-testid="stColumn"] > [data-testid="stVerticalBlock"] > [data-testid="stLayoutWrapper"] > [data-testid="stVerticalBlock"],
    [data-testid="stVerticalBlockBorderWrapper"],
    [data-testid="stMetric"],
    [data-testid="stSidebar"] [data-testid="stRadio"] label,
    [data-testid="stBaseButton-secondary"],
    [data-testid="stBaseButton-primary"],
    [data-testid="stBaseButton-primary"]::after,
    [data-testid="stBaseButton-segmented_control"],
    [data-testid="stFileUploaderDropzone"],
    [data-testid="stTabs"] [data-baseweb="tab"] {
        animation: none !important;
        transition: none !important;
        transform: none !important;
    }
}
</style>
"""
    st.html(css)
