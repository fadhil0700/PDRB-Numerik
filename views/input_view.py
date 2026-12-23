"""
Halaman Input Data, Sumber Eksternal & Kalkulator ADHB/ADHK.

Mengelola tiga alur pemasukan & perhitungan data PDRB:
1. `_render_tab_upload`: Unggah file CSV/Excel dengan analisis otomatis pra-impor,
   pengaturan pemetaan lanjutan, unduh template CSV, dan muat contoh data mentah.
2. `_render_tab_eksternal`: Tarik data otomatis dari World Bank Open Data API,
   BPS WebAPI resmi, atau tautan URL CSV/Excel publik.
3. `_render_tab_kalkulator`: Kalkulator mandiri interaktif ADHB & ADHK
   berdasarkan 5 metode standar BPS (Revaluasi, Ekstrapolasi, Deflasi, NTB, Biaya).
"""

from __future__ import annotations

import zipfile

import pandas as pd
import streamlit as st

from ui.state import (
    AppContext,
    aktifkan_snapshot,
    selesai_proses_dan_buka_sektor,
)
from utils.adhb_adhk_engine import (
    METODE_OPTIONS,
    bangun_indeks_dari_inflasi,
    hitung_kalkulator_mandiri,
)
from utils.external_fetcher import (
    _samarkan_api_key,
    ambil_data_bps_var,
    ambil_data_world_bank,
    bangun_ihi_otomatis_id,
    cari_variabel_bps,
    unduh_bytes_url_publik,
)
from utils.pdrb_engine import (
    SATUAN_KE_RUPIAH,
    analisis_otomatis_file,
    buat_data_simulasi_tanpa_adhb_adhk,
    buat_template_csv,
    deteksi_mapping_kolom,
    format_angka_id,
    proses_data_mentah,
)


def _render_tab_upload() -> None:
    """Sub-flow A: Unggah file CSV / Excel (analisis otomatis -> 1 klik masuk)."""
    col_up1, col_up2 = st.columns(2)
    with col_up1:
        file_utama = st.file_uploader(
            "Unggah file data utama (.csv atau .xlsx)",
            type=["csv", "xlsx"],
            key="uploader_utama",
        )
    with col_up2:
        file_kedua = st.file_uploader(
            "Opsional: file tabel ADHK terpisah (jika format lebar BPS terpisah)",
            type=["csv", "xlsx"],
            key="uploader_adhk_wide",
        )

    if file_utama is not None:
        try:
            hasil_pra = analisis_otomatis_file(
                file_utama.getvalue(),
                file_utama.name,
                file_kedua_bytes=file_kedua.getvalue() if file_kedua is not None else None,
                nama_file_kedua=file_kedua.name if file_kedua is not None else None,
            )
        except (UnicodeDecodeError, ImportError, OSError, ValueError, pd.errors.ParserError, zipfile.BadZipFile) as err:
            st.error(f"File tidak dapat dibaca: {err}")
            st.stop()

        if hasil_pra["valid"]:
            c_auto: pd.DataFrame = hasil_pra["clean_df"]
            a_auto: pd.DataFrame = hasil_pra["audit_df"]

            with st.container(border=True):
                st.markdown("**:material/fact_check: Hasil analisis otomatis pra-impor**")
                st.caption(
                    "Sistem sudah memeriksa struktur file, membersihkan angka/baris total, memetakan subsektor ke sektor, "
                    "dan menghitung ADHB/ADHK secara otomatis."
                )
                with st.grid(4, gap="small"):
                    st.metric("Format terdeteksi", hasil_pra["format_tabel"].split("(")[0].strip(), border=True, height="stretch")
                    st.metric(
                        "Periode & baris valid",
                        f"{hasil_pra['rentang_tahun']}",
                        delta=f"{len(c_auto):,} baris bersih ({len(a_auto)} disaring)",
                        delta_color="off",
                        border=True,
                        height="stretch",
                    )
                    st.metric(
                        "Cakupan kategori",
                        f"{c_auto['kode_sektor'].nunique()} sektor",
                        delta=f"{c_auto['subsektor'].nunique()} subsektor",
                        delta_color="off",
                        border=True,
                        height="stretch",
                    )
                    st.metric(
                        "Metode ADHB/ADHK",
                        hasil_pra["metode_label"].split("(")[0].strip(),
                        delta=f"Satuan: {hasil_pra['satuan_auto']}",
                        delta_color="off",
                        border=True,
                        height="stretch",
                    )

                for ct in hasil_pra["catatan_otomatis"]:
                    st.info(ct, icon=":material/info:")

                with st.expander("Lihat pratinjau hasil pembersihan & klasifikasi (10 baris pertama)", icon=":material/table_view:"):
                    st.dataframe(
                        c_auto[["tahun", "kode_sektor", "subsektor", "adhb", "adhk", "status_angka", "metode_hitung"]].head(10),
                        hide_index=True,
                        alt="Pratinjau 10 baris pertama data yang sudah dianalisis otomatis",
                    )

                if st.button(
                    f"Masukkan '{hasil_pra['judul_auto']}' ke sistem utama",
                    type="primary",
                    icon=":material/check_circle:",
                    key="btn_auto_commit",
                    width="stretch",
                ):
                    sid, _ = aktifkan_snapshot(
                        judul=hasil_pra["judul_auto"],
                        wilayah=hasil_pra["wilayah_auto"],
                        sumber_tipe="upload",
                        sumber_detail=f"File {file_utama.name} ({hasil_pra['metode_label']})",
                        satuan_input=hasil_pra["satuan_auto"],
                        tahun_dasar=2010,
                        raw_df=hasil_pra["raw_df"],
                        clean_df=c_auto,
                        audit_df=a_auto,
                        catatan=" | ".join(hasil_pra["catatan_otomatis"]),
                    )
                    selesai_proses_dan_buka_sektor(
                        f"Dataset '{hasil_pra['judul_auto']}' ({len(c_auto):,} baris bersih) berhasil masuk ke sistem utama (ID #{sid}). "
                        "Data sebelumnya tetap tersimpan dan bisa diganti kapan saja di pemilih dataset."
                    )
        else:
            st.warning(
                "Sistem belum bisa memetakan kolom file ini secara otomatis. "
                "Buka menu **Pengaturan lanjutan** di bawah untuk menyesuaikan pemetaan kolom.",
                icon=":material/warning:",
            )

        # Pengaturan lanjutan opsional (tertutup rapat bila analisis otomatis sudah berhasil)
        with st.expander(
            "Pengaturan lanjutan / ubah hasil deteksi otomatis (opsional)",
            expanded=not hasil_pra["valid"],
            icon=":material/tune:",
        ):
            raw_prepared = hasil_pra["raw_df"]
            auto_map = hasil_pra["mapping"]
            rekom_metode = hasil_pra["metode_auto"]

            c_m1, c_m2, c_m3 = st.columns(3)
            with c_m1:
                judul_baru = st.text_input("Judul dataset", value=hasil_pra["judul_auto"], key="up_judul")
                wilayah_baru = st.text_input("Nama wilayah", value=hasil_pra["wilayah_auto"], key="up_wilayah")
            with c_m2:
                sat_keys = list(SATUAN_KE_RUPIAH.keys())
                satuan_in_baru = st.selectbox(
                    "Satuan angka pada file asli",
                    options=sat_keys,
                    index=sat_keys.index(hasil_pra["satuan_auto"]) if hasil_pra["satuan_auto"] in sat_keys else 2,
                    key="up_satuan_in",
                )
                tahun_dasar_baru = int(
                    st.number_input("Tahun dasar ADHK", min_value=1990, max_value=2035, value=2010, step=1, key="up_td")
                )
            with c_m3:
                metode_keys = list(METODE_OPTIONS.keys())
                metode_pilih = st.selectbox(
                    "Metode perhitungan ADHB & ADHK",
                    options=metode_keys,
                    index=metode_keys.index(rekom_metode),
                    format_func=lambda k: METODE_OPTIONS[k]["label"],
                    key="up_metode_hitung",
                )
                format_num_up = st.selectbox(
                    "Format pemisah angka",
                    options=["Otomatis", "Indonesia (1.234,56)", "Internasional (1,234.56)"],
                    index=0,
                    key="up_fmt_num",
                )

            metode_adhk_prod = "revaluasi"
            rasio_ntb_def = 1.0
            indeks_asumsi_map: dict[int, float] = dict(hasil_pra["indeks_map"])

            if metode_pilih == "produksi_harga":
                cp1, cp2 = st.columns(2)
                metode_adhk_prod = cp1.segmented_control(
                    "Metode ADHK produksi",
                    options=["revaluasi", "ekstrapolasi", "deflasi"],
                    default="revaluasi",
                    required=True,
                    key="up_adhk_prod",
                )
                rasio_ntb_def = float(
                    cp2.number_input("Rasio NTB bawaan", min_value=0.05, max_value=1.0, value=1.0, step=0.05, key="up_rasio_ntb")
                )

            butuh_idx = (
                metode_pilih in ("deflasi_dari_adhb", "reflasi_dari_adhk", "ntb_output_biaya", "pendekatan_biaya")
                or (metode_pilih == "produksi_harga" and metode_adhk_prod == "deflasi")
            ) and auto_map.get("indeks_harga") is None

            if butuh_idx:
                inf_override = float(
                    st.number_input(
                        "Asumsi inflasi rata-rata per tahun (%)",
                        min_value=-10.0,
                        max_value=50.0,
                        value=3.0,
                        step=0.25,
                        key="up_inf_flat",
                    )
                )
                col_t_auto = auto_map.get("tahun")
                thn_unik = (
                    sorted(pd.to_numeric(raw_prepared[col_t_auto], errors="coerce").dropna().astype(int).unique().tolist())
                    if col_t_auto and col_t_auto in raw_prepared.columns
                    else [2021, 2022, 2023]
                )
                indeks_asumsi_map = bangun_indeks_dari_inflasi(
                    thn_unik,
                    {t: inf_override for t in range(min(thn_unik + [tahun_dasar_baru]), max(thn_unik + [tahun_dasar_baru]) + 1)},
                    tahun_dasar_baru,
                )

            opsi_kol = ["(Tidak ada)"] + list(raw_prepared.columns)
            active_map = dict(auto_map)
            kol_relevan = ["tahun", "kode_kategori", "subsektor", "adhb", "adhk", "indeks_harga", "penduduk", "status_angka"]
            if metode_pilih == "produksi_harga":
                kol_relevan += ["volume", "harga_berlaku", "harga_dasar", "konsumsi_antara", "rasio_ntb"]
            elif metode_pilih == "ntb_output_biaya":
                kol_relevan += ["output", "output_adhk", "konsumsi_antara", "konsumsi_antara_adhk", "rasio_ntb"]
            elif metode_pilih == "pendekatan_biaya":
                kol_relevan += ["belanja_pegawai", "surplus_usaha", "penyusutan", "pajak_neto"]

            cols_grid = st.columns(3)
            for idx_k, field in enumerate(kol_relevan):
                def_v = auto_map.get(field)
                def_i = opsi_kol.index(def_v) if def_v in opsi_kol else 0
                with cols_grid[idx_k % 3]:
                    pick = st.selectbox(f"Kolom `{field}`", opsi_kol, index=def_i, key=f"map_up_{field}")
                    active_map[field] = None if pick == "(Tidak ada)" else pick

            if st.button("Terapkan pengaturan lanjutan & masukkan ke sistem", icon=":material/save:", key="btn_proses_upload"):
                c_df, a_df = proses_data_mentah(
                    raw_prepared,
                    active_map,
                    metode_hitung=metode_pilih,
                    metode_adhk_produksi=metode_adhk_prod,
                    rasio_ntb_default=rasio_ntb_def,
                    indeks_harga_map=indeks_asumsi_map,
                    tahun_dasar=tahun_dasar_baru,
                    buang_baris_total=True,
                    format_angka=format_num_up,
                )
                if c_df.empty:
                    st.error("Tidak ada baris valid setelah pembersihan. Periksa pemetaan kolom.")
                else:
                    sid, _ = aktifkan_snapshot(
                        judul=judul_baru.strip() or hasil_pra["judul_auto"],
                        wilayah=wilayah_baru.strip() or hasil_pra["wilayah_auto"],
                        sumber_tipe="upload",
                        sumber_detail=f"File {file_utama.name} ({METODE_OPTIONS[metode_pilih]['label']})",
                        satuan_input=satuan_in_baru,
                        tahun_dasar=tahun_dasar_baru,
                        raw_df=raw_prepared,
                        clean_df=c_df,
                        audit_df=a_df,
                    )
                    selesai_proses_dan_buka_sektor(
                        f"Dataset '{judul_baru.strip()}' ({len(c_df):,} baris bersih) berhasil masuk ke sistem utama (ID #{sid})."
                    )

    with st.expander("Unduh template CSV atau uji contoh data mentah tanpa ADHB/ADHK", icon=":material/file_download:"):
        tc1, tc2, tc3, tc4 = st.columns(4)
        tc1.download_button(
            "Template rapi (Long)",
            data=buat_template_csv("long_lengkap").to_csv(index=False).encode("utf-8"),
            file_name="template_pdrb_long.csv",
            mime="text/csv",
            width="stretch",
        )
        tc2.download_button(
            "Template ala BPS (Wide)",
            data=buat_template_csv("wide_bps").to_csv(index=False).encode("utf-8"),
            file_name="template_pdrb_wide_bps.csv",
            mime="text/csv",
            width="stretch",
        )
        tc3.download_button(
            "Template Volume × Harga",
            data=buat_template_csv("raw_produksi_harga").to_csv(index=False).encode("utf-8"),
            file_name="template_mentah_volume_harga.csv",
            mime="text/csv",
            width="stretch",
        )
        tc4.download_button(
            "Template ADHB + Indeks",
            data=buat_template_csv("raw_hanya_adhb").to_csv(index=False).encode("utf-8"),
            file_name="template_adhb_deflasi.csv",
            mime="text/csv",
            width="stretch",
        )
        if st.button(
            "Muat contoh data mentah tanpa ADHB/ADHK (Volume × Harga × Harga Dasar)",
            icon=":material/science:",
            key="btn_load_demo_no_adhb",
        ):
            demo_raw = buat_data_simulasi_tanpa_adhb_adhk()
            demo_map = deteksi_mapping_kolom(list(demo_raw.columns))
            c_df, a_df = proses_data_mentah(
                demo_raw,
                demo_map,
                metode_hitung="produksi_harga",
                metode_adhk_produksi="revaluasi",
            )
            sid, _ = aktifkan_snapshot(
                judul="Uji hitung otomatis ADHB/ADHK (Volume × Harga)",
                wilayah="Simulasi Produksi–Revaluasi",
                sumber_tipe="simulasi_subsektor",
                sumber_detail="Data mentah Volume × Harga tanpa kolom ADHB/ADHK",
                satuan_input="Rupiah",
                tahun_dasar=2010,
                raw_df=demo_raw,
                clean_df=c_df,
                audit_df=a_df,
            )
            selesai_proses_dan_buka_sektor(
                f"Contoh data tanpa ADHB/ADHK berhasil dihitung otomatis & masuk ke sistem (ID #{sid})."
            )


def _render_tab_eksternal() -> None:
    """Sub-flow B: Ambil data otomatis dari luar (API resmi / URL publik)."""
    sumber_luar = st.segmented_control(
        "Pilih sumber data eksternal",
        options=["World Bank Open Data (Tanpa API Key)", "BPS WebAPI Resmi", "Tautan URL CSV / Excel"],
        default="World Bank Open Data (Tanpa API Key)",
        required=True,
        key="ext_source_seg",
    )

    if sumber_luar == "World Bank Open Data (Tanpa API Key)":
        st.caption(
            "Menarik data PDB sektoral resmi Indonesia (atau negara lain) langsung dari World Bank Open Data API "
            "secara gratis tanpa API key (dalam Juta USD, harga berlaku & konstan 2015)."
        )
        cw1, cw2, cw3 = st.columns(3)
        wb_country = cw1.text_input("Kode negara ISO-3", value="IDN", key="wb_country")
        wb_start = int(cw2.number_input("Tahun mulai", min_value=2000, max_value=2025, value=2019, key="wb_start"))
        wb_end = int(cw3.number_input("Tahun akhir", min_value=2000, max_value=2026, value=2024, key="wb_end"))

        if st.button("Ambil data World Bank & simpan ke riwayat", type="primary", icon=":material/cloud_download:", key="btn_wb_fetch"):
            with st.spinner("Mengambil data dari World Bank Open Data API…"):
                try:
                    wb_raw, wb_meta = ambil_data_world_bank(wb_country.strip().upper(), wb_start, wb_end)
                    wb_map = deteksi_mapping_kolom(list(wb_raw.columns))
                    c_df, a_df = proses_data_mentah(wb_raw, wb_map, metode_hitung="direct")
                    sid, _ = aktifkan_snapshot(
                        judul=f"World Bank {wb_country.upper()} ({wb_start}–{wb_end})",
                        wilayah=wb_meta["wilayah"],
                        sumber_tipe="eksternal_wb",
                        sumber_detail=wb_meta["sumber_detail"],
                        satuan_input=wb_meta["satuan_input"],
                        tahun_dasar=wb_meta["tahun_dasar"],
                        raw_df=wb_raw,
                        clean_df=c_df,
                        audit_df=a_df,
                        catatan=wb_meta["catatan_mata_uang"],
                    )
                    selesai_proses_dan_buka_sektor(
                        f"Data World Bank berhasil ditarik & disimpan ke Riwayat #{sid}!"
                    )
                except Exception as err:
                    st.error(f"Gagal mengambil data World Bank: {err}")

    elif sumber_luar == "BPS WebAPI Resmi":
        st.caption(
            "Terhubung ke BPS WebAPI resmi (`webapi.bps.go.id`). Masukkan API Key gratis dari "
            "portal pengembang BPS (atau simpan di `.streamlit/secrets.toml` sebagai `BPS_API_KEY`)."
        )
        default_bps_key = ""
        try:
            default_bps_key = str(st.secrets.get("BPS_API_KEY", ""))
        except Exception:
            default_bps_key = ""

        cb1, cb2, cb3 = st.columns(3)
        bps_key = cb1.text_input("BPS WebAPI Key", value=default_bps_key, type="password", key="bps_api_key")
        bps_domain = cb2.text_input(
            "Kode domain BPS",
            value="3214",
            help="Contoh: 0000 (Nasional), 3200 (Jawa Barat), 3214 (Kab. Purwakarta).",
            key="bps_domain",
        )
        bps_kw = cb3.text_input("Kata kunci tabel", value="PDRB", key="bps_kw")

        if st.button("Cari tabel di BPS WebAPI", icon=":material/search:", key="btn_bps_search"):
            with st.spinner("Mencari variabel di BPS WebAPI…"):
                try:
                    res_df = cari_variabel_bps(bps_key, bps_domain, bps_kw)
                    st.session_state["bps_search_results"] = res_df
                except Exception as err:
                    st.error(f"Pencarian BPS WebAPI gagal: {_samarkan_api_key(str(err), bps_key)}")

        res_bps = st.session_state.get("bps_search_results")
        if isinstance(res_bps, pd.DataFrame) and res_bps.empty:
            st.info(
                "Tidak ditemukan tabel yang cocok di BPS WebAPI untuk kata kunci dan domain tersebut. "
                "Coba kata kunci lain (mis. `Produk Domestik` atau `Lapangan Usaha`) atau periksa kode domain BPS.",
                icon=":material/info:",
            )
        elif isinstance(res_bps, pd.DataFrame) and not res_bps.empty:
            # Tampilkan hanya kolom informatif (sembunyikan kolom kosong / None)
            cols_bps_show = ["var_id", "title", "unit"]
            for opt_col in ("subj", "last_update"):
                if opt_col in res_bps.columns and res_bps[opt_col].notna().any():
                    non_empty = res_bps[opt_col].astype(str).str.strip().replace({"None": "", "nan": ""})
                    if (non_empty != "").any():
                        cols_bps_show.append(opt_col)
            st.dataframe(
                res_bps[cols_bps_show],
                hide_index=True,
                alt="Daftar variabel hasil pencarian BPS WebAPI",
                column_config={
                    "var_id": st.column_config.TextColumn("ID"),
                    "title": st.column_config.TextColumn("Judul tabel BPS"),
                    "unit": st.column_config.TextColumn("Satuan"),
                    "subj": st.column_config.TextColumn("Subjek"),
                    "last_update": st.column_config.TextColumn("Pembaruan"),
                },
            )
            bps_label_map = {
                r["var_id"]: f"{r['var_id']} — {r['title']} ({r['unit'] or 'Satuan standar'})"
                for _, r in res_bps.iterrows()
            }
            var_pick = st.selectbox(
                "Pilih tabel BPS untuk ditarik & dianalisis otomatis",
                options=res_bps["var_id"].tolist(),
                format_func=lambda vid: bps_label_map.get(vid, str(vid)),
                key="bps_var_pick",
            )
            unit_row = res_bps.loc[res_bps["var_id"] == var_pick, "unit"]
            unit_sel = str(unit_row.iloc[0] or "") if not unit_row.empty else ""
            unit_low = unit_sel.lower()
            if any(k in unit_low for k in ("persen", "%", "unit")) and "rupiah" not in unit_low and "rp" not in unit_low:
                st.warning(
                    f"Catatan: tabel ini bersatuan **{unit_sel}** (bukan Rupiah PDRB nominal). "
                    "Anda tetap dapat menariknya, namun untuk analisis PDRB lengkap disarankan memilih tabel bersatuan Juta/Miliar/Triliun Rupiah.",
                    icon=":material/warning:",
                )
            st.caption(
                "Sistem akan menganalisis struktur tabel secara otomatis (deteksi ADHB/ADHK, satuan asli, "
                "filter agregat tahunan, serta kurva IHI referensi Indonesia bila salah satu seri belum tersedia)."
            )
            if st.button("Tarik variabel BPS & analisis otomatis", type="primary", icon=":material/cloud_download:", key="btn_bps_pull"):
                with st.spinner("Mengunduh & menganalisis data dari BPS WebAPI…"):
                    try:
                        b_raw, b_meta = ambil_data_bps_var(bps_key, bps_domain, str(var_pick))
                        metode_bps = b_meta.get("metode_rekom", "deflasi_dari_adhb")
                        thn_b = sorted(pd.to_numeric(b_raw["tahun"], errors="coerce").dropna().astype(int).unique().tolist())
                        idx_b = {} if metode_bps == "direct" else bangun_ihi_otomatis_id(thn_b, 2010)
                        b_map = deteksi_mapping_kolom(list(b_raw.columns))
                        c_df, a_df = proses_data_mentah(
                            b_raw,
                            b_map,
                            metode_hitung=metode_bps,
                            indeks_harga_map=idx_b,
                            tahun_dasar=2010,
                        )
                        if c_df.empty:
                            st.error("Data BPS berhasil ditarik tetapi tidak ada baris numerik yang lolos pembersihan.")
                        else:
                            judul_bps = b_meta.get("judul_var") or f"BPS WebAPI Domain {bps_domain} (var {var_pick})"
                            sid, _ = aktifkan_snapshot(
                                judul=judul_bps,
                                wilayah=b_meta["wilayah"],
                                sumber_tipe="eksternal_bps",
                                sumber_detail=b_meta["sumber_detail"],
                                satuan_input=b_meta["satuan_input"],
                                tahun_dasar=2010,
                                raw_df=b_raw,
                                clean_df=c_df,
                                audit_df=a_df,
                                catatan=b_meta.get("catatan_auto", ""),
                            )
                            selesai_proses_dan_buka_sektor(
                                f"Data BPS '{judul_bps}' ({len(c_df):,} baris bersih) berhasil dianalisis & masuk ke sistem (ID #{sid})."
                            )
                    except Exception as err:
                        st.error(f"Gagal menarik variabel BPS: {_samarkan_api_key(str(err), bps_key)}")

    else:  # URL Publik CSV / Excel
        st.caption("Tempel tautan langsung ke file CSV atau Excel (.xlsx) publik (mis. portal Satu Data atau GitHub Raw).")
        with st.container(horizontal=True, vertical_alignment="bottom"):
            url_in = st.text_input("Tautan URL CSV / Excel", placeholder="https://contoh.go.id/data_pdrb.csv", key="ext_url_in")
            if st.button("Unduh & analisis otomatis", icon=":material/cloud_download:", key="btn_url_fetch"):
                with st.spinner("Mengunduh & menganalisis berkas dari URL…"):
                    try:
                        raw_bytes, fname, clean_u = unduh_bytes_url_publik(url_in)
                        hasil_pra_url = analisis_otomatis_file(raw_bytes, fname)
                        st.session_state["remote_pra"] = hasil_pra_url
                        st.session_state["remote_url_loaded"] = clean_u
                        st.session_state["remote_filename"] = fname
                    except Exception as err:
                        st.error(f"Gagal mengunduh atau menganalisis URL: {err}")

        hasil_pra_url = st.session_state.get("remote_pra")
        if isinstance(hasil_pra_url, dict):
            if hasil_pra_url.get("valid"):
                c_url: pd.DataFrame = hasil_pra_url["clean_df"]
                a_url: pd.DataFrame = hasil_pra_url["audit_df"]
                with st.container(border=True):
                    st.markdown("**:material/fact_check: Hasil analisis otomatis URL publik**")
                    with st.grid(4, gap="small"):
                        st.metric("Format terdeteksi", hasil_pra_url["format_tabel"].split("(")[0].strip(), border=True, height="stretch")
                        st.metric(
                            "Periode & baris valid",
                            f"{hasil_pra_url['rentang_tahun']}",
                            delta=f"{len(c_url):,} baris bersih ({len(a_url)} disaring)",
                            delta_color="off",
                            border=True,
                            height="stretch",
                        )
                        st.metric(
                            "Cakupan kategori",
                            f"{c_url['kode_sektor'].nunique()} sektor",
                            delta=f"{c_url['subsektor'].nunique()} subsektor",
                            delta_color="off",
                            border=True,
                            height="stretch",
                        )
                        st.metric(
                            "Metode ADHB/ADHK",
                            hasil_pra_url["metode_label"].split("(")[0].strip(),
                            delta=f"Satuan: {hasil_pra_url['satuan_auto']}",
                            delta_color="off",
                            border=True,
                            height="stretch",
                        )

                    for ct in hasil_pra_url.get("catatan_otomatis", []):
                        st.info(ct, icon=":material/info:")

                    with st.expander("Lihat pratinjau hasil pembersihan (10 baris pertama)", icon=":material/table_view:"):
                        st.dataframe(
                            c_url[["tahun", "kode_sektor", "subsektor", "adhb", "adhk", "status_angka", "metode_hitung"]].head(10),
                            hide_index=True,
                            alt="Pratinjau 10 baris pertama data yang diunduh dari URL publik",
                        )

                    if st.button(
                        f"Masukkan '{hasil_pra_url['judul_auto']}' ke sistem utama",
                        type="primary",
                        icon=":material/check_circle:",
                        key="btn_url_save",
                        width="stretch",
                    ):
                        sid, _ = aktifkan_snapshot(
                            judul=hasil_pra_url["judul_auto"] or "Import URL Publik",
                            wilayah=hasil_pra_url["wilayah_auto"] or "Data Eksternal (URL)",
                            sumber_tipe="eksternal_url",
                            sumber_detail=st.session_state.get("remote_url_loaded", ""),
                            satuan_input=hasil_pra_url["satuan_auto"],
                            tahun_dasar=2010,
                            raw_df=hasil_pra_url["raw_df"],
                            clean_df=c_url,
                            audit_df=a_url,
                            catatan=" | ".join(hasil_pra_url.get("catatan_otomatis", [])),
                        )
                        selesai_proses_dan_buka_sektor(
                            f"Data dari URL '{hasil_pra_url['judul_auto']}' ({len(c_url):,} baris bersih) berhasil masuk ke sistem (ID #{sid})."
                        )
            else:
                st.warning(
                    "Data dari URL belum dapat dipetakan secara otomatis. "
                    "Pastikan berkas memiliki kolom tahun, subsektor/lapangan usaha, dan nilai numerik, atau unduh berkas lalu unggah lewat tab **Unggah file CSV / Excel**.",
                    icon=":material/warning:",
                )


def _render_tab_kalkulator(ctx: AppContext) -> None:
    """Sub-flow D: Kalkulator mandiri ADHB & ADHK interaktif."""
    desimal = ctx.desimal

    st.caption(
        "Gunakan kalkulator ini untuk menghitung nilai ADHB dan ADHK suatu subsektor secara cepat "
        "berdasarkan 5 metode standar BPS (BAB II), lengkap dengan langkah perhitungannya."
    )
    kalk_metode = st.segmented_control(
        "Metode perhitungan",
        options=["revaluasi", "ekstrapolasi", "deflasi", "ntb", "biaya"],
        format_func=lambda x: {
            "revaluasi": "Revaluasi (Q × P)",
            "ekstrapolasi": "Ekstrapolasi (Indeks Q)",
            "deflasi": "Deflasi (ADHB / Indeks)",
            "ntb": "Output − Biaya Antara",
            "biaya": "Pendekatan Biaya",
        }[x],
        default="revaluasi",
        required=True,
        key="kalk_metode_seg",
    )

    params_k: dict[str, float] = {}
    with st.container(border=True):
        ck1, ck2 = st.columns(2)
        if kalk_metode == "revaluasi":
            params_k["volume"] = float(ck1.number_input("Volume produksi tahun berjalan (Q_t)", min_value=0.0, value=100_000.0, step=1000.0, key="kalk_rev_vol"))
            params_k["harga_berlaku"] = float(ck1.number_input("Harga per unit tahun berjalan (P_t)", min_value=0.0, value=6_500.0, step=100.0, key="kalk_rev_pt"))
            params_k["harga_dasar"] = float(ck2.number_input("Harga per unit tahun dasar (P_0)", min_value=0.0, value=4_200.0, step=100.0, key="kalk_rev_p0"))
            params_k["rasio_ntb"] = float(ck2.slider("Rasio Nilai Tambah Bruto (NTB)", min_value=0.05, max_value=1.0, value=0.70, step=0.01, key="kalk_rev_rntb"))
        elif kalk_metode == "ekstrapolasi":
            params_k["adhk_basis"] = float(ck1.number_input("Nilai ADHK tahun dasar (ADHK_0)", min_value=0.0, value=5_000_000.0, step=100_000.0, key="kalk_eks_adhk0"))
            params_k["indeks_produksi"] = float(ck1.number_input("Indeks produksi tahun berjalan (TD=100)", min_value=0.0, value=124.5, step=0.5, key="kalk_eks_iq"))
            params_k["indeks_harga"] = float(ck2.number_input("Indeks harga / IHI tahun berjalan (TD=100)", min_value=1.0, value=155.0, step=0.5, key="kalk_eks_ih"))
        elif kalk_metode == "deflasi":
            params_k["adhb"] = float(ck1.number_input("Nilai nominal / ADHB tahun berjalan", min_value=0.0, value=8_500_000.0, step=100_000.0, key="kalk_def_adhb"))
            params_k["indeks_harga"] = float(ck2.number_input("Indeks harga deflator (IHK/IHP/IHPB, TD=100)", min_value=1.0, value=152.0, step=0.5, key="kalk_def_ih"))
        elif kalk_metode == "ntb":
            params_k["output_adhb"] = float(ck1.number_input("Output berlaku (ADHB)", min_value=0.0, value=12_000_000.0, step=100_000.0, key="kalk_ntb_out"))
            params_k["konsumsi_antara_adhb"] = float(ck1.number_input("Konsumsi / biaya antara berlaku", min_value=0.0, value=4_500_000.0, step=100_000.0, key="kalk_ntb_ka"))
            params_k["indeks_harga"] = float(ck2.number_input("Indeks harga deflator (TD=100)", min_value=1.0, value=150.0, step=0.5, key="kalk_ntb_ih"))
            params_k["pakai_ka_konstan"] = 0.0
        else:
            params_k["belanja_pegawai"] = float(ck1.number_input("Belanja pegawai / upah & gaji", min_value=0.0, value=650_000.0, step=10_000.0, key="kalk_bia_peg"))
            params_k["surplus_usaha"] = float(ck1.number_input("Surplus usaha / laba", min_value=0.0, value=180_000.0, step=10_000.0, key="kalk_bia_sur"))
            params_k["penyusutan"] = float(ck2.number_input("Penyusutan", min_value=0.0, value=75_000.0, step=5_000.0, key="kalk_bia_pen"))
            params_k["pajak_neto"] = float(ck2.number_input("Pajak tak langsung neto", min_value=0.0, value=25_000.0, step=5_000.0, key="kalk_bia_paj"))
            params_k["indeks_harga"] = float(ck2.number_input("Indeks harga deflator (TD=100)", min_value=1.0, value=160.0, step=0.5, key="kalk_bia_ih"))

    res_k = hitung_kalkulator_mandiri(metode=kalk_metode, params=params_k)
    with st.grid(3, gap="small"):
        st.metric("Hasil ADHB", format_angka_id(res_k["adhb"], desimal), border=True, height="stretch")
        st.metric("Hasil ADHK", format_angka_id(res_k["adhk"], desimal), border=True, height="stretch")
        st.metric("Indeks Harga Implisit (IHI)", format_angka_id(res_k["ihi"], 2), border=True, height="stretch")

    with st.container(border=True):
        st.markdown("**Langkah perhitungan**")
        for ln in res_k["langkah"]:
            st.markdown(f"- {ln}")
        st.caption(res_k["catatan"])


def render_input(ctx: AppContext) -> None:
    """Merender halaman Input data, sumber eksternal & kalkulator ADHB/ADHK."""
    st.title("Input data, sumber eksternal & kalkulator ADHB/ADHK", icon=":material/upload_file:", anchor=False)
    st.caption(
        "File yang Anda unggah akan dianalisis otomatis terlebih dahulu (deteksi format, pembersihan, klasifikasi subsektor, "
        "dan kalkulasi ADHB/ADHK bila belum ada) sebelum masuk ke sistem utama. Data lama tetap tersimpan."
    )

    mode_input = st.segmented_control(
        "Pilih cara memasukkan data",
        options=[
            "Unggah file CSV / Excel",
            "Cari data dari luar",
            "Kalkulator mandiri ADHB/ADHK",
        ],
        default="Unggah file CSV / Excel",
        required=True,
        key="input_mode_seg",
        label_visibility="collapsed",
    )

    if mode_input == "Unggah file CSV / Excel":
        _render_tab_upload()
    elif mode_input == "Cari data dari luar":
        _render_tab_eksternal()
    else:
        _render_tab_kalkulator(ctx)

    # Panel khusus kelola & hapus dataset yang sudah ditambahkan
    from utils.history_store import daftar_riwayat, hapus_riwayat

    hist_all = daftar_riwayat()
    if not hist_all.empty:
        st.space("small")
        with st.container(border=True):
            st.markdown("**:material/folder_delete: Dataset tersimpan & hapus dataset**")
            st.caption(
                f"Total {len(hist_all)} dataset tersimpan di riwayat lokal. "
                "Anda dapat menghapus dataset yang sudah ditambahkan (minimal 1 dataset harus tetap tersisa)."
            )
            cur_id = ctx.snap.get("history_id")
            can_delete = len(hist_all) > 1
            for _, row in hist_all.iterrows():
                rid = int(row["id"])
                is_active = rid == cur_id
                with st.container(horizontal=True, vertical_alignment="center"):
                    badge = " :green-badge[Aktif]" if is_active else ""
                    st.markdown(
                        f"**#{rid} · {row['judul']}**{badge}  \n"
                        f"<span style='font-size:0.82rem;opacity:0.75'>"
                        f"{row['wilayah']} · {row['rentang_tahun']} · {row['satuan_input']} · Disimpan {row['waktu_simpan']}"
                        f"</span>",
                        unsafe_allow_html=True,
                    )
                    if st.button(
                        "Hapus",
                        icon=":material/delete:",
                        disabled=not can_delete,
                        help="Minimal 1 dataset harus tersisa." if not can_delete else f"Hapus dataset #{rid}",
                        key=f"input_del_ds_{rid}",
                    ):
                        hapus_riwayat(rid)
                        if is_active:
                            st.session_state["active_snapshot"] = None
                        st.session_state["_flash_success"] = f"Dataset #{rid} ({row['judul']}) berhasil dihapus."
                        st.rerun()
