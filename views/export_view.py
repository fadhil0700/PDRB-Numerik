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

    raw_df = snap.get("raw_df") if isinstance(snap.get("raw_df"), pd.DataFrame) else pd.DataFrame()
    audit_df = snap.get("audit_df") if isinstance(snap.get("audit_df"), pd.DataFrame) else pd.DataFrame()
    clean_df = snap.get("clean_df") if isinstance(snap.get("clean_df"), pd.DataFrame) else pd.DataFrame()

    st.title("Export laporan & validasi pipeline", icon=":material/download:", anchor=False)
    st.caption(f"Audit matematis 3 layer (raw -> clean -> calc) dan unduh laporan dalam satuan {satuan_tampilan}.")

    # Ringkasan 4 kartu pipeline
    with st.grid(4, gap="small"):
        st.metric("Layer 1: Data mentah", f"{len(raw_df):,} baris", border=True, height="stretch")
        st.metric("Baris disaring / audit", f"{len(audit_df):,} baris", border=True, height="stretch")
        st.metric("Layer 2: Data bersih", f"{len(clean_df):,} baris", border=True, height="stretch")
        st.metric("Layer 3: Sektor × Tahun", f"{len(sektor_df):,} baris", border=True, height="stretch")

    # Tabel rekonsiliasi matematis
    per_tahun = audit_math.get("per_tahun", {}) if isinstance(audit_math, dict) else {}
    cek_rows = []
    for t in sorted(per_tahun.keys(), reverse=True):
        c = per_tahun[t]
        cek_rows.append(
            {
                "Tahun": t,
                "Total Pangsa (%)": c.get("sum_pangsa"),
                "Status Pangsa": "OK (100%)" if c.get("pangsa_ok") else "Periksa",
                "Sum SoG (pp)": c.get("sum_sog"),
                "YoY Makro (%)": c.get("yoy_makro"),
                "Rekonsiliasi SoG": "OK" if c.get("sog_ok") else "Selisih",
                "Rollup Subsektor = Sektor": "OK" if c.get("rollup_ok") else "Selisih",
            }
        )
    with st.container(border=True):
        st.markdown("**Pemeriksaan konsistensi matematis**")
        if not cek_rows:
            st.info("Belum ada data rekonsiliasi tahunan untuk ditampilkan.")
        else:
            cek_df = pd.DataFrame(cek_rows)
            for num_col in ("Total Pangsa (%)", "Sum SoG (pp)", "YoY Makro (%)"):
                cek_df[num_col] = pd.to_numeric(cek_df[num_col], errors="coerce")
            st.dataframe(
                cek_df,
                hide_index=True,
                alt="Tabel pemeriksaan rekonsiliasi pangsa, sumber pertumbuhan, dan rollup subsektor ke sektor",
                column_config={
                    "Tahun": st.column_config.NumberColumn("Tahun", format="%d", width="small"),
                    "Total Pangsa (%)": st.column_config.NumberColumn(
                        "Total Pangsa (%)", format="%.4f%%", width="small"
                    ),
                    "Status Pangsa": st.column_config.TextColumn("Status Pangsa", width="small"),
                    "Sum SoG (pp)": st.column_config.NumberColumn("Sum SoG (pp)", format="%.4f", width="small"),
                    "YoY Makro (%)": st.column_config.NumberColumn("YoY Makro (%)", format="%.4f%%", width="small"),
                    "Rekonsiliasi SoG": st.column_config.TextColumn("Rekonsiliasi SoG", width="small"),
                    "Rollup Subsektor = Sektor": st.column_config.TextColumn(
                        "Rollup Subsektor = Sektor", width="medium"
                    ),
                },
            )

    # Unduh laporan
    anomali_all_df = (
        pd.DataFrame()
        if (sektor_df.empty or total_df.empty)
        else deteksi_semua_anomali(sektor_df, sub_df, total_df, tahun_fokus)
    )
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
                clean_df=clean_df,
                raw_df=raw_df,
                audit_df=audit_df,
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
    with st.expander(f"Log audit baris disaring ({len(audit_df)} baris)", icon=":material/filter_alt:"):
        if audit_df.empty:
            st.success("Seluruh baris data mentah lolos validasi.", icon=":material/check_circle:")
        else:
            st.dataframe(audit_df, hide_index=True, alt="Daftar baris yang disaring saat pembersihan data")

    with st.expander(f"Ringkasan anomali terdeteksi tahun {tahun_fokus} ({len(anomali_all_df)} temuan)", icon=":material/warning:"):
        if anomali_all_df.empty:
            st.success("Tidak ada anomali terdeteksi pada tahun fokus.", icon=":material/check_circle:")
        else:
            st.dataframe(anomali_all_df, hide_index=True, alt="Daftar anomali yang terdeteksi pada tahun fokus")
