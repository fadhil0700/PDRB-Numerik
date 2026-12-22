"""
Halaman Bandingkan Data (Visual Berdampingan).

Mengelola perbandingan dua dataset tersimpan (atau dua tahun berbeda dari
dataset yang sama): pemilih Data A vs Data B, ringkasan makro berdampingan,
grafik batang berkelompok antar sektor, grid kartu perbandingan sektor
dengan filter & pencarian, serta drill-down perbandingan detail satu sektor.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import streamlit as st

from ui.components import kelompok_badge
from ui.state import AppContext, hitung_cache
from utils.charts import render_komparasi_sektor_grouped, render_tren_adhb_adhk
from utils.history_store import daftar_riwayat, muat_riwayat
from utils.kbli_catalog import SEKTOR_BY_KODE
from utils.pdrb_engine import faktor_konversi, format_angka_id, format_nilai_skala


def render_compare(ctx: AppContext) -> None:
    """Merender halaman Bandingkan dua dataset secara visual."""
    satuan_tampilan = ctx.satuan_tampilan
    desimal = ctx.desimal

    st.title("Bandingkan dua dataset secara visual", icon=":material/compare_arrows:", anchor=False)
    st.caption(
        "Pilih dua dataset (atau dua tahun berbeda dari dataset yang sama) untuk membandingkan makro, "
        "grafik, serta kartu kategori sektor secara berdampingan."
    )

    hist_df = daftar_riwayat()
    if hist_df.empty:
        st.info("Belum ada dataset tersimpan untuk dibandingkan.")
        return

    id_opts = [int(x) for x in hist_df["id"].tolist()]
    lbl_map = {int(r["id"]): f"#{int(r['id'])} · {r['judul']} ({r['rentang_tahun']})" for _, r in hist_df.iterrows()}

    # Pemilih Data A vs Data B
    col_pa, col_pb = st.columns(2)
    with col_pa:
        with st.container(border=True):
            st.markdown(":primary-badge[Data A]")
            id_a = int(st.selectbox("Pilih Dataset A", options=id_opts, index=0, format_func=lambda i: lbl_map[i], key="vis_cmp_a"))
    with col_pb:
        with st.container(border=True):
            st.markdown(":blue-badge[Data B]")
            def_b_idx = 1 if len(id_opts) > 1 else 0
            id_b = int(st.selectbox("Pilih Dataset B", options=id_opts, index=def_b_idx, format_func=lambda i: lbl_map[i], key="vis_cmp_b"))

    rec_a = muat_riwayat(id_a)
    rec_b = muat_riwayat(id_b)
    if rec_a is None or rec_b is None:
        st.error("Gagal memuat salah satu dataset yang dipilih.")
        st.stop()

    calc_a = hitung_cache(rec_a["clean_df"].to_json(orient="records"))
    calc_b = hitung_cache(rec_b["clean_df"].to_json(orient="records"))
    meta_a, meta_b = rec_a["meta"], rec_b["meta"]
    tot_a, tot_b = calc_a["total_df"], calc_b["total_df"]
    sek_a_all, sek_b_all = calc_a["sektor_df"], calc_b["sektor_df"]
    sub_a_all, sub_b_all = calc_a["sub_df"], calc_b["sub_df"]

    thn_a_opts = sorted(tot_a["tahun"].unique().tolist(), reverse=True)
    thn_b_opts = sorted(tot_b["tahun"].unique().tolist(), reverse=True)
    ct_a, ct_b = st.columns(2)
    thn_a = int(ct_a.selectbox("Tahun fokus Data A", options=thn_a_opts, index=0, key=f"cmp_thn_a_{id_a}"))
    def_tb_idx = 1 if (id_a == id_b and len(thn_b_opts) > 1) else 0
    thn_b = int(ct_b.selectbox("Tahun fokus Data B", options=thn_b_opts, index=def_tb_idx, key=f"cmp_thn_b_{id_b}"))

    lbl_short_a = f"A: {meta_a['wilayah'][:18]} ({thn_a})"
    lbl_short_b = f"B: {meta_b['wilayah'][:18]} ({thn_b})"
    if lbl_short_a == lbl_short_b:
        lbl_short_a = f"Data A #{id_a} ({thn_a})"
        lbl_short_b = f"Data B #{id_b} ({thn_b})"

    row_ta = tot_a[tot_a["tahun"] == thn_a].iloc[0]
    row_tb = tot_b[tot_b["tahun"] == thn_b].iloc[0]

    # Cek apakah pengguna sedang masuk ke drill-down perbandingan 1 sektor
    cmp_sek_sel: str | None = st.session_state.get("compare_sektor_kode")
    if cmp_sek_sel is not None:
        if st.button("Kembali ke perbandingan semua sektor", icon=":material/arrow_back:", key="btn_cmp_back"):
            st.session_state["compare_sektor_kode"] = None
            st.rerun()

        sek_meta_c = SEKTOR_BY_KODE.get(cmp_sek_sel)
        nama_c = sek_meta_c.nama if sek_meta_c else f"Sektor {cmp_sek_sel}"
        st.subheader(f"Perbandingan detail: [{cmp_sek_sel}] {nama_c}", anchor=False)

        sa_hist = sek_a_all[sek_a_all["kode_sektor"] == cmp_sek_sel].sort_values("tahun")
        sb_hist = sek_b_all[sek_b_all["kode_sektor"] == cmp_sek_sel].sort_values("tahun")

        cd1, cd2 = st.columns(2)
        with cd1:
            with st.container(border=True):
                st.markdown(f":primary-badge[Data A] **{meta_a['judul']} ({thn_a})**")
                if sa_hist.empty:
                    st.caption("Sektor ini tidak tersedia pada Data A.")
                else:
                    render_tren_adhb_adhk(
                        sa_hist,
                        satuan_input=meta_a["satuan_input"],
                        satuan_tampilan=satuan_tampilan,
                        desimal=desimal,
                        judul_entitas=f"{nama_c} (Data A)",
                        key=f"cmp_det_a_{id_a}_{cmp_sek_sel}",
                        height=270,
                    )
                    subs_a = sub_a_all[(sub_a_all["kode_sektor"] == cmp_sek_sel) & (sub_a_all["tahun"] == thn_a)]
                    if not subs_a.empty:
                        st.caption(f"Subsektor pada Data A ({thn_a}):")
                        st.dataframe(
                            subs_a[["subsektor", "pangsa_sektor_pct", "yoy_adhk_pct"]],
                            hide_index=True,
                            alt=f"Daftar subsektor Data A pada Sektor {cmp_sek_sel}",
                            column_config={
                                "subsektor": st.column_config.TextColumn("Subsektor"),
                                "pangsa_sektor_pct": st.column_config.NumberColumn("Pangsa (%)", format="%.2f%%"),
                                "yoy_adhk_pct": st.column_config.NumberColumn("YoY (%)", format="%.2f%%"),
                            },
                        )
        with cd2:
            with st.container(border=True):
                st.markdown(f":blue-badge[Data B] **{meta_b['judul']} ({thn_b})**")
                if sb_hist.empty:
                    st.caption("Sektor ini tidak tersedia pada Data B.")
                else:
                    render_tren_adhb_adhk(
                        sb_hist,
                        satuan_input=meta_b["satuan_input"],
                        satuan_tampilan=satuan_tampilan,
                        desimal=desimal,
                        judul_entitas=f"{nama_c} (Data B)",
                        key=f"cmp_det_b_{id_b}_{cmp_sek_sel}",
                        height=270,
                    )
                    subs_b = sub_b_all[(sub_b_all["kode_sektor"] == cmp_sek_sel) & (sub_b_all["tahun"] == thn_b)]
                    if not subs_b.empty:
                        st.caption(f"Subsektor pada Data B ({thn_b}):")
                        st.dataframe(
                            subs_b[["subsektor", "pangsa_sektor_pct", "yoy_adhk_pct"]],
                            hide_index=True,
                            alt=f"Daftar subsektor Data B pada Sektor {cmp_sek_sel}",
                            column_config={
                                "subsektor": st.column_config.TextColumn("Subsektor"),
                                "pangsa_sektor_pct": st.column_config.NumberColumn("Pangsa (%)", format="%.2f%%"),
                                "yoy_adhk_pct": st.column_config.NumberColumn("YoY (%)", format="%.2f%%"),
                            },
                        )
        return

    # Ringkasan makro berdampingan A vs B
    cm_a, cm_b = st.columns(2)
    with cm_a:
        with st.container(border=True):
            st.markdown(f":primary-badge[Data A] **{meta_a['wilayah']} ({thn_a})**")
            st.markdown(
                f"ADHB: **{format_nilai_skala(row_ta['total_adhb'], meta_a['satuan_input'], satuan_tampilan, desimal)}** · "
                f"ADHK: **{format_nilai_skala(row_ta['total_adhk'], meta_a['satuan_input'], satuan_tampilan, desimal)}**  \n"
                f"Pertumbuhan Riil YoY: **{format_angka_id(row_ta.get('yoy_adhk_pct'), 2, True)}%** · "
                f"IHI: **{format_angka_id(row_ta.get('ihi'), 2)}**"
            )
    with cm_b:
        with st.container(border=True):
            st.markdown(f":blue-badge[Data B] **{meta_b['wilayah']} ({thn_b})**")
            st.markdown(
                f"ADHB: **{format_nilai_skala(row_tb['total_adhb'], meta_b['satuan_input'], satuan_tampilan, desimal)}** · "
                f"ADHK: **{format_nilai_skala(row_tb['total_adhk'], meta_b['satuan_input'], satuan_tampilan, desimal)}**  \n"
                f"Pertumbuhan Riil YoY: **{format_angka_id(row_tb.get('yoy_adhk_pct'), 2, True)}%** · "
                f"IHI: **{format_angka_id(row_tb.get('ihi'), 2)}**"
            )

    # Grafik perbandingan sektor berdampingan
    sek_a_t = sek_a_all[sek_a_all["tahun"] == thn_a].copy()
    sek_b_t = sek_b_all[sek_b_all["tahun"] == thn_b].copy()
    with st.container(border=True):
        with st.container(horizontal=True, vertical_alignment="center"):
            st.markdown("**Grafik perbandingan sektor (Data A vs Data B)**")
            cmp_metric = st.segmented_control(
                "Metrik grafik perbandingan",
                options=["ADHB", "Pangsa (%)", "YoY ADHK (%)"],
                default="ADHB",
                required=True,
                key="cmp_chart_metric",
                label_visibility="collapsed",
            )
        m_key = {"ADHB": "adhb", "Pangsa (%)": "pangsa_adhb_pct", "YoY ADHK (%)": "yoy_adhk_pct"}[cmp_metric]
        render_komparasi_sektor_grouped(
            sek_a_t,
            sek_b_t,
            label_a=lbl_short_a,
            label_b=lbl_short_b,
            satuan_input_a=meta_a["satuan_input"],
            satuan_input_b=meta_b["satuan_input"],
            satuan_tampilan=satuan_tampilan,
            desimal=desimal,
            metrik=m_key,
            key=f"vis_cmp_bar_{id_a}_{thn_a}_{id_b}_{thn_b}_{m_key}",
        )

    # Grid kartu perbandingan sektor (mirip menu utama!)
    st.subheader("Perbandingan kartu kategori sektor", anchor=False)
    with st.container(horizontal=True, vertical_alignment="center"):
        cmp_kel = st.segmented_control(
            "Filter kelompok perbandingan",
            options=["Semua", "Primer", "Sekunder", "Tersier / Jasa"],
            default="Semua",
            required=True,
            key="cmp_filter_kel",
            label_visibility="collapsed",
        )
        cmp_q = st.text_input(
            "Cari sektor perbandingan",
            placeholder="Cari kode atau nama sektor…",
            label_visibility="collapsed",
            key="cmp_search",
        )

    gab_sek = sek_a_t[["kode_sektor", "nama_sektor", "kelompok_makro", "adhb", "pangsa_adhb_pct", "yoy_adhk_pct"]].merge(
        sek_b_t[["kode_sektor", "nama_sektor", "kelompok_makro", "adhb", "pangsa_adhb_pct", "yoy_adhk_pct"]],
        on="kode_sektor",
        how="outer",
        suffixes=("_a", "_b"),
    )
    gab_sek["nama_tampil"] = gab_sek["nama_sektor_a"].fillna(gab_sek["nama_sektor_b"])
    gab_sek["kelompok"] = gab_sek["kelompok_makro_a"].fillna(gab_sek["kelompok_makro_b"]).fillna("Belum Terpetakan")

    if cmp_kel != "Semua":
        gab_sek = gab_sek[gab_sek["kelompok"] == cmp_kel]
    if cmp_q.strip():
        q_low = cmp_q.strip().lower()
        gab_sek = gab_sek[
            gab_sek["kode_sektor"].str.lower().str.contains(q_low, na=False)
            | gab_sek["nama_tampil"].str.lower().str.contains(q_low, na=False)
        ]

    fa_c = faktor_konversi(meta_a["satuan_input"], satuan_tampilan)
    fb_c = faktor_konversi(meta_b["satuan_input"], satuan_tampilan)

    with st.grid(3, gap="small"):
        for _, gr in gab_sek.iterrows():
            kode = str(gr["kode_sektor"])
            meta_s = SEKTOR_BY_KODE.get(kode)
            icon_s = meta_s.icon if meta_s else ":material/category:"
            nama_s = meta_s.nama_singkat if meta_s else str(gr["nama_tampil"])

            va = float(gr["adhb_a"]) * fa_c if pd.notna(gr["adhb_a"]) else np.nan
            vb = float(gr["adhb_b"]) * fb_c if pd.notna(gr["adhb_b"]) else np.nan
            diff_pct = ((vb - va) / va * 100.0) if (pd.notna(va) and pd.notna(vb) and va != 0) else np.nan
            diff_badge = (
                f" :green-badge[{format_angka_id(diff_pct, 1, True)}%]"
                if (pd.notna(diff_pct) and diff_pct >= 0)
                else (f" :red-badge[{format_angka_id(diff_pct, 1, True)}%]" if pd.notna(diff_pct) else "")
            )

            with st.container(border=True, height="stretch"):
                st.markdown(f"**{icon_s} {kode}. {nama_s}**")
                st.markdown(f"{kelompok_badge(str(gr['kelompok']))}{diff_badge}")
                ca_c, cb_c = st.columns(2)
                with ca_c:
                    st.caption("Data A")
                    st.markdown(
                        f"**{format_nilai_skala(gr['adhb_a'], meta_a['satuan_input'], satuan_tampilan, desimal)}**  \n"
                        f"{format_angka_id(gr['pangsa_adhb_pct_a'], 1)}% · YoY {format_angka_id(gr['yoy_adhk_pct_a'], 1, True)}%"
                    )
                with cb_c:
                    st.caption("Data B")
                    st.markdown(
                        f"**{format_nilai_skala(gr['adhb_b'], meta_b['satuan_input'], satuan_tampilan, desimal)}**  \n"
                        f"{format_angka_id(gr['pangsa_adhb_pct_b'], 1)}% · YoY {format_angka_id(gr['yoy_adhk_pct_b'], 1, True)}%"
                    )
                st.space("stretch")
                if st.button(
                    "Bandingkan detail",
                    icon=":material/compare_arrows:",
                    key=f"cmp_open_sek_{kode}",
                    width="stretch",
                ):
                    st.session_state["compare_sektor_kode"] = kode
                    st.rerun()
