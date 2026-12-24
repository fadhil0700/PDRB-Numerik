"""
Tampilan Level 0 Beranda: Grid Kategori Sektor PDRB.

File ini mengatur:
- Pemilih dataset aktif di beranda (`render_dataset_switcher`).
- Toolbar filter kelompok ekonomi (Primer/Sekunder/Tersier) dan pencarian sektor/subsektor.
- Grid kartu 17 kategori sektor KBLI yang dapat diklik untuk masuk ke Level 1 Detail Sektor.
- Blok analisis makro ringkas di bagian bawah halaman (`render_analisis_makro`).
"""

from __future__ import annotations

import pandas as pd
import streamlit as st

from ui.components import kelompok_badge, render_analisis_makro
from ui.state import AppContext
from utils.kbli_catalog import KELOMPOK_URUTAN, SEKTOR_BY_KODE
from utils.narrative_engine import deteksi_anomali_seri
from utils.pdrb_engine import format_angka_id, format_nilai_skala


def _filter_sektor(ctx: AppContext, filter_kelompok: str, cari_teks: str) -> pd.DataFrame:
    """Menyaring daftar sektor tahun fokus berdasarkan kelompok makro dan kata kunci pencarian."""
    sek_view = ctx.sektor_df[ctx.sektor_df["tahun"] == ctx.tahun_fokus].copy()
    if filter_kelompok != "Semua":
        sek_view = sek_view[sek_view["kelompok_makro"] == filter_kelompok]
    if cari_teks.strip():
        q = cari_teks.strip().lower()
        sub_match_kodes = set(
            ctx.sub_df[ctx.sub_df["subsektor"].str.lower().str.contains(q, na=False)]["kode_sektor"].unique()
        )
        sek_view = sek_view[
            sek_view["kode_sektor"].str.lower().str.contains(q, na=False)
            | sek_view["nama_sektor"].str.lower().str.contains(q, na=False)
            | sek_view["kode_sektor"].isin(sub_match_kodes)
        ]
    return sek_view


def _format_yoy_md(yoy_val: object) -> str:
    """Format nilai pertumbuhan YoY dengan warna semantik yang rapi untuk kartu sektor."""
    if yoy_val is None or pd.isna(yoy_val):
        return "**—**"
    yoy_num = float(yoy_val)
    yoy_txt = f"{format_angka_id(yoy_num, 2, True)}%"
    if yoy_num > 0:
        return f":green[**{yoy_txt}**]"
    if yoy_num < 0:
        return f":red[**{yoy_txt}**]"
    return f"**{yoy_txt}**"


def _render_kartu_sektor(ctx: AppContext, row_s: pd.Series) -> None:
    """Merender satu kartu kategori sektor lengkap dengan metrik ringkas dan tombol detail."""
    kode = str(row_s["kode_sektor"])
    meta = SEKTOR_BY_KODE.get(kode)
    icon_txt = meta.icon if meta else ":material/category:"
    nama_card = meta.nama_singkat if meta else str(row_s["nama_sektor"])

    seri_s_all = ctx.sektor_df[ctx.sektor_df["kode_sektor"] == kode]
    anom_s = deteksi_anomali_seri(
        seri_s_all,
        ctx.total_df,
        kode_sektor=kode,
        nama_entitas=str(row_s["nama_sektor"]),
        level="sektor",
    )
    n_warn = sum(
        1
        for a in anom_s
        if a["tingkat"] in ("tinggi", "sedang") and a["tahun"] == str(ctx.tahun_fokus)
    )

    adhb_txt = format_nilai_skala(row_s["adhb"], ctx.snap["satuan_input"], ctx.satuan_tampilan, ctx.desimal)
    adhk_txt = format_nilai_skala(row_s["adhk"], ctx.snap["satuan_input"], ctx.satuan_tampilan, ctx.desimal)
    pangsa_val = row_s.get("pangsa_adhb_pct")
    pangsa_txt = f"{format_angka_id(pangsa_val, 2)}%" if pangsa_val is not None and not pd.isna(pangsa_val) else "—"
    yoy_md = _format_yoy_md(row_s.get("yoy_adhk_pct"))

    with st.container(border=True, height="stretch"):
        st.markdown(f"##### {icon_txt} {kode}. {nama_card}", anchors=False)

        badge_line = kelompok_badge(str(row_s["kelompok_makro"]))
        if n_warn > 0:
            badge_line += f" :orange-badge[{n_warn} anomali]"
        st.markdown(badge_line)

        with st.container(horizontal=True, horizontal_alignment="distribute", vertical_alignment="center"):
            st.markdown(":gray[ADHB]", width="content")
            st.markdown(f"**{adhb_txt}**", width="content")

        with st.container(horizontal=True, horizontal_alignment="distribute", vertical_alignment="center"):
            st.markdown(":gray[ADHK]", width="content")
            st.markdown(f"**{adhk_txt}**", width="content")

        with st.container(horizontal=True, horizontal_alignment="distribute", vertical_alignment="center"):
            st.markdown(f":gray[Pangsa] **{pangsa_txt}**", width="content")
            st.markdown(f":gray[YoY] {yoy_md}", width="content")

        st.caption(f"{int(row_s['jml_subsektor'])} subsektor terdata")
        st.space("stretch")
        if st.button(
            "Lihat detail",
            icon=":material/arrow_forward:",
            key=f"card_open_{kode}",
            width="stretch",
        ):
            st.session_state["selected_sektor"] = kode
            st.session_state["selected_subsektor"] = None
            st.rerun()


def render_sektor_grid(ctx: AppContext) -> None:
    """Merender beranda Kategori Sektor PDRB (Level 0)."""
    st.title("Kategori sektor PDRB", icon=":material/grid_view:", anchor=False)
    st.caption(
        f"{ctx.snap['wilayah']} · Tahun fokus {ctx.tahun_fokus} · Satuan tampilan {ctx.satuan_tampilan} · "
        "Klik salah satu kategori sektor untuk membuka diagram, subsektor, perhitungan, fenomena, dan anomali."
    )

    # Toolbar filter sektor (rapi, satu baris)
    with st.container(horizontal=True, vertical_alignment="center"):
        kelompok_opts = ["Semua"] + [
            k for k in KELOMPOK_URUTAN if k in ctx.sektor_df["kelompok_makro"].unique()
        ]
        filter_kelompok = st.segmented_control(
            "Filter kelompok ekonomi",
            options=kelompok_opts,
            default="Semua",
            required=True,
            label_visibility="collapsed",
            key="home_filter_kelompok",
        )
        cari_teks = st.text_input(
            "Cari sektor atau subsektor",
            placeholder="Cari kode, nama sektor, atau subsektor…",
            label_visibility="collapsed",
            key="home_search",
        )
        urut_mode = st.selectbox(
            "Urutkan sektor",
            options=["Urut: Kode KBLI", "Pangsa terbesar", "YoY tertinggi", "ADHB terbesar"],
            index=0,
            label_visibility="collapsed",
            key="home_sort_sektor",
        )

    sek_total = len(ctx.sektor_df[ctx.sektor_df["tahun"] == ctx.tahun_fokus])
    sek_view = _filter_sektor(ctx, filter_kelompok, cari_teks)

    if not sek_view.empty:
        if urut_mode == "Pangsa terbesar" and "pangsa_adhb_pct" in sek_view.columns:
            sek_view = sek_view.sort_values("pangsa_adhb_pct", ascending=False, na_position="last")
        elif urut_mode == "YoY tertinggi" and "yoy_adhk_pct" in sek_view.columns:
            sek_view = sek_view.sort_values("yoy_adhk_pct", ascending=False, na_position="last")
        elif urut_mode == "ADHB terbesar" and "adhb" in sek_view.columns:
            sek_view = sek_view.sort_values("adhb", ascending=False, na_position="last")

    if filter_kelompok != "Semua" or cari_teks.strip():
        st.caption(f"Menampilkan {len(sek_view)} dari {sek_total} kategori sektor.")

    if sek_view.empty:
        st.info(
            "Ubah kata kunci pencarian atau pilih kelompok **Semua** untuk menampilkan kembali seluruh kategori sektor.",
            title="Sektor tidak ditemukan",
            icon=":material/search_off:",
        )
    else:
        with st.grid(3, gap="small"):
            for _, row_s in sek_view.iterrows():
                _render_kartu_sektor(ctx, row_s)

    st.space("small")
    render_analisis_makro(ctx, "home")
