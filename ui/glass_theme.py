"""Lapisan tema iPhone Liquid Glass (adaptif real-time Light & Dark via CSS light-dark) untuk Streamlit 1.68."""

from __future__ import annotations

import streamlit as st


def inject_glass_theme() -> None:
    """
    Suntikkan CSS iPhone Liquid Glass yang merespons pergantian tema Light/Dark
    Streamlit secara real-time di sisi browser melalui CSS `light-dark(...)`
    (mengikuti `color-scheme` yang disetel langsung oleh Streamlit 1.68).
    """
    css = """
<style>
/* Token warna adaptif otomatis mengikuti color-scheme aktif (Light / Dark) dari Streamlit */
[data-testid="stApp"],
[data-testid="stAppViewContainer"],
[data-testid="stSidebar"],
[data-testid="stHeader"],
[data-testid="stPopoverBody"] {
    --glass-bg-1: light-dark(#d8eaf8, #050a14);
    --glass-bg-2: light-dark(#e3f2f3, #081320);
    --glass-bg-3: light-dark(#e2e7fb, #071019);
    --glass-orb-1: light-dark(rgba(20, 184, 166, 0.34), rgba(45, 212, 191, 0.34));
    --glass-orb-2: light-dark(rgba(59, 130, 246, 0.32), rgba(56, 130, 246, 0.32));
    --glass-orb-3: light-dark(rgba(139, 92, 246, 0.24), rgba(139, 92, 246, 0.26));
    --glass-orb-4: light-dark(rgba(16, 185, 129, 0.26), rgba(16, 185, 129, 0.24));

    --glass-card-top: light-dark(rgba(255, 255, 255, 0.62), rgba(255, 255, 255, 0.14));
    --glass-card-mid: light-dark(rgba(255, 255, 255, 0.38), rgba(255, 255, 255, 0.05));
    --glass-card-bot: light-dark(rgba(255, 255, 255, 0.52), rgba(255, 255, 255, 0.09));

    --glass-card-hover-top: light-dark(rgba(255, 255, 255, 0.78), rgba(255, 255, 255, 0.20));
    --glass-card-hover-mid: light-dark(rgba(255, 255, 255, 0.54), rgba(255, 255, 255, 0.08));
    --glass-card-hover-bot: light-dark(rgba(255, 255, 255, 0.68), rgba(255, 255, 255, 0.13));

    --glass-sidebar-top: light-dark(rgba(255, 255, 255, 0.56), rgba(255, 255, 255, 0.10));
    --glass-sidebar-bot: light-dark(rgba(236, 246, 252, 0.44), rgba(14, 24, 38, 0.42));
    --glass-header-bg: light-dark(rgba(236, 246, 253, 0.52), rgba(7, 14, 26, 0.36));

    --glass-control-bg: light-dark(rgba(255, 255, 255, 0.56), rgba(255, 255, 255, 0.09));
    --glass-control-hover: light-dark(rgba(255, 255, 255, 0.80), rgba(255, 255, 255, 0.17));
    --glass-popover-bg: light-dark(rgba(255, 255, 255, 0.88), rgba(12, 22, 36, 0.82));

    --glass-border: light-dark(rgba(255, 255, 255, 0.82), rgba(255, 255, 255, 0.22));
    --glass-border-hover: light-dark(rgba(15, 118, 110, 0.38), rgba(255, 255, 255, 0.42));
    --glass-border-subtle: light-dark(rgba(15, 45, 75, 0.12), rgba(255, 255, 255, 0.14));
    --glass-outer-ring: light-dark(rgba(15, 45, 75, 0.08), rgba(255, 255, 255, 0.04));
    --glass-specular-top: light-dark(rgba(255, 255, 255, 0.96), rgba(255, 255, 255, 0.36));
    --glass-specular-bottom: light-dark(rgba(15, 45, 75, 0.06), rgba(255, 255, 255, 0.08));

    --glass-shadow-color: light-dark(rgba(15, 35, 66, 0.10), rgba(0, 0, 0, 0.34));
    --glass-shadow-hover-color: light-dark(rgba(15, 35, 66, 0.16), rgba(0, 0, 0, 0.44));
    --glass-glow-hover: light-dark(rgba(14, 165, 233, 0.14), rgba(45, 212, 191, 0.14));

    --glass-primary-1: light-dark(rgba(15, 118, 110, 0.92), rgba(20, 184, 166, 0.86));
    --glass-primary-2: light-dark(rgba(2, 132, 199, 0.88), rgba(14, 165, 233, 0.82));
    --glass-primary-shadow: light-dark(rgba(15, 118, 110, 0.24), rgba(20, 184, 166, 0.35));

    --glass-seg-hover: light-dark(rgba(15, 118, 110, 0.10), rgba(255, 255, 255, 0.12));
    --glass-code-bg: light-dark(rgba(15, 118, 110, 0.10), rgba(255, 255, 255, 0.11));
    --glass-code-text: light-dark(#0f3d3e, #e0f7f4);
    --glass-table-header-bg: light-dark(rgba(15, 118, 110, 0.08), rgba(255, 255, 255, 0.08));
    --glass-text: light-dark(#0f172a, #eef4f7);
    --glass-text-muted: light-dark(#334155, #cbd5e1);
}

@keyframes glassFadeIn {
    from { opacity: 0; transform: translateY(6px); }
    to { opacity: 1; transform: translateY(0); }
}

/* 1. Kanvas latar aurora penuh (otomatis berubah terang/gelap mengikuti tema) */
[data-testid="stApp"],
[data-testid="stAppViewContainer"] {
    background:
        radial-gradient(52% 44% at 12% 8%, var(--glass-orb-1) 0%, transparent 68%),
        radial-gradient(48% 46% at 88% 12%, var(--glass-orb-2) 0%, transparent 68%),
        radial-gradient(54% 48% at 76% 88%, var(--glass-orb-3) 0%, transparent 70%),
        radial-gradient(46% 44% at 18% 84%, var(--glass-orb-4) 0%, transparent 68%),
        linear-gradient(160deg, var(--glass-bg-1) 0%, var(--glass-bg-2) 48%, var(--glass-bg-3) 100%) !important;
    background-attachment: fixed !important;
    color: var(--glass-text) !important;
}

/* 2. Header atas transparan dengan frosted blur */
[data-testid="stHeader"] {
    background: var(--glass-header-bg) !important;
    backdrop-filter: blur(22px) saturate(180%) !important;
    -webkit-backdrop-filter: blur(22px) saturate(180%) !important;
    border-bottom: 1px solid var(--glass-border-subtle) !important;
}

/* 3. Ruang atas agar judul halaman tidak terpotong & animasi masuk halus */
[data-testid="stMainBlockContainer"] {
    padding-top: 3.6rem !important;
    animation: glassFadeIn 260ms cubic-bezier(0.22, 1, 0.36, 1);
}

/* 3b. Hierarki tipografi proporsional & kontras terjaga di Light maupun Dark */
[data-testid="stMainBlockContainer"] h1 {
    font-size: clamp(1.65rem, 2.2vw, 2.05rem) !important;
    font-weight: 700 !important;
    letter-spacing: -0.028em !important;
    line-height: 1.2 !important;
    margin-top: 0 !important;
    padding-top: 0.15rem !important;
    color: var(--glass-text) !important;
}

[data-testid="stMainBlockContainer"] h2 {
    font-size: 1.28rem !important;
    font-weight: 650 !important;
    letter-spacing: -0.018em !important;
    line-height: 1.3 !important;
    color: var(--glass-text) !important;
}

[data-testid="stMainBlockContainer"] h3 {
    font-size: 1.04rem !important;
    font-weight: 600 !important;
    letter-spacing: -0.01em !important;
    line-height: 1.35 !important;
    color: var(--glass-text) !important;
}

[data-testid="stMainBlockContainer"] [data-testid="stMarkdownContainer"] p,
[data-testid="stMainBlockContainer"] [data-testid="stMarkdownContainer"] li {
    font-size: 0.92rem;
    line-height: 1.6;
}

[data-testid="stCaptionContainer"],
[data-testid="stCaptionContainer"] p {
    font-size: 0.81rem !important;
    line-height: 1.48 !important;
    color: var(--glass-text-muted) !important;
}

[data-testid="stMetricLabel"],
[data-testid="stMetricLabel"] p {
    font-size: 0.80rem !important;
    font-weight: 500 !important;
    color: var(--glass-text-muted) !important;
}

[data-testid="stMetricValue"],
[data-testid="stMetricValue"] > div {
    font-size: 1.52rem !important;
    font-weight: 700 !important;
    font-variant-numeric: tabular-nums !important;
    letter-spacing: -0.02em !important;
    line-height: 1.2 !important;
    color: var(--glass-text) !important;
}

[data-testid="stMetricDelta"] {
    font-variant-numeric: tabular-nums !important;
}

[data-testid="stSidebar"] h3 {
    font-size: 1.12rem !important;
    font-weight: 700 !important;
    letter-spacing: -0.02em !important;
    line-height: 1.28 !important;
    color: var(--glass-text) !important;
}

/* 4. Sidebar bergaya panel Liquid Glass iOS */
[data-testid="stSidebar"],
[data-testid="stSidebar"] > div:first-child {
    background: linear-gradient(180deg, var(--glass-sidebar-top) 0%, var(--glass-sidebar-bot) 100%) !important;
    backdrop-filter: blur(30px) saturate(190%) !important;
    -webkit-backdrop-filter: blur(30px) saturate(190%) !important;
}

[data-testid="stSidebar"] {
    border-right: 1px solid var(--glass-border) !important;
    box-shadow:
        6px 0 32px var(--glass-shadow-color),
        1px 0 0 var(--glass-outer-ring),
        inset -1px 0 0 var(--glass-specular-bottom);
}

/* 5. Kartu Liquid Glass (DOM aktual Streamlit 1.68) */
[data-testid="stGridCellContent"] > [data-testid="stLayoutWrapper"] > [data-testid="stVerticalBlock"],
[data-testid="stColumn"] > [data-testid="stVerticalBlock"] > [data-testid="stLayoutWrapper"] > [data-testid="stVerticalBlock"],
[data-testid="stMainBlockContainer"] > [data-testid="stVerticalBlock"] > [data-testid="stLayoutWrapper"] > [data-testid="stVerticalBlock"],
[data-testid="stVerticalBlockBorderWrapper"],
[data-testid="stMetric"] {
    background: linear-gradient(
        145deg,
        var(--glass-card-top) 0%,
        var(--glass-card-mid) 55%,
        var(--glass-card-bot) 100%
    ) !important;
    backdrop-filter: blur(26px) saturate(190%) !important;
    -webkit-backdrop-filter: blur(26px) saturate(190%) !important;
    border: 1px solid var(--glass-border) !important;
    border-radius: 20px !important;
    box-shadow:
        0 12px 34px var(--glass-shadow-color),
        0 0 0 1px var(--glass-outer-ring),
        inset 0 1.5px 0 var(--glass-specular-top),
        inset 0 -1px 0 var(--glass-specular-bottom) !important;
    transition:
        transform 200ms cubic-bezier(0.22, 1, 0.36, 1),
        border-color 200ms ease,
        background 200ms ease,
        box-shadow 200ms ease !important;
}

[data-testid="stGridCellContent"] > [data-testid="stLayoutWrapper"] > [data-testid="stVerticalBlock"]:hover,
[data-testid="stColumn"] > [data-testid="stVerticalBlock"] > [data-testid="stLayoutWrapper"] > [data-testid="stVerticalBlock"]:hover,
[data-testid="stVerticalBlockBorderWrapper"]:hover,
[data-testid="stMetric"]:hover {
    background: linear-gradient(
        145deg,
        var(--glass-card-hover-top) 0%,
        var(--glass-card-hover-mid) 55%,
        var(--glass-card-hover-bot) 100%
    ) !important;
    border-color: var(--glass-border-hover) !important;
    box-shadow:
        0 18px 42px var(--glass-shadow-hover-color),
        0 0 0 1px var(--glass-outer-ring),
        0 0 24px var(--glass-glow-hover),
        inset 0 1.5px 0 var(--glass-specular-top),
        inset 0 -1px 0 var(--glass-specular-bottom) !important;
    transform: translateY(-3px);
}

/* 5b. Hapus latar hitam solid pada sparkline st.metric */
[data-testid="stMetricChart"] {
    background: transparent !important;
    background-color: transparent !important;
    border: none !important;
    border-radius: 12px !important;
    overflow: hidden !important;
}

[data-testid="stMetricChart"] > div,
[data-testid="stMetricChart"] .vega-embed,
[data-testid="stMetricChart"] svg,
[data-testid="stMetricChart"] canvas {
    background: transparent !important;
    background-color: transparent !important;
    border: none !important;
}

[data-testid="stMetricChart"] svg rect.background,
[data-testid="stMetricChart"] svg path.background {
    fill: transparent !important;
    stroke: transparent !important;
}

[data-testid="stMetricChart"] .marks rect:first-child {
    fill: transparent !important;
}

/* 6. Tombol kapsul Liquid Glass */
[data-testid="stBaseButton-secondary"],
[data-testid="stBaseButton-primary"] {
    border-radius: 14px !important;
    transition:
        transform 170ms cubic-bezier(0.22, 1, 0.36, 1),
        border-color 170ms ease,
        box-shadow 170ms ease,
        background 170ms ease !important;
}

[data-testid="stBaseButton-secondary"] {
    background: var(--glass-control-bg) !important;
    color: var(--glass-text) !important;
    backdrop-filter: blur(18px) saturate(170%) !important;
    -webkit-backdrop-filter: blur(18px) saturate(170%) !important;
    border: 1px solid var(--glass-border) !important;
    box-shadow:
        0 0 0 1px var(--glass-outer-ring),
        inset 0 1px 0 var(--glass-specular-top) !important;
}

[data-testid="stBaseButton-secondary"]:hover {
    background: var(--glass-control-hover) !important;
    border-color: var(--glass-border-hover) !important;
    transform: translateY(-1px);
}

[data-testid="stBaseButton-primary"] {
    background: linear-gradient(135deg, var(--glass-primary-1) 0%, var(--glass-primary-2) 100%) !important;
    color: #ffffff !important;
    border: 1px solid rgba(255, 255, 255, 0.34) !important;
    box-shadow:
        0 8px 22px var(--glass-primary-shadow),
        inset 0 1.5px 0 rgba(255, 255, 255, 0.42) !important;
}

[data-testid="stBaseButton-primary"]:hover {
    transform: translateY(-1px);
    filter: brightness(1.06);
}

/* 7. Input, selectbox, segmented control, expander, popover & tabel kaca */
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
}

[data-testid="stButtonGroup"] [data-baseweb="button-group"],
[data-testid="stButtonGroup"] > div:last-child {
    background: var(--glass-control-bg) !important;
    backdrop-filter: blur(18px) saturate(170%) !important;
    -webkit-backdrop-filter: blur(18px) saturate(170%) !important;
    border: 1px solid var(--glass-border) !important;
    border-radius: 14px !important;
    padding: 3px !important;
    box-shadow:
        0 0 0 1px var(--glass-outer-ring),
        inset 0 1px 0 var(--glass-specular-top);
}

[data-testid="stBaseButton-segmented_control"] {
    background: transparent !important;
    color: var(--glass-text) !important;
    border: 1px solid transparent !important;
    border-radius: 10px !important;
    box-shadow: none !important;
    transition: background 150ms ease, color 150ms ease !important;
}

[data-testid="stBaseButton-segmented_control"]:hover {
    background: var(--glass-seg-hover) !important;
}

[data-testid="stBaseButton-segmented_controlActive"] {
    background: linear-gradient(135deg, var(--glass-primary-1) 0%, var(--glass-primary-2) 100%) !important;
    color: #ffffff !important;
    border: 1px solid rgba(255, 255, 255, 0.36) !important;
    border-radius: 10px !important;
    box-shadow: 0 4px 14px var(--glass-primary-shadow), inset 0 1px 0 rgba(255, 255, 255, 0.40) !important;
}

/* 7b. Chip kode inline & blok kode kaca transparan */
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

/* 7c. Tabel st.table & st.dataframe menyatu dengan kartu kaca */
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

/* 7d. Rumus KaTeX / st.latex kontras tajam di Light maupun Dark */
.katex-display {
    margin: 0.55rem 0 !important;
    overflow-x: auto;
    overflow-y: hidden;
}

.katex,
.katex-display {
    color: var(--glass-text) !important;
}

/* Popover Kelola (portal BaseWeb): gunakan token tema aktif Streamlit agar tidak pernah putih pucat di mode Dark */
[data-baseweb="popover"] > div,
[data-testid="stPopoverBody"] {
    background: color-mix(in srgb, var(--secondary-background-color, #0f1b2d) 90%, transparent) !important;
    backdrop-filter: blur(28px) saturate(190%) !important;
    -webkit-backdrop-filter: blur(28px) saturate(190%) !important;
    border: 1px solid color-mix(in srgb, var(--text-color, #eef4f7) 18%, transparent) !important;
    border-radius: 18px !important;
    color: var(--text-color, #eef4f7) !important;
    box-shadow:
        0 20px 48px rgba(0, 0, 0, 0.36),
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

/* 7e. Alert, file uploader dropzone, dan tabs bergaya Liquid Glass */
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
    transition: background 150ms ease, color 150ms ease !important;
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

/* 8. Hormati preferensi aksesibilitas reduced-motion */
@media (prefers-reduced-motion: reduce) {
    [data-testid="stMainBlockContainer"],
    [data-testid="stGridCellContent"] > [data-testid="stLayoutWrapper"] > [data-testid="stVerticalBlock"],
    [data-testid="stColumn"] > [data-testid="stVerticalBlock"] > [data-testid="stLayoutWrapper"] > [data-testid="stVerticalBlock"],
    [data-testid="stMetric"],
    [data-testid="stBaseButton-secondary"],
    [data-testid="stBaseButton-primary"],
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
