"""Lapisan tema iPhone Liquid Glass (Frosted Glassmorphism adaptif Dark & Light) untuk Streamlit 1.68."""

from __future__ import annotations

import streamlit as st

_DARK_TOKENS = """
    /* Wallpaper aurora bercahaya agar efek blur kaca (backdrop-filter) terlihat nyata */
    --glass-app-bg:
        radial-gradient(52% 44% at 12% 8%, rgba(45, 212, 191, 0.34) 0%, rgba(45, 212, 191, 0.0) 68%),
        radial-gradient(48% 46% at 88% 12%, rgba(56, 130, 246, 0.32) 0%, rgba(56, 130, 246, 0.0) 68%),
        radial-gradient(54% 48% at 76% 88%, rgba(139, 92, 246, 0.26) 0%, rgba(139, 92, 246, 0.0) 70%),
        radial-gradient(46% 44% at 18% 84%, rgba(16, 185, 129, 0.24) 0%, rgba(16, 185, 129, 0.0) 68%),
        linear-gradient(160deg, #050a14 0%, #081320 48%, #071019 100%);

    /* Permukaan kaca cair (Liquid Glass) yang benar-benar transparan */
    --glass-card-bg: linear-gradient(
        145deg,
        rgba(255, 255, 255, 0.14) 0%,
        rgba(255, 255, 255, 0.05) 55%,
        rgba(255, 255, 255, 0.09) 100%
    );
    --glass-card-bg-hover: linear-gradient(
        145deg,
        rgba(255, 255, 255, 0.20) 0%,
        rgba(255, 255, 255, 0.08) 55%,
        rgba(255, 255, 255, 0.13) 100%
    );
    --glass-sidebar-bg: linear-gradient(
        180deg,
        rgba(255, 255, 255, 0.10) 0%,
        rgba(14, 24, 38, 0.42) 100%
    );
    --glass-header-bg: rgba(7, 14, 26, 0.36);
    --glass-control-bg: rgba(255, 255, 255, 0.09);
    --glass-control-hover: rgba(255, 255, 255, 0.17);
    --glass-popover-bg: rgba(12, 22, 36, 0.72);

    /* Tepi cahaya kaca (specular rim) khas iOS Liquid Glass */
    --glass-border: rgba(255, 255, 255, 0.22);
    --glass-border-hover: rgba(255, 255, 255, 0.42);
    --glass-border-subtle: rgba(255, 255, 255, 0.14);
    --glass-specular-top: rgba(255, 255, 255, 0.36);
    --glass-specular-bottom: rgba(255, 255, 255, 0.08);
    --glass-shadow: 0 12px 36px rgba(0, 0, 0, 0.34);
    --glass-shadow-hover: 0 18px 44px rgba(0, 0, 0, 0.44), 0 0 24px rgba(45, 212, 191, 0.14);
    --glass-primary-bg: linear-gradient(135deg, rgba(20, 184, 166, 0.86) 0%, rgba(14, 165, 233, 0.82) 100%);
    --glass-primary-shadow: 0 8px 24px rgba(20, 184, 166, 0.35);
    --glass-seg-hover: rgba(255, 255, 255, 0.12);
    --glass-code-bg: rgba(255, 255, 255, 0.11);
    --glass-code-text: #e0f7f4;
    --glass-table-header-bg: rgba(255, 255, 255, 0.08);
"""

_LIGHT_TOKENS = """
    /* Wallpaper aurora pastel terang khas iOS Light Glass */
    --glass-app-bg:
        radial-gradient(52% 44% at 10% 8%, rgba(45, 212, 191, 0.30) 0%, rgba(45, 212, 191, 0.0) 68%),
        radial-gradient(48% 46% at 90% 12%, rgba(96, 165, 250, 0.28) 0%, rgba(96, 165, 250, 0.0) 68%),
        radial-gradient(54% 48% at 78% 88%, rgba(167, 139, 250, 0.22) 0%, rgba(167, 139, 250, 0.0) 70%),
        radial-gradient(46% 44% at 16% 84%, rgba(52, 211, 153, 0.22) 0%, rgba(52, 211, 153, 0.0) 68%),
        linear-gradient(160deg, #e7f2f8 0%, #eef6f7 50%, #edf1fb 100%);

    --glass-card-bg: linear-gradient(
        145deg,
        rgba(255, 255, 255, 0.68) 0%,
        rgba(255, 255, 255, 0.40) 55%,
        rgba(255, 255, 255, 0.54) 100%
    );
    --glass-card-bg-hover: linear-gradient(
        145deg,
        rgba(255, 255, 255, 0.82) 0%,
        rgba(255, 255, 255, 0.56) 55%,
        rgba(255, 255, 255, 0.68) 100%
    );
    --glass-sidebar-bg: linear-gradient(
        180deg,
        rgba(255, 255, 255, 0.58) 0%,
        rgba(255, 255, 255, 0.36) 100%
    );
    --glass-header-bg: rgba(240, 247, 252, 0.45);
    --glass-control-bg: rgba(255, 255, 255, 0.56);
    --glass-control-hover: rgba(255, 255, 255, 0.82);
    --glass-popover-bg: rgba(255, 255, 255, 0.78);

    --glass-border: rgba(255, 255, 255, 0.75);
    --glass-border-hover: rgba(15, 118, 110, 0.42);
    --glass-border-subtle: rgba(255, 255, 255, 0.55);
    --glass-specular-top: rgba(255, 255, 255, 0.96);
    --glass-specular-bottom: rgba(15, 23, 42, 0.05);
    --glass-shadow: 0 10px 30px rgba(15, 23, 42, 0.08);
    --glass-shadow-hover: 0 16px 38px rgba(15, 23, 42, 0.13);
    --glass-primary-bg: linear-gradient(135deg, rgba(15, 118, 110, 0.90) 0%, rgba(2, 132, 199, 0.86) 100%);
    --glass-primary-shadow: 0 8px 20px rgba(15, 118, 110, 0.25);
    --glass-seg-hover: rgba(15, 118, 110, 0.08);
    --glass-code-bg: rgba(15, 118, 110, 0.09);
    --glass-code-text: #0f3d3e;
    --glass-table-header-bg: rgba(15, 118, 110, 0.06);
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
    """Suntikkan CSS iPhone Liquid Glass untuk Streamlit 1.68 (menargetkan DOM aktual)."""
    theme_type = _detect_theme_type()

    if theme_type == "light":
        token_css = f":root, [data-testid='stApp'], [data-testid='stAppViewContainer'] {{{_LIGHT_TOKENS}}}"
    elif theme_type == "dark":
        token_css = f":root, [data-testid='stApp'], [data-testid='stAppViewContainer'] {{{_DARK_TOKENS}}}"
    else:
        token_css = (
            f":root, [data-testid='stApp'], [data-testid='stAppViewContainer'] {{{_DARK_TOKENS}}}\n"
            f"@media (prefers-color-scheme: light) {{\n"
            f"  :root, [data-testid='stApp'], [data-testid='stAppViewContainer'] {{{_LIGHT_TOKENS}}}\n"
            f"}}"
        )

    css = f"""
<style>
{token_css}

@keyframes glassFadeIn {{
    from {{ opacity: 0; transform: translateY(6px); }}
    to {{ opacity: 1; transform: translateY(0); }}
}}

/* 1. Kanvas latar aurora penuh agar efek blur kaca terlihat hidup */
[data-testid="stApp"],
[data-testid="stAppViewContainer"] {{
    background: var(--glass-app-bg) !important;
    background-attachment: fixed !important;
}}

/* 2. Header atas transparan dengan frosted blur */
[data-testid="stHeader"] {{
    background: var(--glass-header-bg) !important;
    backdrop-filter: blur(22px) saturate(180%) !important;
    -webkit-backdrop-filter: blur(22px) saturate(180%) !important;
    border-bottom: 1px solid var(--glass-border-subtle) !important;
}}

/* 3. Ruang atas agar judul halaman tidak terpotong & animasi masuk halus */
[data-testid="stMainBlockContainer"] {{
    padding-top: 3.6rem !important;
    animation: glassFadeIn 260ms cubic-bezier(0.22, 1, 0.36, 1);
}}

/* 3b. Hierarki tipografi proporsional (Plus Jakarta Sans + JetBrains Mono) */
[data-testid="stMainBlockContainer"] h1 {{
    font-size: clamp(1.65rem, 2.2vw, 2.05rem) !important;
    font-weight: 700 !important;
    letter-spacing: -0.028em !important;
    line-height: 1.2 !important;
    margin-top: 0 !important;
    padding-top: 0.15rem !important;
}}

[data-testid="stMainBlockContainer"] h2 {{
    font-size: 1.28rem !important;
    font-weight: 650 !important;
    letter-spacing: -0.018em !important;
    line-height: 1.3 !important;
}}

[data-testid="stMainBlockContainer"] h3 {{
    font-size: 1.04rem !important;
    font-weight: 600 !important;
    letter-spacing: -0.01em !important;
    line-height: 1.35 !important;
}}

[data-testid="stMainBlockContainer"] [data-testid="stMarkdownContainer"] p,
[data-testid="stMainBlockContainer"] [data-testid="stMarkdownContainer"] li {{
    font-size: 0.92rem;
    line-height: 1.6;
}}

[data-testid="stCaptionContainer"],
[data-testid="stCaptionContainer"] p {{
    font-size: 0.81rem !important;
    line-height: 1.48 !important;
    opacity: 0.78;
}}

[data-testid="stMetricLabel"],
[data-testid="stMetricLabel"] p {{
    font-size: 0.80rem !important;
    font-weight: 500 !important;
    opacity: 0.82;
}}

[data-testid="stMetricValue"],
[data-testid="stMetricValue"] > div {{
    font-size: 1.52rem !important;
    font-weight: 700 !important;
    font-variant-numeric: tabular-nums !important;
    letter-spacing: -0.02em !important;
    line-height: 1.2 !important;
}}

[data-testid="stMetricDelta"] {{
    font-variant-numeric: tabular-nums !important;
}}

[data-testid="stSidebar"] h3 {{
    font-size: 1.12rem !important;
    font-weight: 700 !important;
    letter-spacing: -0.02em !important;
    line-height: 1.28 !important;
}}

/* 4. Sidebar bergaya panel Liquid Glass iOS */
[data-testid="stSidebar"],
[data-testid="stSidebar"] > div:first-child {{
    background: var(--glass-sidebar-bg) !important;
    backdrop-filter: blur(30px) saturate(190%) !important;
    -webkit-backdrop-filter: blur(30px) saturate(190%) !important;
}}

[data-testid="stSidebar"] {{
    border-right: 1px solid var(--glass-border) !important;
    box-shadow: 6px 0 32px rgba(0, 0, 0, 0.22), inset -1px 0 0 var(--glass-specular-bottom);
}}

/* 5. Kartu Liquid Glass (menargetkan DOM aktual Streamlit 1.68: stGridCellContent, stColumn, stMainBlockContainer) */
[data-testid="stGridCellContent"] > [data-testid="stLayoutWrapper"] > [data-testid="stVerticalBlock"],
[data-testid="stColumn"] > [data-testid="stVerticalBlock"] > [data-testid="stLayoutWrapper"] > [data-testid="stVerticalBlock"],
[data-testid="stMainBlockContainer"] > [data-testid="stVerticalBlock"] > [data-testid="stLayoutWrapper"] > [data-testid="stVerticalBlock"],
[data-testid="stVerticalBlockBorderWrapper"],
[data-testid="stMetric"] {{
    background: var(--glass-card-bg) !important;
    backdrop-filter: blur(26px) saturate(190%) !important;
    -webkit-backdrop-filter: blur(26px) saturate(190%) !important;
    border: 1px solid var(--glass-border) !important;
    border-radius: 20px !important;
    box-shadow:
        var(--glass-shadow),
        inset 0 1.5px 0 var(--glass-specular-top),
        inset 0 -1px 0 var(--glass-specular-bottom) !important;
    transition:
        transform 200ms cubic-bezier(0.22, 1, 0.36, 1),
        border-color 200ms ease,
        background 200ms ease,
        box-shadow 200ms ease !important;
}}

[data-testid="stGridCellContent"] > [data-testid="stLayoutWrapper"] > [data-testid="stVerticalBlock"]:hover,
[data-testid="stColumn"] > [data-testid="stVerticalBlock"] > [data-testid="stLayoutWrapper"] > [data-testid="stVerticalBlock"]:hover,
[data-testid="stVerticalBlockBorderWrapper"]:hover,
[data-testid="stMetric"]:hover {{
    background: var(--glass-card-bg-hover) !important;
    border-color: var(--glass-border-hover) !important;
    box-shadow:
        var(--glass-shadow-hover),
        inset 0 1.5px 0 var(--glass-specular-top),
        inset 0 -1px 0 var(--glass-specular-bottom) !important;
    transform: translateY(-3px);
}}

/* 5b. Hapus latar hitam solid pada sparkline st.metric agar menyatu transparan di atas kaca */
[data-testid="stMetricChart"] {{
    background: transparent !important;
    background-color: transparent !important;
    border: none !important;
    border-radius: 12px !important;
    overflow: hidden !important;
}}

[data-testid="stMetricChart"] > div,
[data-testid="stMetricChart"] .vega-embed,
[data-testid="stMetricChart"] svg,
[data-testid="stMetricChart"] canvas {{
    background: transparent !important;
    background-color: transparent !important;
    border: none !important;
}}

[data-testid="stMetricChart"] svg rect.background,
[data-testid="stMetricChart"] svg path.background {{
    fill: transparent !important;
    stroke: transparent !important;
}}

[data-testid="stMetricChart"] .marks rect:first-child {{
    fill: transparent !important;
}}

/* 6. Tombol kapsul Liquid Glass */
[data-testid="stBaseButton-secondary"],
[data-testid="stBaseButton-primary"] {{
    border-radius: 14px !important;
    transition:
        transform 170ms cubic-bezier(0.22, 1, 0.36, 1),
        border-color 170ms ease,
        box-shadow 170ms ease,
        background 170ms ease !important;
}}

[data-testid="stBaseButton-secondary"] {{
    background: var(--glass-control-bg) !important;
    backdrop-filter: blur(18px) saturate(170%) !important;
    -webkit-backdrop-filter: blur(18px) saturate(170%) !important;
    border: 1px solid var(--glass-border) !important;
    box-shadow: inset 0 1px 0 var(--glass-specular-top) !important;
}}

[data-testid="stBaseButton-secondary"]:hover {{
    background: var(--glass-control-hover) !important;
    border-color: var(--glass-border-hover) !important;
    transform: translateY(-1px);
}}

[data-testid="stBaseButton-primary"] {{
    background: var(--glass-primary-bg) !important;
    border: 1px solid rgba(255, 255, 255, 0.32) !important;
    box-shadow:
        var(--glass-primary-shadow),
        inset 0 1.5px 0 rgba(255, 255, 255, 0.42) !important;
}}

[data-testid="stBaseButton-primary"]:hover {{
    transform: translateY(-1px);
    filter: brightness(1.06);
}}

/* 7. Input, selectbox, segmented control, expander, popover & tabel bergaya kaca */
[data-baseweb="select"] > div,
[data-baseweb="input"] > div,
[data-baseweb="textarea"] > div {{
    background: var(--glass-control-bg) !important;
    backdrop-filter: blur(18px) saturate(170%) !important;
    -webkit-backdrop-filter: blur(18px) saturate(170%) !important;
    border: 1px solid var(--glass-border) !important;
    border-radius: 14px !important;
    box-shadow: inset 0 1px 0 var(--glass-specular-top);
}}

[data-testid="stButtonGroup"] [data-baseweb="button-group"],
[data-testid="stButtonGroup"] > div:last-child {{
    background: var(--glass-control-bg) !important;
    backdrop-filter: blur(18px) saturate(170%) !important;
    -webkit-backdrop-filter: blur(18px) saturate(170%) !important;
    border: 1px solid var(--glass-border) !important;
    border-radius: 14px !important;
    padding: 3px !important;
    box-shadow: inset 0 1px 0 var(--glass-specular-top);
}}

[data-testid="stBaseButton-segmented_control"] {{
    background: transparent !important;
    border: 1px solid transparent !important;
    border-radius: 10px !important;
    box-shadow: none !important;
    transition: background 150ms ease, color 150ms ease !important;
}}

[data-testid="stBaseButton-segmented_control"]:hover {{
    background: var(--glass-seg-hover) !important;
}}

[data-testid="stBaseButton-segmented_controlActive"] {{
    background: var(--glass-primary-bg) !important;
    color: #ffffff !important;
    border: 1px solid rgba(255, 255, 255, 0.36) !important;
    border-radius: 10px !important;
    box-shadow: 0 4px 14px rgba(20, 184, 166, 0.28), inset 0 1px 0 rgba(255, 255, 255, 0.40) !important;
}}

/* 7b. Chip kode inline & blok kode kaca transparan */
[data-testid="stMarkdownContainer"] code,
code {{
    background: var(--glass-code-bg) !important;
    color: var(--glass-code-text) !important;
    border: 1px solid var(--glass-border-subtle) !important;
    border-radius: 7px !important;
    padding: 0.12em 0.44em !important;
}}

[data-testid="stCode"],
pre {{
    background: var(--glass-control-bg) !important;
    border: 1px solid var(--glass-border-subtle) !important;
    border-radius: 12px !important;
}}

[data-testid="stCode"] > div,
[data-testid="stCode"] pre {{
    background: transparent !important;
    border: none !important;
}}

pre code {{
    background: transparent !important;
    border: none !important;
    padding: 0 !important;
}}

/* 7c. Tabel st.table & st.dataframe menyatu dengan kartu kaca */
[data-testid="stTable"] {{
    background: transparent !important;
    border-radius: 14px !important;
    overflow: hidden !important;
    border: 1px solid var(--glass-border-subtle) !important;
}}

[data-testid="stTable"] table,
[data-testid="stTable"] thead,
[data-testid="stTable"] tbody,
[data-testid="stTable"] tr,
[data-testid="stTable"] td {{
    background: transparent !important;
    border-color: var(--glass-border-subtle) !important;
}}

[data-testid="stTable"] th {{
    background: var(--glass-table-header-bg) !important;
    border-color: var(--glass-border-subtle) !important;
}}

[data-testid="stDataFrame"] {{
    border-radius: 16px !important;
    overflow: hidden !important;
    border: 1px solid var(--glass-border) !important;
    box-shadow: var(--glass-shadow);
}}

/* 7d. Rumus KaTeX / st.latex kontras tajam & jarak nyaman */
.katex-display {{
    margin: 0.55rem 0 !important;
    overflow-x: auto;
    overflow-y: hidden;
}}

.katex,
.katex-display {{
    color: inherit !important;
}}

[data-testid="stPopoverBody"] {{
    background: var(--glass-popover-bg) !important;
    backdrop-filter: blur(28px) saturate(190%) !important;
    -webkit-backdrop-filter: blur(28px) saturate(190%) !important;
    border: 1px solid var(--glass-border) !important;
    border-radius: 18px !important;
    box-shadow: var(--glass-shadow-hover), inset 0 1px 0 var(--glass-specular-top) !important;
}}

[data-testid="stExpander"] {{
    background: var(--glass-card-bg) !important;
    backdrop-filter: blur(22px) saturate(180%) !important;
    -webkit-backdrop-filter: blur(22px) saturate(180%) !important;
    border: 1px solid var(--glass-border) !important;
    border-radius: 18px !important;
    box-shadow: var(--glass-shadow), inset 0 1px 0 var(--glass-specular-top) !important;
}}

/* 8. Hormati preferensi aksesibilitas reduced-motion */
@media (prefers-reduced-motion: reduce) {{
    [data-testid="stMainBlockContainer"],
    [data-testid="stGridCellContent"] > [data-testid="stLayoutWrapper"] > [data-testid="stVerticalBlock"],
    [data-testid="stColumn"] > [data-testid="stVerticalBlock"] > [data-testid="stLayoutWrapper"] > [data-testid="stVerticalBlock"],
    [data-testid="stMetric"],
    [data-testid="stBaseButton-secondary"],
    [data-testid="stBaseButton-primary"],
    [data-testid="stBaseButton-segmented_control"] {{
        animation: none !important;
        transition: none !important;
        transform: none !important;
    }}
}}
</style>
"""
    st.html(css)
