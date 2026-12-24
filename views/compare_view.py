"""
Halaman Bandingkan Data (Visual Berdampingan).

Mengelola perbandingan dua dataset tersimpan (atau dua tahun berbeda dari
dataset yang sama): pemilih Data A vs Data B, ringkasan makro berdampingan,
grafik batang berkelompok antar sektor, grid kartu perbandingan sektor
dengan filter & pencarian, serta drill-down perbandingan detail satu sektor.
"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
import streamlit as st

from ui.components import kelompok_badge
from ui.state import AppContext, hitung_cache
from utils.charts import render_komparasi_sektor_grouped, render_tren_adhb_adhk
from utils.history_store import daftar_riwayat, muat_riwayat
from utils.kbli_catalog import SEKTOR_BY_KODE
from utils.pdrb_engine import faktor_konversi, format_angka_id, format_nilai_skala


def _fmt_persen(val: Any, desimal: int = 2, tanda_plus: bool = False) -> str:
    """Format nilai persentase dengan aman tanpa menghasilkan 'None%' atau 'N/A%'."""
    if val is None or pd.isna(val):
        return "—"
    return f"{format_angka_id(float(val), desimal, tanda_plus)}%"


def _render_drilldown_side(
    *,
    label_data: str,
    badge_md: str,
    meta: dict[str, Any],
    thn: int,
    sek_hist: pd.DataFrame,
    sub_all: pd.DataFrame,
    kode_sek: str,
    nama_sek: str,
    satuan_tampilan: str,
    desimal: int,
    chart_key: str,
) -> None:
    """Merender satu sisi (Data A atau Data B) pada tampilan drill-down perbandingan sektor."""
    with st.container(border=True):
        st.markdown(f"{badge_md} **{meta.get('judul', label_data)} ({thn})**")
        if sek_hist.empty:
            st.caption(f"Sektor ini tidak tersedia pada {label_data}.")
            return

        render_tren_adhb_adhk(
            sek_hist,
            satuan_input=meta["satuan_input"],
            satuan_tampilan=satuan_tampilan,
            desimal=desimal,
            judul_entitas=f"{nama_sek} ({label_data})",
            key=chart_key,
            height=270,
        )
        if sub_all.empty:
            return

        subs = sub_all[(sub_all["kode_sektor"] == kode_sek) & (sub_all["tahun"] == thn)].copy()
        if not subs.empty:
            for col in ("pangsa_sektor_pct", "yoy_adhk_pct"):
                if col in subs.columns:
                    subs[col] = pd.to_numeric(subs[col], errors="coerce")
            st.caption(f"Subsektor pada {label_data} ({thn}):")
            st.dataframe(
                subs[["subsektor", "pangsa_sektor_pct", "yoy_adhk_pct"]],
                hide_index=True,
                alt=f"Daftar subsektor {label_data} pada Sektor {kode_sek} tahun {thn}",
                column_config={
                    "subsektor": st.column_config.TextColumn("Subsektor", width="medium"),
                    "pangsa_sektor_pct": st.column_config.NumberColumn("Pangsa (%)", format="%.2f%%", width="small"),
                    "yoy_adhk_pct": st.column_config.NumberColumn("YoY (%)", format="%.2f%%", width="small"),
                },
            )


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
    if hist_df.empty or "id" not in hist_df.columns:
        st.info("Belum ada dataset tersimpan untuk dibandingkan.")
        return

    id_opts = [int(x) for x in hist_df["id"].dropna().tolist()]
    if not id_opts:
        st.info("Belum ada dataset tersimpan yang valid untuk dibandingkan.")
        return

    lbl_map = {
        int(r["id"]): f"#{int(r['id'])} · {r['judul']} ({r['rentang_tahun']})"
        for _, r in hist_df.iterrows()
        if pd.notna(r.get("id"))
    }

    # Bersihkan state lama bila history_id sudah dihapus dari riwayat
    for state_key in ("vis_cmp_a", "vis_cmp_b"):
        if state_key in st.session_state and st.session_state[state_key] not in id_opts:
            del st.session_state[state_key]

    # Pemilih Data A vs Data B
    col_pa, col_pb = st.columns(2)
    with col_pa:
        with st.container(border=True):
            st.markdown(":primary-badge[Data A]")
            sel_a = st.selectbox(
                "Pilih Dataset A",
                options=id_opts,
                index=0,
                format_func=lambda i: lbl_map.get(i, f"#{i}"),
                key="vis_cmp_a",
            )
    with col_pb:
        with st.container(border=True):
            st.markdown(":blue-badge[Data B]")
            def_b_idx = 1 if len(id_opts) > 1 else 0
            sel_b = st.selectbox(
                "Pilih Dataset B",
                options=id_opts,
                index=def_b_idx,
                format_func=lambda i: lbl_map.get(i, f"#{i}"),
                key="vis_cmp_b",
            )

    if sel_a is None or sel_b is None:
        st.warning("Pilih kedua dataset terlebih dahulu untuk memulai perbandingan.")
        return

    id_a = int(sel_a)
    id_b = int(sel_b)

    rec_a = muat_riwayat(id_a)
    rec_b = muat_riwayat(id_b)
    if (
        rec_a is None
        or rec_b is None
        or rec_a.get("clean_df") is None
        or rec_a["clean_df"].empty
        or rec_b.get("clean_df") is None
        or rec_b["clean_df"].empty
    ):
        st.error("Gagal memuat salah satu dataset yang dipilih (riwayat mungkin telah dihapus atau kosong).")
        return

    calc_a = hitung_cache(rec_a["clean_df"].to_json(orient="records"))
    calc_b = hitung_cache(rec_b["clean_df"].to_json(orient="records"))
    meta_a, meta_b = rec_a["meta"], rec_b["meta"]
    tot_a, tot_b = calc_a["total_df"], calc_b["total_df"]
    sek_a_all, sek_b_all = calc_a["sektor_df"], calc_b["sektor_df"]
    sub_a_all, sub_b_all = calc_a["sub_df"], calc_b["sub_df"]

    if tot_a.empty or tot_b.empty:
        st.warning("Salah satu dataset tidak memiliki ringkasan tahunan yang valid.")
        return

    thn_a_opts = sorted(tot_a["tahun"].dropna().astype(int).unique().tolist(), reverse=True)
    thn_b_opts = sorted(tot_b["tahun"].dropna().astype(int).unique().tolist(), reverse=True)
    if not thn_a_opts or not thn_b_opts:
        st.warning("Tahun data tidak tersedia pada salah satu dataset.")
        return

    ct_a, ct_b = st.columns(2)
    thn_a = int(ct_a.selectbox("Tahun fokus Data A", options=thn_a_opts, index=0, key=f"cmp_thn_a_{id_a}"))
    def_tb_idx = 1 if (id_a == id_b and len(thn_b_opts) > 1) else 0
    thn_b = int(ct_b.selectbox("Tahun fokus Data B", options=thn_b_opts, index=def_tb_idx, key=f"cmp_thn_b_{id_b}"))

    wil_a = str(meta_a.get("wilayah") or "Data A")[:18]
    wil_b = str(meta_b.get("wilayah") or "Data B")[:18]
    lbl_short_a = f"A: {wil_a} ({thn_a})"
    lbl_short_b = f"B: {wil_b} ({thn_b})"
    if lbl_short_a == lbl_short_b:
        lbl_short_a = f"Data A #{id_a} ({thn_a})"
        lbl_short_b = f"Data B #{id_b} ({thn_b})"

    row_ta_df = tot_a[tot_a["tahun"] == thn_a]
    row_tb_df = tot_b[tot_b["tahun"] == thn_b]
    if row_ta_df.empty or row_tb_df.empty:
        st.warning("Data makro untuk tahun yang dipilih tidak ditemukan.")
        return
    row_ta = row_ta_df.iloc[0]
    row_tb = row_tb_df.iloc[0]

    # Ringkasan eksekutif otomatis perbandingan Data A vs Data B
    fa_cmp = faktor_konversi(str(meta_a.get("satuan_input", "Juta Rp")), ctx.satuan_tampilan)
    fb_cmp = faktor_konversi(str(meta_b.get("satuan_input", "Juta Rp")), ctx.satuan_tampilan)
    adhb_a_val = float(row_ta.get("total_adhb", 0.0) or 0.0) * fa_cmp
    adhb_b_val = float(row_tb.get("total_adhb", 0.0) or 0.0) * fb_cmp
    yoy_a_val = row_ta.get("yoy_adhk_pct")
    yoy_b_val = row_tb.get("yoy_adhk_pct")

    insight_parts: list[str] = []
    if adhb_b_val > 0:
        diff_pct = ((adhb_a_val - adhb_b_val) / adhb_b_val) * 100.0
        lebih_besar = lbl_short_a if adhb_a_val >= adhb_b_val else lbl_short_b
        insight_parts.append(
            f"**Skala ekonomi (ADHB):** **{lebih_besar}** lebih besar dengan selisih **{abs(diff_pct):.1f}%** "
            f"({format_angka_id(adhb_a_val, ctx.desimal)} vs {format_angka_id(adhb_b_val, ctx.desimal)} {ctx.sat_short})."
        )
    if pd.notna(yoy_a_val) and pd.notna(yoy_b_val):
        ya, yb = float(yoy_a_val), float(yoy_b_val)
        lebih_cepat = lbl_short_a if ya >= yb else lbl_short_b
        insight_parts.append(
            f"**Laju pertumbuhan riil (YoY ADHK):** **{lebih_cepat}** tumbuh lebih cepat "
            f"({format_angka_id(ya, 2, True)}% vs {format_angka_id(yb, 2, True)}%, selisih {abs(ya - yb):.2f} poin persen)."
        )
    if insight_parts:
        with st.container(border=True):
            st.markdown("**:material/auto_awesome: Ringkasan eksekutif perbandingan**")
            for p_txt in insight_parts:
                st.markdown(f"- {p_txt}")

    # Cek apakah pengguna sedang masuk ke drill-down perbandingan 1 sektor
    cmp_sek_sel: str | None = st.session_state.get("compare_sektor_kode")
    if cmp_sek_sel is not None:
        if st.button("Kembali ke perbandingan semua sektor", icon=":material/arrow_back:", key="btn_cmp_back"):
            st.session_state["compare_sektor_kode"] = None
            st.rerun()

        sek_meta_c = SEKTOR_BY_KODE.get(cmp_sek_sel)
        nama_c = sek_meta_c.nama if sek_meta_c else f"Sektor {cmp_sek_sel}"
        st.subheader(f"Perbandingan detail: [{cmp_sek_sel}] {nama_c}", anchor=False)

        sa_hist = (
            pd.DataFrame()
            if sek_a_all.empty
            else sek_a_all[sek_a_all["kode_sektor"] == cmp_sek_sel].sort_values("tahun")
        )
        sb_hist = (
            pd.DataFrame()
            if sek_b_all.empty
            else sek_b_all[sek_b_all["kode_sektor"] == cmp_sek_sel].sort_values("tahun")
        )

        cd1, cd2 = st.columns(2)
        with cd1:
            _render_drilldown_side(
                label_data="Data A",
                badge_md=":primary-badge[Data A]",
                meta=meta_a,
                thn=thn_a,
                sek_hist=sa_hist,
                sub_all=sub_a_all,
                kode_sek=cmp_sek_sel,
                nama_sek=nama_c,
                satuan_tampilan=satuan_tampilan,
                desimal=desimal,
                chart_key=f"cmp_det_a_{id_a}_{cmp_sek_sel}",
            )
        with cd2:
            _render_drilldown_side(
                label_data="Data B",
                badge_md=":blue-badge[Data B]",
                meta=meta_b,
                thn=thn_b,
                sek_hist=sb_hist,
                sub_all=sub_b_all,
                kode_sek=cmp_sek_sel,
                nama_sek=nama_c,
                satuan_tampilan=satuan_tampilan,
                desimal=desimal,
                chart_key=f"cmp_det_b_{id_b}_{cmp_sek_sel}",
            )
        return

    # Ringkasan makro berdampingan A vs B
    cm_a, cm_b = st.columns(2)
    with cm_a:
        with st.container(border=True):
            ihi_a = row_ta.get("ihi")
            st.markdown(f":primary-badge[Data A] **{meta_a.get('wilayah', 'Data A')} ({thn_a})**")
            st.markdown(
                f"ADHB: **{format_nilai_skala(row_ta['total_adhb'], meta_a['satuan_input'], satuan_tampilan, desimal)}** · "
                f"ADHK: **{format_nilai_skala(row_ta['total_adhk'], meta_a['satuan_input'], satuan_tampilan, desimal)}**  \n"
                f"Pertumbuhan Riil YoY: **{_fmt_persen(row_ta.get('yoy_adhk_pct'), 2, True)}** · "
                f"IHI: **{'—' if pd.isna(ihi_a) else format_angka_id(ihi_a, 2)}**"
            )
    with cm_b:
        with st.container(border=True):
            ihi_b = row_tb.get("ihi")
            st.markdown(f":blue-badge[Data B] **{meta_b.get('wilayah', 'Data B')} ({thn_b})**")
            st.markdown(
                f"ADHB: **{format_nilai_skala(row_tb['total_adhb'], meta_b['satuan_input'], satuan_tampilan, desimal)}** · "
                f"ADHK: **{format_nilai_skala(row_tb['total_adhk'], meta_b['satuan_input'], satuan_tampilan, desimal)}**  \n"
                f"Pertumbuhan Riil YoY: **{_fmt_persen(row_tb.get('yoy_adhk_pct'), 2, True)}** · "
                f"IHI: **{'—' if pd.isna(ihi_b) else format_angka_id(ihi_b, 2)}**"
            )

    # Grafik perbandingan sektor berdampingan
    sek_a_t = pd.DataFrame() if sek_a_all.empty else sek_a_all[sek_a_all["tahun"] == thn_a].copy()
    sek_b_t = pd.DataFrame() if sek_b_all.empty else sek_b_all[sek_b_all["tahun"] == thn_b].copy()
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
        yoy_kosong = (
            m_key == "yoy_adhk_pct"
            and (sek_a_t.empty or sek_a_t["yoy_adhk_pct"].dropna().empty)
            and (sek_b_t.empty or sek_b_t["yoy_adhk_pct"].dropna().empty)
        )
        if sek_a_t.empty and sek_b_t.empty:
            st.info("Data sektor tidak tersedia untuk tahun yang dipilih.")
        elif yoy_kosong:
            st.info("Pertumbuhan YoY memerlukan minimal 2 tahun data pada salah satu dataset.")
        else:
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

    cols_cmp = ["kode_sektor", "nama_sektor", "kelompok_makro", "adhb", "pangsa_adhb_pct", "yoy_adhk_pct"]
    df_a_merge = sek_a_t[cols_cmp] if not sek_a_t.empty else pd.DataFrame(columns=cols_cmp)
    df_b_merge = sek_b_t[cols_cmp] if not sek_b_t.empty else pd.DataFrame(columns=cols_cmp)
    gab_sek = df_a_merge.merge(
        df_b_merge,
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
            gab_sek["kode_sektor"].astype(str).str.lower().str.contains(q_low, na=False)
            | gab_sek["nama_tampil"].astype(str).str.lower().str.contains(q_low, na=False)
        ]

    if gab_sek.empty:
        st.info("Tidak ada sektor yang cocok dengan filter atau kata kunci pencarian.")
        return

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
                        f"{_fmt_persen(gr['pangsa_adhb_pct_a'], 1)} · YoY {_fmt_persen(gr['yoy_adhk_pct_a'], 1, True)}"
                    )
                with cb_c:
                    st.caption("Data B")
                    st.markdown(
                        f"**{format_nilai_skala(gr['adhb_b'], meta_b['satuan_input'], satuan_tampilan, desimal)}**  \n"
                        f"{_fmt_persen(gr['pangsa_adhb_pct_b'], 1)} · YoY {_fmt_persen(gr['yoy_adhk_pct_b'], 1, True)}"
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
