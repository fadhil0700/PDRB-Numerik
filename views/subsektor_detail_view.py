"""
Tampilan Level 2: Detail Subsektor PDRB (di dalam suatu sektor).

File ini mengatur:
- Tombol navigasi kembali ke sektor induk / semua sektor dan breadcrumb.
- 4 kartu KPI subsektor (ADHB, ADHK, Pangsa dalam sektor, dan IHI).
- Diagram sederhana subsektor (Tren ADHB vs ADHK serta Laju YoY & Inflasi IHI).
- Blok penjelasan perhitungan, fenomena, dan anomali subsektor.
- Tabel data bersih & metrik tahunan subsektor.
"""

from __future__ import annotations

from typing import Any

import pandas as pd
import streamlit as st

from ui.components import render_blok_penjelasan
from ui.state import AppContext
from utils.charts import render_tren_adhb_adhk, render_yoy_dan_ihi
from utils.narrative_engine import buat_penjelasan_lengkap
from utils.pdrb_engine import format_angka_id, format_nilai_skala


def _fmt_persen(val: Any, desimal: int = 2, tanda_plus: bool = False) -> str:
    """Format nilai persentase dengan aman tanpa menghasilkan akhiran 'None%' atau 'N/A%'."""
    if val is None or pd.isna(val):
        return "—"
    return f"{format_angka_id(float(val), desimal, tanda_plus)}%"


def _bersihkan_teks(val: Any, default: str = "—") -> str:
    """Bersihkan nilai teks dari None/NaN agar tidak tampil mentah sebagai 'None' atau 'nan'."""
    if val is None or pd.isna(val):
        return default
    teks = str(val).strip()
    return default if not teks or teks.lower() in ("none", "nan") else teks


def _render_kpi_subsektor(
    ctx: AppContext,
    sel_sek: str,
    seri_sub: pd.DataFrame,
    sub_now: pd.Series,
    thn_tampil_sub: int,
) -> None:
    """Merender 4 kartu KPI utama untuk subsektor terpilih."""
    spark_adhb = (seri_sub["adhb"] * ctx.faktor_tampil).round(ctx.desimal).dropna().tolist()
    spark_adhk = (seri_sub["adhk"] * ctx.faktor_tampil).round(ctx.desimal).dropna().tolist()

    with st.grid(4, gap="small"):
        yoy_b = sub_now.get("yoy_adhb_pct")
        st.metric(
            f"ADHB ({thn_tampil_sub})",
            format_nilai_skala(sub_now["adhb"], ctx.snap["satuan_input"], ctx.satuan_tampilan, ctx.desimal),
            delta=None if pd.isna(yoy_b) else f"{format_angka_id(yoy_b, 2, True)}% YoY",
            chart_data=spark_adhb if len(spark_adhb) >= 2 else None,
            border=True,
            height="stretch",
        )
        yoy_k = sub_now.get("yoy_adhk_pct")
        st.metric(
            f"ADHK TD {ctx.snap['tahun_dasar']} ({thn_tampil_sub})",
            format_nilai_skala(sub_now["adhk"], ctx.snap["satuan_input"], ctx.satuan_tampilan, ctx.desimal),
            delta=None if pd.isna(yoy_k) else f"{format_angka_id(yoy_k, 2, True)}% riil",
            chart_data=spark_adhk if len(spark_adhk) >= 2 else None,
            border=True,
            height="stretch",
        )
        pangsa_pdrb = sub_now.get("pangsa_adhb_pct")
        st.metric(
            f"Pangsa dalam Sektor {sel_sek}",
            _fmt_persen(sub_now.get("pangsa_sektor_pct"), 2),
            delta="—" if pd.isna(pangsa_pdrb) else f"{format_angka_id(pangsa_pdrb, 2)}% dr total PDRB",
            delta_color="off",
            border=True,
            height="stretch",
        )
        laju_i = sub_now.get("laju_ihi_pct")
        ihi_val = sub_now.get("ihi")
        st.metric(
            "Indeks Harga Implisit (IHI)",
            "—" if pd.isna(ihi_val) else format_angka_id(ihi_val, 2),
            delta=None if pd.isna(laju_i) else f"{format_angka_id(laju_i, 2, True)}% inflasi IHI",
            border=True,
            height="stretch",
        )


def _render_tabel_subsektor(ctx: AppContext, sel_sub: str, seri_sub: pd.DataFrame) -> None:
    """Merender tabel data bersih dan metrik tahunan subsektor."""
    with st.container(border=True):
        st.markdown(f"**Tabel data bersih & metrik subsektor ({ctx.satuan_tampilan})**")
        if seri_sub.empty:
            st.info("Belum ada data tahunan untuk subsektor ini.")
            return

        tbl_sub = seri_sub.sort_values("tahun", ascending=False).copy()
        tbl_sub["adhb_tampil"] = pd.to_numeric(tbl_sub["adhb"], errors="coerce").mul(ctx.faktor_tampil).round(ctx.desimal)
        tbl_sub["adhk_tampil"] = pd.to_numeric(tbl_sub["adhk"], errors="coerce").mul(ctx.faktor_tampil).round(ctx.desimal)
        for num_col in (
            "pangsa_sektor_pct",
            "pangsa_adhb_pct",
            "yoy_adhk_pct",
            "sog_sektor_pp",
            "ihi",
            "laju_ihi_pct",
        ):
            if num_col in tbl_sub.columns:
                tbl_sub[num_col] = pd.to_numeric(tbl_sub[num_col], errors="coerce")
        tbl_sub["status_angka"] = tbl_sub["status_angka"].map(_bersihkan_teks)

        st.dataframe(
            tbl_sub[
                [
                    "tahun",
                    "adhb_tampil",
                    "adhk_tampil",
                    "pangsa_sektor_pct",
                    "pangsa_adhb_pct",
                    "yoy_adhk_pct",
                    "sog_sektor_pp",
                    "ihi",
                    "laju_ihi_pct",
                    "status_angka",
                ]
            ],
            hide_index=True,
            alt=f"Tabel metrik tahunan subsektor {sel_sub} dalam satuan {ctx.satuan_tampilan}",
            column_config={
                "tahun": st.column_config.NumberColumn("Tahun", format="%d", width="small"),
                "adhb_tampil": st.column_config.NumberColumn(
                    f"ADHB ({ctx.sat_short})", format=f"%.{ctx.desimal}f"
                ),
                "adhk_tampil": st.column_config.NumberColumn(
                    f"ADHK ({ctx.sat_short})", format=f"%.{ctx.desimal}f"
                ),
                "pangsa_sektor_pct": st.column_config.NumberColumn("Pangsa Sektor (%)", format="%.2f%%", width="small"),
                "pangsa_adhb_pct": st.column_config.NumberColumn("Pangsa PDRB (%)", format="%.2f%%", width="small"),
                "yoy_adhk_pct": st.column_config.NumberColumn("YoY ADHK (%)", format="%.2f%%", width="small"),
                "sog_sektor_pp": st.column_config.NumberColumn("Kontribusi Sektor (pp)", format="%.2f", width="small"),
                "ihi": st.column_config.NumberColumn("IHI", format="%.2f", width="small"),
                "laju_ihi_pct": st.column_config.NumberColumn("Inflasi IHI (%)", format="%.2f%%", width="small"),
                "status_angka": st.column_config.TextColumn("Status", width="medium"),
            },
        )


def render_subsektor_detail(ctx: AppContext, sel_sek: str, sel_sub: str) -> None:
    """Merender halaman Detail Subsektor (Level 2) untuk `sel_sub` di dalam sektor `sel_sek`."""
    seri_sub = (
        pd.DataFrame()
        if ctx.sub_df.empty
        else ctx.sub_df[
            (ctx.sub_df["kode_sektor"] == sel_sek) & (ctx.sub_df["subsektor"] == sel_sub)
        ].sort_values("tahun")
    )
    seri_parent = (
        pd.DataFrame()
        if ctx.sektor_df.empty
        else ctx.sektor_df[ctx.sektor_df["kode_sektor"] == sel_sek].sort_values("tahun")
    )
    nama_sek_induk = (
        _bersihkan_teks(seri_parent.iloc[0].get("nama_sektor"), sel_sek)
        if not seri_parent.empty
        else sel_sek
    )

    with st.container(horizontal=True, vertical_alignment="center"):
        if st.button("Kembali ke sektor", icon=":material/arrow_back:", key="btn_back_to_sek"):
            st.session_state["selected_subsektor"] = None
            st.rerun()
        if st.button(
            "Semua sektor",
            icon=":material/grid_view:",
            type="tertiary",
            key="btn_back_all_from_sub",
        ):
            st.session_state["selected_sektor"] = None
            st.session_state["selected_subsektor"] = None
            st.rerun()

    st.caption(f"Semua sektor  /  [{sel_sek}] {nama_sek_induk}  /  {sel_sub}")
    st.title(sel_sub, icon=":material/subdirectory_arrow_right:", anchor=False)

    if seri_sub.empty:
        st.warning("Data subsektor tidak ditemukan pada dataset aktif.")
        return

    kode_sub_val = _bersihkan_teks(seri_sub.iloc[0].get("kode_sub"), sel_sek)
    sub_now_df = seri_sub[seri_sub["tahun"] == ctx.tahun_fokus]
    sub_now = sub_now_df.iloc[0] if not sub_now_df.empty else seri_sub.iloc[-1]
    thn_tampil_sub = int(sub_now["tahun"])

    metode_tampil = _bersihkan_teks(sub_now.get("metode_hitung"), "Langsung")
    status_tampil = _bersihkan_teks(sub_now.get("status_angka"))
    st.markdown(
        f":primary-badge[Sektor {sel_sek}] :blue-badge[Sub {kode_sub_val}] "
        f":gray-badge[{metode_tampil}] :gray-badge[Status {thn_tampil_sub}: {status_tampil}]"
    )

    _render_kpi_subsektor(ctx, sel_sek, seri_sub, sub_now, thn_tampil_sub)

    # Diagram sederhana subsektor
    c1, c2 = st.columns(2)
    with c1:
        with st.container(border=True):
            st.markdown(f"**Tren ADHB vs ADHK ({ctx.satuan_tampilan})**")
            render_tren_adhb_adhk(
                seri_sub,
                satuan_input=ctx.snap["satuan_input"],
                satuan_tampilan=ctx.satuan_tampilan,
                desimal=ctx.desimal,
                judul_entitas=sel_sub,
                key=f"chart_sub_tren_{sel_sek}_{sel_sub}",
            )
    with c2:
        with st.container(border=True):
            st.markdown("**Laju pertumbuhan riil YoY & inflasi implisit (%)**")
            render_yoy_dan_ihi(
                seri_sub,
                judul_entitas=sel_sub,
                key=f"chart_sub_yoy_{sel_sek}_{sel_sub}",
            )

    # Penjelasan Perhitungan, Fenomena, Anomali Subsektor
    paket_sub = buat_penjelasan_lengkap(
        seri_sub,
        ctx.total_df,
        kode_sektor=sel_sek,
        nama_entitas=sel_sub,
        tahun_fokus=thn_tampil_sub,
        satuan_input=ctx.snap["satuan_input"],
        satuan_tampilan=ctx.satuan_tampilan,
        desimal=ctx.desimal,
        kode_sub=kode_sub_val,
        parent_sektor_df=seri_parent,
        level="subsektor",
    )
    render_blok_penjelasan(paket_sub, judul_metode=sel_sub)

    _render_tabel_subsektor(ctx, sel_sub, seri_sub)
