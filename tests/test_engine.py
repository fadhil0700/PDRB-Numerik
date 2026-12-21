"""Unit test menyeluruh untuk mesin PDRB berjenjang, kalkulator ADHB/ADHK, narasi, riwayat SQLite, dan export."""

from __future__ import annotations

import io
import tempfile
from pathlib import Path

import openpyxl
import pandas as pd

from utils.adhb_adhk_engine import (
    bangun_indeks_dari_inflasi,
    hitung_adhb_adhk_baris,
    hitung_kalkulator_mandiri,
)
from utils.export_excel import buat_excel_laporan_lengkap
from utils.history_store import daftar_riwayat, hapus_riwayat, muat_riwayat, simpan_riwayat, ubah_judul_riwayat
from utils.kbli_catalog import klasifikasi_dua_level
from utils.narrative_engine import buat_penjelasan_lengkap, deteksi_semua_anomali
from utils.pdrb_engine import (
    buat_data_simulasi_subsektor,
    buat_data_simulasi_tanpa_adhb_adhk,
    deteksi_mapping_kolom,
    format_nilai_skala,
    gabung_tabel_wide_adhb_adhk,
    hitung_metrik_berjenjang,
    parse_angka_dan_status,
    proses_data_mentah,
)


def test_klasifikasi_dua_level() -> None:
    m1 = klasifikasi_dua_level("", "Industri Makanan dan Minuman")
    assert m1["kode_sektor"] == "C" and m1["kode_sub"] == "2.3.2"

    m2 = klasifikasi_dua_level("", "Tanaman Pangan (Padi & Jagung)")
    assert m2["kode_sektor"] == "A" and m2["kode_sub"] == "2.1.1.1"

    m3 = klasifikasi_dua_level("M-N", "Jasa Akuntansi dan Perpajakan")
    assert m3["kode_sektor"] == "M,N" and m3["kode_sub"] == "2.13.1"

    m4 = klasifikasi_dua_level("R,S,T,U", "Jasa Lainnya")
    assert m4["kode_sektor"] == "R,S,T,U"


def test_parsing_dan_wide_unpivot() -> None:
    v1, s1 = parse_angka_dan_status("4.582.189,40**")
    assert abs(v1 - 4582189.40) < 1e-6 and s1 == "Sangat Sementara"

    v2, s2 = parse_angka_dan_status("1,234,567.89*")
    assert abs(v2 - 1234567.89) < 1e-6 and s2 == "Sementara"

    wide_b = pd.DataFrame([{"Kategori": "A", "Lapangan Usaha": "Tanaman Pangan", "2022*": "1.000,00", "2023**": "1.100,00"}])
    wide_k = pd.DataFrame([{"Kategori": "A", "Lapangan Usaha": "Tanaman Pangan", "2022*": "800,00", "2023**": "850,00"}])
    merged = gabung_tabel_wide_adhb_adhk(wide_b, wide_k)
    assert len(merged) == 2
    assert set(merged["tahun"].tolist()) == {2022, 2023}


def test_derivasi_adhb_adhk_semua_metode() -> None:
    # 1. Deflasi dari ADHB
    b, k, lbl = hitung_adhb_adhk_baris(metode="deflasi_dari_adhb", adhb_raw=1500.0, indeks_harga=150.0)
    assert b == 1500.0 and abs(k - 1000.0) < 1e-6 and "Deflasi" in lbl

    # 2. Reflasi dari ADHK
    b, k, lbl = hitung_adhb_adhk_baris(metode="reflasi_dari_adhk", adhk_raw=1000.0, indeks_harga=160.0)
    assert abs(b - 1600.0) < 1e-6 and k == 1000.0 and "Reflasi" in lbl

    # 3. Produksi + Revaluasi
    b, k, lbl = hitung_adhb_adhk_baris(
        metode="produksi_harga",
        volume=100.0,
        harga_berlaku=600.0,
        harga_dasar=400.0,
        rasio_ntb=0.5,
        metode_adhk_produksi="revaluasi",
    )
    assert abs(b - 30000.0) < 1e-6 and abs(k - 20000.0) < 1e-6 and "Revaluasi" in lbl

    # 4. NTB (Output - KA) + Deflasi
    b, k, _ = hitung_adhb_adhk_baris(
        metode="ntb_output_biaya",
        output_val=1000.0,
        konsumsi_antara=400.0,
        indeks_harga=120.0,
    )
    assert abs(b - 600.0) < 1e-6 and abs(k - 500.0) < 1e-6

    # 5. Pendekatan biaya
    b, k, _ = hitung_adhb_adhk_baris(
        metode="pendekatan_biaya",
        belanja_pegawai=500.0,
        surplus_usaha=200.0,
        penyusutan=100.0,
        pajak_neto=0.0,
        indeks_harga=160.0,
    )
    assert abs(b - 800.0) < 1e-6 and abs(k - 500.0) < 1e-6

    # 6. Bangun indeks dari inflasi (maju & mundur)
    idx_map = bangun_indeks_dari_inflasi([2019, 2020, 2021], {2020: 10.0, 2021: 10.0}, tahun_dasar=2020)
    assert abs(idx_map[2020] - 100.0) < 1e-4
    assert abs(idx_map[2021] - 110.0) < 1e-4
    assert abs(idx_map[2019] - (100.0 / 1.1)) < 1e-2

    # 7. Kalkulator mandiri
    rk = hitung_kalkulator_mandiri(metode="deflasi", params={"adhb": 1500.0, "indeks_harga": 150.0})
    assert abs(rk["adhk"] - 1000.0) < 1e-6 and abs(rk["ihi"] - 150.0) < 1e-6


def test_pipeline_berjenjang_dan_rekonsiliasi() -> None:
    raw = buat_data_simulasi_subsektor(sertakan_kotoran=True)
    mapping = deteksi_mapping_kolom(list(raw.columns))
    clean, audit = proses_data_mentah(raw, mapping, metode_hitung="direct")
    assert not clean.empty
    assert len(audit) >= 2  # TOTAL PDRB + Catatan tersaring

    res = hitung_metrik_berjenjang(clean)
    assert res["audit_math"]["has_multi_subsektor"] is True
    for t, chk in res["audit_math"]["per_tahun"].items():
        assert chk["pangsa_ok"], f"Pangsa tahun {t} tidak 100%"
        assert chk["sog_ok"], f"SoG tahun {t} selisih"
        assert chk["rollup_ok"], f"Rollup subsektor->sektor tahun {t} selisih"

    # Cek format pembulatan skala
    assert "Triliun" in format_nilai_skala(47_918_050.39, "Juta Rp", "Triliun Rp", desimal=2)
    assert "Miliar" in format_nilai_skala(47_918_050.39, "Juta Rp", "Miliar Rp", desimal=2)

    # Cek data mentah tanpa ADHB/ADHK
    raw_no = buat_data_simulasi_tanpa_adhb_adhk()
    map_no = deteksi_mapping_kolom(list(raw_no.columns))
    clean_no, _ = proses_data_mentah(raw_no, map_no, metode_hitung="produksi_harga", metode_adhk_produksi="revaluasi")
    assert len(clean_no) == len(raw_no)
    assert (clean_no["adhb"] > clean_no["adhk"]).all()

    # Cek narasi & anomali
    sek_c = res["sektor_df"][res["sektor_df"]["kode_sektor"] == "C"]
    paket = buat_penjelasan_lengkap(
        sek_c,
        res["total_df"],
        kode_sektor="C",
        nama_entitas="Industri Pengolahan",
        tahun_fokus=2025,
        satuan_input="Juta Rp",
        satuan_tampilan="Triliun Rp",
        desimal=2,
    )
    assert len(paket["perhitungan"]) >= 4
    assert len(paket["fenomena"]) >= 2

    # Cek export Excel
    anom_df = deteksi_semua_anomali(res["sektor_df"], res["sub_df"], res["total_df"], 2025)
    xl_bytes = buat_excel_laporan_lengkap(
        wilayah="Uji",
        satuan_input="Juta Rp",
        satuan_tampilan="Miliar Rp",
        tahun_dasar=2010,
        desimal=2,
        total_df=res["total_df"],
        sektor_df=res["sektor_df"],
        sub_df=res["sub_df"],
        makro_df=res["makro_df"],
        anomali_df=anom_df,
        clean_df=clean,
        raw_df=raw,
        audit_df=audit,
    )
    wb = openpyxl.load_workbook(io.BytesIO(xl_bytes))
    assert "Per_Subsektor" in wb.sheetnames and "Per_Sektor" in wb.sheetnames


def test_riwayat_persisten_sqlite() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        db_file = Path(tmp) / "test_hist.db"
        raw1 = buat_data_simulasi_subsektor(sertakan_kotoran=False)
        map1 = deteksi_mapping_kolom(list(raw1.columns))
        c1, a1 = proses_data_mentah(raw1, map1)
        res1 = hitung_metrik_berjenjang(c1)

        id1, new1 = simpan_riwayat(
            judul="Run Pertama",
            wilayah="Wilayah A",
            sumber_tipe="upload",
            sumber_detail="a.csv",
            satuan_input="Juta Rp",
            tahun_dasar=2010,
            raw_df=raw1,
            clean_df=c1,
            audit_df=a1,
            total_df=res1["total_df"],
            db_path=db_file,
        )
        assert new1 is True

        # Dedup bila data persis sama
        id1_dup, new_dup = simpan_riwayat(
            judul="Run Pertama",
            wilayah="Wilayah A",
            sumber_tipe="upload",
            sumber_detail="a.csv",
            satuan_input="Juta Rp",
            tahun_dasar=2010,
            raw_df=raw1,
            clean_df=c1,
            audit_df=a1,
            total_df=res1["total_df"],
            db_path=db_file,
        )
        assert id1_dup == id1 and new_dup is False

        # Simpan run kedua — run pertama TIDAK hilang
        raw2 = buat_data_simulasi_tanpa_adhb_adhk()
        map2 = deteksi_mapping_kolom(list(raw2.columns))
        c2, a2 = proses_data_mentah(raw2, map2, metode_hitung="produksi_harga")
        res2 = hitung_metrik_berjenjang(c2)
        id2, new2 = simpan_riwayat(
            judul="Run Kedua",
            wilayah="Wilayah B",
            sumber_tipe="manual",
            sumber_detail="manual",
            satuan_input="Rupiah",
            tahun_dasar=2010,
            raw_df=raw2,
            clean_df=c2,
            audit_df=a2,
            total_df=res2["total_df"],
            db_path=db_file,
        )
        assert new2 is True and id2 != id1

        lst = daftar_riwayat(db_path=db_file)
        assert len(lst) == 2

        loaded1 = muat_riwayat(id1, db_path=db_file)
        assert loaded1 is not None and loaded1["meta"]["judul"] == "Run Pertama"
        assert len(loaded1["clean_df"]) == len(c1)

        ubah_judul_riwayat(id1, "Run Pertama Diedit", "catatan ok", db_path=db_file)
        loaded1_b = muat_riwayat(id1, db_path=db_file)
        assert loaded1_b is not None and loaded1_b["meta"]["judul"] == "Run Pertama Diedit"

        hapus_riwayat(id2, db_path=db_file)
        assert len(daftar_riwayat(db_path=db_file)) == 1


if __name__ == "__main__":
    test_klasifikasi_dua_level()
    test_parsing_dan_wide_unpivot()
    test_derivasi_adhb_adhk_semua_metode()
    test_pipeline_berjenjang_dan_rekonsiliasi()
    test_riwayat_persisten_sqlite()
    print("ALL 5 TEST SUITES PASSED!")
