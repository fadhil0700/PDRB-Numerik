"""
Halaman Export Laporan & Validasi Pipeline 3 Layer.

Mengelola audit matematis 3 layer (raw -> clean -> calc), tabel pemeriksaan
konsistensi pangsa/SoG/rollup, tombol unduh tabel olahan (CSV & Excel
laporan lengkap), serta log audit baris disaring dan daftar anomali.
"""

from __future__ import annotations

import pandas as pd
import streamlit as st

from ui.state import AppContext
from utils.export_excel import HAS_OPENPYXL, buat_excel_laporan_lengkap
from utils.narrative_engine import deteksi_semua_anomali


def render_export(ctx: AppContext) -> None:
    """Merender halaman Export laporan & validasi pipeline."""
    snap = ctx.snap
    sub_df = ctx.sub_df
    sektor_df = ctx.sektor_df
    makro_df = ctx.makro_df
    total_df = ctx.total_df
    audit_math = ctx.audit_math
    tahun_fokus = ctx.tahun_fokus
    satuan_tampilan = ctx.satuan_tampilan
    desimal = ctx.desimal

    st.title("Export laporan & validasi pipeline", icon=":material/download:", anchor=False)
    st.caption(f"Audit matematis 3 layer (raw -> clean -> calc) dan unduh laporan dalam satuan {satuan_tampilan}.")

    # Ringkasan 4 kartu pipeline
    with st.grid(4, gap="small"):
        st.metric("Layer 1: Data mentah", f"{len(snap['raw_df']):,} baris", border=True, height="stretch")
        st.metric("Baris disaring / audit", f"{len(snap['audit_df']):,} baris", border=True, height="stretch")
        st.metric("Layer 2: Data bersih", f"{len(snap['clean_df']):,} baris", border=True, height="stretch")
        st.metric("Layer 3: Sektor × Tahun", f"{len(sektor_df):,} baris", border=True, height="stretch")

    # Tabel rekonsiliasi matematis
    cek_rows = []
    for t in sorted(audit_math["per_tahun"].keys(), reverse=True):
        c = audit_math["per_tahun"][t]
        cek_rows.append(
            {
                "Tahun": t,
                "Total Pangsa (%)": c["sum_pangsa"],
                "Status Pangsa": "OK (100%)" if c["pangsa_ok"] else "Periksa",
                "Sum SoG (pp)": c["sum_sog"],
                "YoY Makro (%)": c["yoy_makro"],
                "Rekonsiliasi SoG": "OK" if c["sog_ok"] else "Selisih",
                "Rollup Subsektor = Sektor": "OK" if c["rollup_ok"] else "Selisih",
            }
        )
    with st.container(border=True):
        st.markdown("**Pemeriksaan konsistensi matematis**")
        st.dataframe(
            pd.DataFrame(cek_rows),
            hide_index=True,
            alt="Tabel pemeriksaan rekonsiliasi pangsa, sumber pertumbuhan, dan rollup subsektor ke sektor",
            column_config={
                "Tahun": st.column_config.NumberColumn(format="%d"),
                "Total Pangsa (%)": st.column_config.NumberColumn(format="%.4f%%"),
                "Sum SoG (pp)": st.column_config.NumberColumn(format="%.4f"),
                "YoY Makro (%)": st.column_config.NumberColumn(format="%.4f%%"),
            },
        )

    # Unduh laporan
    anomali_all_df = deteksi_semua_anomali(sektor_df, sub_df, total_df, tahun_fokus)
    with st.container(border=True):
        st.markdown("**Unduh laporan & tabel hasil olahan**")
        e1, e2, e3, e4 = st.columns(4)
        e1.download_button(
            "Per Sektor (.csv)",
            data=sektor_df.to_csv(index=False).encode("utf-8"),
            file_name="pdrb_per_sektor.csv",
            mime="text/csv",
            width="stretch",
        )
        e2.download_button(
            "Per Subsektor (.csv)",
            data=sub_df.to_csv(index=False).encode("utf-8"),
            file_name="pdrb_per_subsektor.csv",
            mime="text/csv",
            width="stretch",
        )
        e3.download_button(
            "Ringkasan Makro (.csv)",
            data=total_df.to_csv(index=False).encode("utf-8"),
            file_name="pdrb_ringkasan_makro.csv",
            mime="text/csv",
            width="stretch",
        )
        if HAS_OPENPYXL:
            excel_bytes = buat_excel_laporan_lengkap(
                wilayah=snap["wilayah"],
                satuan_input=snap["satuan_input"],
                satuan_tampilan=satuan_tampilan,
                tahun_dasar=snap["tahun_dasar"],
                desimal=desimal,
                total_df=total_df,
                sektor_df=sektor_df,
                sub_df=sub_df,
                makro_df=makro_df,
                anomali_df=anomali_all_df,
                clean_df=snap["clean_df"],
                raw_df=snap["raw_df"],
                audit_df=snap["audit_df"],
            )
            e4.download_button(
                "Laporan Lengkap (.xlsx)",
                data=excel_bytes,
                file_name="laporan_pdrb_lengkap.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                type="primary",
                width="stretch",
            )
        else:
            e4.warning("Pasang openpyxl untuk export Excel.")

    # Audit baris disaring & anomali
    with st.expander(f"Log audit baris disaring ({len(snap['audit_df'])} baris)", icon=":material/filter_alt:"):
        if snap["audit_df"].empty:
            st.success("Seluruh baris data mentah lolos validasi.", icon=":material/check_circle:")
        else:
            st.dataframe(snap["audit_df"], hide_index=True, alt="Daftar baris yang disaring saat pembersihan data")

    with st.expander(f"Ringkasan anomali terdeteksi tahun {tahun_fokus} ({len(anomali_all_df)} temuan)", icon=":material/warning:"):
        if anomali_all_df.empty:
            st.success("Tidak ada anomali terdeteksi pada tahun fokus.", icon=":material/check_circle:")
        else:
            st.dataframe(anomali_all_df, hide_index=True, alt="Daftar anomali yang terdeteksi pada tahun fokus")
