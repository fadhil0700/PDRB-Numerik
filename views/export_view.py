"""
Halaman Export Laporan Bergaya Lampiran BPS & Validasi Pipeline 3 Layer.

Mengelola:
- Pilihan tabel Lampiran BPS (Tabel 1 s.d. Tabel 7 + lembar tambahan) dan pilihan tahun export.
- Pratinjau tabel melebar (Kategori, Lapangan Usaha, Tahun-tahun + Total PDRB) ala halaman akhir PDF BPS.
- Unduh Excel multi-sheet berformat hijau BPS (.xlsx) dan CSV terfilter.
- Audit matematis 3 layer (raw -> clean -> calc) dan log baris disaring / anomali.
"""

from __future__ import annotations

import pandas as pd
import streamlit as st

from ui.state import AppContext
from utils.export_excel import (
    ALL_EXPORT_OPTIONS,
    DEFAULT_LAMPIRAN_IDS,
    HAS_OPENPYXL,
    LAMPIRAN_BPS_SPECS,
    bangun_tabel_lampiran_bps,
    buat_excel_laporan_lengkap,
)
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
    st.caption(
        f"Susun laporan bergaya Lampiran PDF BPS (Tabel 1–7) sesuai tabel dan tahun pilihan dalam satuan {satuan_tampilan}."
    )

    # 1. Konfigurasi Pilihan Tabel & Tahun Export
    semua_tahun = sorted(int(t) for t in total_df["tahun"].unique().tolist()) if not total_df.empty else []
    opt_label_map = {s["id"]: s["label"] for s in ALL_EXPORT_OPTIONS}
    all_opt_ids = [s["id"] for s in ALL_EXPORT_OPTIONS]

    anomali_all_df = (
        pd.DataFrame()
        if (sektor_df.empty or total_df.empty)
        else deteksi_semua_anomali(sektor_df, sub_df, total_df, tahun_fokus)
    )

    with st.container(border=True):
        st.markdown("**:material/tune: Pilih tabel & tahun untuk di-export**")
        c_tbl, c_thn = st.columns([1.6, 1.0])
        with c_tbl:
            tabel_pilihan = st.multiselect(
                "Tabel Lampiran BPS & lembar tambahan",
                options=all_opt_ids,
                default=DEFAULT_LAMPIRAN_IDS,
                format_func=lambda x: opt_label_map.get(x, x),
                key="export_tabel_pilihan",
                help="Pilih satu atau beberapa tabel bergaya Lampiran PDF BPS (Tabel 1–7) serta lembar rincian tambahan.",
            )
        with c_thn:
            tahun_pilihan = st.multiselect(
                "Tahun yang disertakan",
                options=semua_tahun,
                default=semua_tahun,
                key="export_tahun_pilihan",
                help="Hanya tahun yang dipilih yang akan masuk ke kolom tabel Lampiran BPS dan file export.",
            )

        tahun_use = sorted(int(t) for t in tahun_pilihan) if tahun_pilihan else []

        if not tabel_pilihan or not tahun_use:
            st.warning("Pilih minimal 1 tabel dan 1 tahun untuk mengaktifkan pratinjau dan unduhan.")
        else:
            rentang_slug = f"{tahun_use[0]}_{tahun_use[-1]}" if len(tahun_use) >= 2 else str(tahun_use[0])
            sek_filt = sektor_df[sektor_df["tahun"].isin(tahun_use)]
            sub_filt = sub_df[sub_df["tahun"].isin(tahun_use)]
            tot_filt = total_df[total_df["tahun"].isin(tahun_use)]

            st.space("small")
            e1, e2, e3, e4 = st.columns([1.5, 1, 1, 1])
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
                    tabel_pilihan=tabel_pilihan,
                    tahun_pilihan=tahun_use,
                )
                e1.download_button(
                    f"Unduh Lampiran BPS ({len(tabel_pilihan)} sheet · .xlsx)",
                    data=excel_bytes,
                    file_name=f"lampiran_pdrb_bps_{rentang_slug}.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    type="primary",
                    width="stretch",
                )
            else:
                e1.warning("Pasang openpyxl untuk export Excel.")

            e2.download_button(
                "Per Sektor (.csv)",
                data=sek_filt.to_csv(index=False).encode("utf-8"),
                file_name=f"pdrb_per_sektor_{rentang_slug}.csv",
                mime="text/csv",
                width="stretch",
            )
            e3.download_button(
                "Per Subsektor (.csv)",
                data=sub_filt.to_csv(index=False).encode("utf-8"),
                file_name=f"pdrb_per_subsektor_{rentang_slug}.csv",
                mime="text/csv",
                width="stretch",
            )
            e4.download_button(
                "Ringkasan Makro (.csv)",
                data=tot_filt.to_csv(index=False).encode("utf-8"),
                file_name=f"pdrb_ringkasan_makro_{rentang_slug}.csv",
                mime="text/csv",
                width="stretch",
            )

    # 2. Pratinjau Tabel Lampiran BPS (Format Melebar seperti halaman akhir PDF)
    lampiran_terpilih = [s for s in LAMPIRAN_BPS_SPECS if s["id"] in tabel_pilihan]
    if lampiran_terpilih and tahun_pilihan:
        tahun_use = sorted(int(t) for t in tahun_pilihan)
        rentang_str = f"{tahun_use[0]}–{tahun_use[-1]}" if len(tahun_use) >= 2 else str(tahun_use[0])

        with st.container(border=True):
            with st.container(horizontal=True, vertical_alignment="center"):
                st.markdown("**:material/table_view: Pratinjau tabel Lampiran BPS**")
                preview_id = st.selectbox(
                    "Pilih tabel pratinjau",
                    options=[s["id"] for s in lampiran_terpilih],
                    format_func=lambda x: opt_label_map.get(x, x),
                    key="export_preview_tabel",
                    label_visibility="collapsed",
                )

            spec_cur = next(s for s in lampiran_terpilih if s["id"] == preview_id)
            df_prev, tahun_headers = bangun_tabel_lampiran_bps(
                preview_id,
                sektor_df=sektor_df,
                total_df=total_df,
                satuan_input=snap["satuan_input"],
                satuan_tampilan=satuan_tampilan,
                tahun_list=tahun_use,
                desimal=desimal,
            )
            judul_prev = spec_cur["judul_tpl"].format(
                wilayah=snap["wilayah"],
                satuan=satuan_tampilan,
                tahun_dasar=snap["tahun_dasar"],
                tahun_awal=tahun_use[0],
                rentang=rentang_str,
            )
            st.caption(judul_prev)

            col_cfg: dict[str, object] = {
                "Kategori": st.column_config.TextColumn("Kategori", width="small"),
                "Lapangan Usaha": st.column_config.TextColumn("Lapangan Usaha", width="large"),
            }
            if spec_cur["kind"] == "currency":
                fmt_str = f"%,.{desimal}f"
            elif spec_cur["kind"] == "index1":
                fmt_str = "%.1f"
            else:
                fmt_str = "%.2f"
            for hdr in tahun_headers:
                col_cfg[hdr] = st.column_config.NumberColumn(hdr, format=fmt_str)

            st.dataframe(
                df_prev,
                hide_index=True,
                column_config=col_cfg,
                alt=judul_prev,
            )

            st.download_button(
                f"Unduh {spec_cur['sheet']} (.csv)",
                data=df_prev.to_csv(index=False).encode("utf-8"),
                file_name=f"{spec_cur['sheet'].lower()}_{tahun_use[0]}_{tahun_use[-1]}.csv",
                mime="text/csv",
                icon=":material/csv:",
            )

    # 3. Ringkasan 4 kartu pipeline
    with st.grid(4, gap="small"):
        st.metric("Layer 1: Data mentah", f"{len(raw_df):,} baris", border=True, height="stretch")
        st.metric("Baris disaring / audit", f"{len(audit_df):,} baris", border=True, height="stretch")
        st.metric("Layer 2: Data bersih", f"{len(clean_df):,} baris", border=True, height="stretch")
        st.metric("Layer 3: Sektor × Tahun", f"{len(sektor_df):,} baris", border=True, height="stretch")

    # 4. Tabel rekonsiliasi matematis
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

    # 5. Audit baris disaring & anomali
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
