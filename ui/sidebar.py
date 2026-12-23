"""Sidebar navigasi utama aplikasi PDRB."""

from __future__ import annotations

import streamlit as st

NAV_OPTIONS: list[str] = [
    "Panduan & kamus",
    "Kategori sektor",
    "Bandingkan data",
    "Ringkasan makro",
    "Input & data luar",
    "Export & validasi",
]

NAV_LABELS: dict[str, str] = {
    "Panduan & kamus": ":material/menu_book: Panduan & kamus",
    "Kategori sektor": ":material/grid_view: Kategori sektor",
    "Bandingkan data": ":material/compare_arrows: Bandingkan data",
    "Ringkasan makro": ":material/monitoring: Ringkasan makro",
    "Input & data luar": ":material/upload_file: Input & data luar",
    "Export & validasi": ":material/download: Export & validasi",
}


def render_sidebar() -> str:
    """Render sidebar navigasi utama dan kembalikan menu aktif."""
    if st.session_state.get("nav_menu") not in NAV_OPTIONS:
        st.session_state["nav_menu"] = "Panduan & kamus"

    with st.sidebar:
        st.markdown("### :material/analytics: Kalkulator PDRB")
        st.caption("Analisis berjenjang subsektor ke sektor")

        nav_menu = st.radio(
            "Navigasi utama",
            options=NAV_OPTIONS,
            format_func=lambda x: NAV_LABELS[x],
            key="nav_menu",
            label_visibility="collapsed",
        )

    return nav_menu
