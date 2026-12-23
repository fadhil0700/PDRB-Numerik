"""
Tampilan Level 1: Detail Sektor PDRB (gabungan semua subsektor di dalamnya).

File ini mengatur:
- Header sektor, tombol kembali ke daftar sektor, badge kelompok & status angka.
- 4 kartu KPI sektor (ADHB, ADHK, Pangsa/SoG, dan Indeks Harga Implisit).
- 4 tab internal: Subsektor & rincian (termasuk grafik komposisi & referensi KBLI),
  Diagram sektor, Penjelasan & anomali, serta Tabel tahunan.
"""

from __future__ import annotations

from typing import Any

import pandas as pd
import streamlit as st

from ui.components import kelompok_badge, render_blok_penjelasan
from ui.state import AppContext
from utils.charts import (
    render_bar_horizontal,
    render_donut_pangsa,
    render_tren_adhb_adhk,
    render_yoy_dan_ihi,
)
from utils.kbli_catalog import SEKTOR_BY_KODE, SUBSEKTORS_BY_SEKTOR
from utils.narrative_engine import buat_penjelasan_lengkap, deteksi_anomali_seri
from utils.pdrb_engine import format_angka_id, format_nilai_skala


def _fmt_persen(val: Any, desimal: int = 2, tanda_plus: bool = False) -> str:
    """Format nilai persentase dengan aman tanpa menghasilkan akhiran '%', 'None', atau 'N/A%'."""
    if val is None or pd.isna(val):
        return "—"
    return f"{format_angka_id(float(val), desimal, tanda_plus)}%"


def _bersihkan_teks(val: Any, default: str = "—") -> str:
    """Bersihkan nilai teks dari None/NaN agar tidak tampil mentah sebagai 'None' atau 'nan'."""
    if val is None or pd.isna(val):
        return default
    teks = str(val).strip()
    return default if not teks or teks.lower() in ("none", "nan") else teks


def _render_kpi_sektor(
    ctx: AppContext,
    seri_sek: pd.DataFrame,
    sek_now: pd.Series,
    thn_tampil_sek: int,
) -> None:
    """Merender 4 kartu KPI utama untuk sektor terpilih dengan sparkline seimbang."""
    spark_s_adhb = (seri_sek["adhb"] * ctx.faktor_tampil).round(ctx.desimal).dropna().tolist()
    spark_s_adhk = (seri_sek["adhk"] * ctx.faktor_tampil).round(ctx.desimal).dropna().tolist()
    spark_s_pangsa = seri_sek["pangsa_adhb_pct"].round(2).dropna().tolist() if "pangsa_adhb_pct" in seri_sek.columns else []
    spark_s_ihi = seri_sek["ihi"].round(2).dropna().tolist() if "ihi" in seri_sek.columns else []

    with st.grid(4, gap="small"):
        yoy_b = sek_now.get("yoy_adhb_pct")
        st.metric(
            f"Total ADHB Sektor ({thn_tampil_sek})",
            format_nilai_skala(sek_now["adhb"], ctx.snap["satuan_input"], ctx.satuan_tampilan, ctx.desimal),
            delta=None if pd.isna(yoy_b) else f"{format_angka_id(yoy_b, 2, True)}% YoY nominal",
            chart_data=spark_s_adhb if len(spark_s_adhb) >= 2 else None,
            border=True,
            height="stretch",
        )
        yoy_k = sek_now.get("yoy_adhk_pct")
        st.metric(
            f"Total ADHK TD {ctx.snap['tahun_dasar']}",
            format_nilai_skala(sek_now["adhk"], ctx.snap["satuan_input"], ctx.satuan_tampilan, ctx.desimal),
            delta=None if pd.isna(yoy_k) else f"{format_angka_id(yoy_k, 2, True)}% YoY riil",
            chart_data=spark_s_adhk if len(spark_s_adhk) >= 2 else None,
            border=True,
            height="stretch",
        )
        sog_val = sek_now.get("sumber_pertumbuhan_pp")
        st.metric(
            "Pangsa terhadap PDRB",
            _fmt_persen(sek_now.get("pangsa_adhb_pct"), 2),
            delta="—" if pd.isna(sog_val) else f"SoG {format_angka_id(sog_val, 2, True)} pp",
            delta_color="off",
            chart_data=spark_s_pangsa if len(spark_s_pangsa) >= 2 else None,
            border=True,
            height="stretch",
        )
        laju_i = sek_now.get("laju_ihi_pct")
        ihi_val = sek_now.get("ihi")
        st.metric(
            "Indeks Harga Implisit (IHI)",
            "—" if pd.isna(ihi_val) else format_angka_id(ihi_val, 2),
            delta=None if pd.isna(laju_i) else f"{format_angka_id(laju_i, 2, True)}% inflasi IHI",
            chart_data=spark_s_ihi if len(spark_s_ihi) >= 2 else None,
            border=True,
            height="stretch",
        )


def _render_tab_subsektor(
    ctx: AppContext,
    sel_sek: str,
    sub_in_sek_all: pd.DataFrame,
    sub_in_sek_now: pd.DataFrame,
    thn_tampil_sek: int,
    jml_sub_terdata: int,
) -> None:
    """Merender daftar kartu subsektor, grafik komposisi subsektor, dan katalog KBLI 2009."""
    st.subheader(f"Daftar subsektor di dalam Sektor {sel_sek} ({thn_tampil_sek})", anchor=False)
    st.caption(
        "Setiap subsektor dihitung terlebih dahulu lalu digabungkan membentuk total sektor ini. "
        "Klik salah satu kartu subsektor untuk melihat diagram, perhitungan, fenomena, dan anomalinya."
    )

    if sub_in_sek_now.empty:
        st.info(f"Belum ada rincian subsektor untuk Sektor {sel_sek} pada tahun {thn_tampil_sek}.")
    else:
        with st.grid(3, gap="small"):
            for _, sr in sub_in_sek_now.iterrows():
                sub_nm = _bersihkan_teks(sr.get("subsektor"), "Subsektor")
                sub_hist = sub_in_sek_all[sub_in_sek_all["subsektor"] == sub_nm]
                sub_anom = deteksi_anomali_seri(
                    sub_hist,
                    ctx.total_df,
                    kode_sektor=sel_sek,
                    nama_entitas=sub_nm,
                    level="subsektor",
                )
                n_warn = sum(1 for a in sub_anom if a["tingkat"] in ("tinggi", "sedang"))
                with st.container(border=True, height="stretch"):
                    hdr_badges = f":blue-badge[{_bersihkan_teks(sr.get('kode_sub'), sel_sek)}]"
                    if n_warn > 0:
                        hdr_badges += f" :orange-badge[{n_warn} anomali]"
                    st.markdown(hdr_badges)
                    st.markdown(f"**{sub_nm}**")
                    st.markdown(
                        f"ADHB: **{format_nilai_skala(sr['adhb'], ctx.snap['satuan_input'], ctx.satuan_tampilan, ctx.desimal)}**  \n"
                        f"Pangsa sektor: **{_fmt_persen(sr.get('pangsa_sektor_pct'), 2)}** · "
                        f"YoY: **{_fmt_persen(sr.get('yoy_adhk_pct'), 2, True)}**"
                    )
                    st.space("stretch")
                    if st.button(
                        "Lihat detail subsektor",
                        icon=":material/arrow_forward:",
                        key=f"open_sub_{sel_sek}_{sub_nm}",
                        width="stretch",
                    ):
                        st.session_state["selected_subsektor"] = sub_nm
                        st.rerun()

    if jml_sub_terdata > 1:
        st.space("small")
        c_s1, c_s2 = st.columns(2)
        with c_s1:
            with st.container(border=True):
                st.markdown(f"**Komposisi ADHB subsektor ({ctx.satuan_tampilan})**")
                comp_df = sub_in_sek_now.copy()
                comp_df["adhb_skala"] = comp_df["adhb"] * ctx.faktor_tampil
                render_bar_horizontal(
                    comp_df,
                    label_col="subsektor",
                    value_col="adhb_skala",
                    value_label=f"ADHB ({ctx.sat_short})",
                    alt_text=f"Perbandingan ADHB subsektor dalam Sektor {sel_sek} tahun {thn_tampil_sek}",
                    key=f"bar_sub_in_{sel_sek}",
                    desimal=ctx.desimal,
                )
        with c_s2:
            with st.container(border=True):
                st.markdown(f"**Pangsa subsektor dalam Sektor {sel_sek} (%)**")
                render_donut_pangsa(
                    sub_in_sek_now,
                    label_col="subsektor",
                    value_col="pangsa_sektor_pct",
                    alt_text=f"Struktur pangsa subsektor dalam Sektor {sel_sek} tahun {thn_tampil_sek}",
                    key=f"donut_sub_in_{sel_sek}",
                )

    # Katalog referensi subsektor resmi KBLI 2009 (dari PDF BAB II)
    katalog_subs = SUBSEKTORS_BY_SEKTOR.get(sel_sek, [])
    if katalog_subs:
        with st.expander(
            f"Referensi cakupan & kata kunci subsektor resmi KBLI 2009 untuk Sektor {sel_sek} ({len(katalog_subs)} subkategori)",
            icon=":material/menu_book:",
        ):
            ref_df = pd.DataFrame(
                [
                    {
                        "Kode": ks.kode_sub,
                        "Subsektor": ks.nama,
                        "KBLI": ks.kbli_codes,
                        "Metode ADHK": ks.metode_adhk,
                        "Kata Kunci": ", ".join(ks.keywords[:6]),
                    }
                    for ks in katalog_subs
                ]
            )
            st.dataframe(
                ref_df,
                hide_index=True,
                alt=f"Referensi subsektor KBLI 2009 untuk Sektor {sel_sek}",
                column_config={
                    "Kode": st.column_config.TextColumn("Kode", width="small"),
                    "Subsektor": st.column_config.TextColumn("Subsektor", width="medium"),
                    "KBLI": st.column_config.TextColumn("KBLI", width="small"),
                    "Metode ADHK": st.column_config.TextColumn("Metode ADHK", width="medium"),
                    "Kata Kunci": st.column_config.TextColumn("Kata Kunci", width="large"),
                },
            )


def _render_tab_diagram(
    ctx: AppContext,
    sel_sek: str,
    nama_sek: str,
    seri_sek: pd.DataFrame,
) -> None:
    """Merender dua diagram utama sektor: Tren ADHB vs ADHK dan Laju YoY & Inflasi IHI."""
    c1, c2 = st.columns(2)
    with c1:
        with st.container(border=True):
            st.markdown(f"**Tren ADHB vs ADHK Sektor {sel_sek} ({ctx.satuan_tampilan})**")
            render_tren_adhb_adhk(
                seri_sek,
                satuan_input=ctx.snap["satuan_input"],
                satuan_tampilan=ctx.satuan_tampilan,
                desimal=ctx.desimal,
                judul_entitas=nama_sek,
                key=f"chart_sek_tren_{sel_sek}",
            )
    with c2:
        with st.container(border=True):
            st.markdown("**Laju pertumbuhan riil YoY & inflasi implisit (%)**")
            render_yoy_dan_ihi(
                seri_sek,
                judul_entitas=nama_sek,
                key=f"chart_sek_yoy_{sel_sek}",
            )


def _render_tab_tabel(ctx: AppContext, sel_sek: str, seri_sek: pd.DataFrame) -> None:
    """Merender tabel ringkasan metrik tahunan sektor."""
    with st.container(border=True):
        st.markdown(f"**Ringkasan tahunan Sektor {sel_sek} ({ctx.satuan_tampilan})**")
        if seri_sek.empty:
            st.info("Belum ada data tahunan untuk sektor ini.")
            return

        t_sek = seri_sek.sort_values("tahun", ascending=False).copy()
        t_sek["adhb_tampil"] = pd.to_numeric(t_sek["adhb"], errors="coerce").mul(ctx.faktor_tampil).round(ctx.desimal)
        t_sek["adhk_tampil"] = pd.to_numeric(t_sek["adhk"], errors="coerce").mul(ctx.faktor_tampil).round(ctx.desimal)
        for num_col in ("pangsa_adhb_pct", "yoy_adhk_pct", "sumber_pertumbuhan_pp", "ihi", "laju_ihi_pct"):
            if num_col in t_sek.columns:
                t_sek[num_col] = pd.to_numeric(t_sek[num_col], errors="coerce")
        t_sek["status_angka"] = t_sek["status_angka"].map(_bersihkan_teks)

        st.dataframe(
            t_sek[
                [
                    "tahun",
                    "jml_subsektor",
                    "adhb_tampil",
                    "adhk_tampil",
                    "pangsa_adhb_pct",
                    "yoy_adhk_pct",
                    "sumber_pertumbuhan_pp",
                    "ihi",
                    "laju_ihi_pct",
                    "status_angka",
                ]
            ],
            hide_index=True,
            alt=f"Tabel metrik tahunan Sektor {sel_sek} dalam satuan {ctx.satuan_tampilan}",
            column_config={
                "tahun": st.column_config.NumberColumn("Tahun", format="%d", width="small"),
                "jml_subsektor": st.column_config.NumberColumn("Subsektor", format="%d", width="small"),
                "adhb_tampil": st.column_config.NumberColumn(
                    f"ADHB ({ctx.sat_short})", format=f"%.{ctx.desimal}f"
                ),
                "adhk_tampil": st.column_config.NumberColumn(
                    f"ADHK ({ctx.sat_short})", format=f"%.{ctx.desimal}f"
                ),
                "pangsa_adhb_pct": st.column_config.NumberColumn("Pangsa (%)", format="%.2f%%", width="small"),
                "yoy_adhk_pct": st.column_config.NumberColumn("YoY ADHK (%)", format="%.2f%%", width="small"),
                "sumber_pertumbuhan_pp": st.column_config.NumberColumn("SoG (pp)", format="%.2f", width="small"),
                "ihi": st.column_config.NumberColumn("IHI", format="%.2f", width="small"),
                "laju_ihi_pct": st.column_config.NumberColumn("Inflasi IHI (%)", format="%.2f%%", width="small"),
                "status_angka": st.column_config.TextColumn("Status", width="medium"),
            },
        )


def render_sektor_detail(ctx: AppContext, sel_sek: str) -> None:
    """Merender halaman Detail Sektor (Level 1) untuk kode sektor `sel_sek`."""
    if ctx.sektor_df.empty:
        st.warning("Data sektor kosong pada dataset aktif.")
        return

    seri_sek = ctx.sektor_df[ctx.sektor_df["kode_sektor"] == sel_sek].sort_values("tahun")
    if seri_sek.empty:
        st.warning("Data sektor tidak ditemukan pada dataset aktif.")
        return

    sek_meta = SEKTOR_BY_KODE.get(sel_sek)
    nama_sek = _bersihkan_teks(seri_sek.iloc[0].get("nama_sektor"), f"Sektor {sel_sek}")
    kelompok_sek = _bersihkan_teks(seri_sek.iloc[0].get("kelompok_makro"), "Belum Terpetakan")
    icon_sek = sek_meta.icon if sek_meta else ":material/category:"

    if st.button("Kembali ke daftar sektor", icon=":material/arrow_back:", key="btn_back_all"):
        st.session_state["selected_sektor"] = None
        st.session_state["selected_subsektor"] = None
        st.rerun()

    st.caption(f"Semua sektor  /  Sektor {sel_sek}")
    st.title(f"[{sel_sek}] {nama_sek}", icon=icon_sek, anchor=False)

    sek_now_df = seri_sek[seri_sek["tahun"] == ctx.tahun_fokus]
    sek_now = sek_now_df.iloc[0] if not sek_now_df.empty else seri_sek.iloc[-1]
    thn_tampil_sek = int(sek_now["tahun"])

    if ctx.sub_df.empty:
        sub_in_sek_all = pd.DataFrame()
        sub_in_sek_now = pd.DataFrame()
        jml_sub_terdata = 0
    else:
        sub_in_sek_all = ctx.sub_df[ctx.sub_df["kode_sektor"] == sel_sek].copy()
        sub_in_sek_now = sub_in_sek_all[sub_in_sek_all["tahun"] == thn_tampil_sek].sort_values(
            "adhb", ascending=False
        )
        jml_sub_terdata = int(sub_in_sek_now["subsektor"].nunique())

    status_tampil = _bersihkan_teks(sek_now.get("status_angka"))
    st.markdown(
        f"{kelompok_badge(kelompok_sek)} :primary-badge[{jml_sub_terdata} subsektor tergabung] "
        f":gray-badge[Status {thn_tampil_sek}: {status_tampil}]"
    )

    _render_kpi_sektor(ctx, seri_sek, sek_now, thn_tampil_sek)

    # Navigasi internal sektor tanpa tumpang tindih
    sub_view = st.segmented_control(
        "Tampilan detail sektor",
        options=["Subsektor & rincian", "Diagram sektor", "Penjelasan & anomali", "Tabel tahunan"],
        default="Subsektor & rincian",
        required=True,
        key=f"sek_view_{sel_sek}",
        label_visibility="collapsed",
    )

    if sub_view == "Subsektor & rincian":
        _render_tab_subsektor(
            ctx, sel_sek, sub_in_sek_all, sub_in_sek_now, thn_tampil_sek, jml_sub_terdata
        )
    elif sub_view == "Diagram sektor":
        _render_tab_diagram(ctx, sel_sek, nama_sek, seri_sek)
    elif sub_view == "Penjelasan & anomali":
        paket_sek = buat_penjelasan_lengkap(
            seri_sek,
            ctx.total_df,
            kode_sektor=sel_sek,
            nama_entitas=nama_sek,
            tahun_fokus=thn_tampil_sek,
            satuan_input=ctx.snap["satuan_input"],
            satuan_tampilan=ctx.satuan_tampilan,
            desimal=ctx.desimal,
            level="sektor",
        )
        render_blok_penjelasan(paket_sek, judul_metode=f"Sektor {sel_sek}")
    else:  # Tabel tahunan
        _render_tab_tabel(ctx, sel_sek, seri_sek)
