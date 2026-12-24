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
        st.markdown(
            """
            <div style="padding: 0.25rem 0.2rem 0.75rem 0.2rem;">
                <div style="display:flex;align-items:center;gap:0.55rem;margin-bottom:0.25rem;">
                    <span style="display:inline-flex;align-items:center;justify-content:center;width:30px;height:30px;border-radius:10px;background:linear-gradient(135deg,#059669,#0ea5e9);color:#fff;font-weight:800;font-size:0.9rem;box-shadow:0 4px 12px rgba(16,185,129,0.32);">P</span>
                    <span style="font-family:'Outfit',sans-serif;font-weight:700;font-size:1.12rem;letter-spacing:-0.02em;">PDRB Analytics</span>
                </div>
                <div style="font-size:0.76rem;opacity:0.72;padding-left:2px;">KBLI 2009 · Subsektor → Sektor → Makro</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        nav_menu = st.radio(
            "Navigasi utama",
            options=NAV_OPTIONS,
            format_func=lambda x: NAV_LABELS[x],
            key="nav_menu",
            label_visibility="collapsed",
        )

        st.divider()
        st.markdown(
            ":green-badge[:material/shield_lock: Mode Privasi Lokal]",
        )
        st.caption(
            "Data yang Anda unggah hanya diproses di sesi privat perangkat Anda, "
            "tidak disimpan ke database server bersama."
        )
        if st.button(
            "Bersihkan data sesi",
            icon=":material/cleaning_services:",
            width="stretch",
            help="Hapus seluruh data yang telah Anda unggah dari memori sesi dan kembali ke data simulasi awal.",
            key="sidebar_reset_session_btn",
        ):
            from utils.history_store import reset_riwayat_sesi

            reset_riwayat_sesi()
            st.toast("Seluruh data sesi berhasil dibersihkan.", icon=":material/verified_user:")
            st.rerun()

    return nav_menu
