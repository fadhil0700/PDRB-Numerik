"""Sidebar navigasi utama dan pengaturan tampilan global PDRB."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from utils.pdrb_engine import SATUAN_OPSI_TAMPILAN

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


def render_sidebar(total_df: pd.DataFrame) -> tuple[str, int, str, int]:
    """Render sidebar navigasi dan kontrol global, mengembalikan (nav_menu, tahun_fokus, satuan_pilihan, desimal)."""
    if st.session_state.get("nav_menu") not in NAV_OPTIONS:
        st.session_state["nav_menu"] = "Kategori sektor"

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

        st.space("small")
        st.markdown("**Pengaturan tampilan**")

        tahun_tersedia = (
            sorted(total_df["tahun"].unique().tolist(), reverse=True)
            if not total_df.empty
            else [2025]
        )
        tahun_fokus = int(
            st.selectbox(
                "Tahun fokus",
                options=tahun_tersedia,
                index=0,
                key="global_tahun_fokus",
            )
        )

        satuan_pilihan = st.selectbox(
            "Pembulatan satuan angka",
            options=SATUAN_OPSI_TAMPILAN,
            index=0,
            key="global_satuan_tampilan",
            help="Ubah skala tampilan nilai ADHB/ADHK ke Ribu, Juta, Miliar, Triliun, atau Otomatis.",
        )

        desimal = int(
            st.segmented_control(
                "Jumlah angka desimal",
                options=[0, 1, 2, 3],
                default=2,
                required=True,
                key="global_desimal",
            )
        )

    return nav_menu, tahun_fokus, satuan_pilihan, desimal
