"""
Mesin Utama Pengolahan Data PDRB Berjenjang (Layer 0 -> Layer 1 -> Layer 2 -> Layer 3):
- Mendukung format Panjang (Long/Tidy) MAUPUN format Lebar (Wide ala Tabel BPS: tahun sebagai kolom).
- Pembersihan angka fleksibel (Indonesia / Internasional), ekstraksi status (* / **),
  penyaringan baris TOTAL / SUBTOTAL / catatan kaki + Audit Log.
- Kalkulasi otomatis ADHB & ADHK bila data mentah belum memuatnya (lewat adhb_adhk_engine).
- Klasifikasi 2 level (Subsektor via keyword/kode -> Sektor induk A s.d. R,S,T,U).
- Konversi & pembulatan satuan mudah dibaca (Rupiah / Ribu / Juta / Miliar / Triliun / Otomatis).
- Kalkulasi berjenjang bottom-up: Subsektor DULU -> gabung jadi Sektor -> Makro Tahunan.
- Pengecekan rekonsiliasi matematis lengkap.
"""

from __future__ import annotations

import io
import re
from typing import Any

import numpy as np
import pandas as pd

from utils.adhb_adhk_engine import (
    METODE_OPTIONS,
    bangun_indeks_dari_inflasi,
    deteksi_rekomendasi_metode,
    hitung_adhb_adhk_baris,
)
from utils.kbli_catalog import (
    SEKTOR_BY_KODE,
    SEKTOR_MASTER,
    SUBSEKTOR_BY_KODE,
    klasifikasi_dua_level,
)

# ==============================================================================
# KONFIGURASI SATUAN & PEMBULATAN
# ==============================================================================

SATUAN_KE_RUPIAH: dict[str, float] = {
    "Rupiah": 1.0,
    "Ribu Rp": 1_000.0,
    "Juta Rp": 1_000_000.0,
    "Miliar Rp": 1_000_000_000.0,
    "Triliun Rp": 1_000_000_000_000.0,
}

SATUAN_SINGKAT: dict[str, str] = {
    "Rupiah": "Rp",
    "Ribu Rp": "Ribu",
    "Juta Rp": "Juta",
    "Miliar Rp": "Miliar",
    "Triliun Rp": "Triliun",
}

SATUAN_OPSI_TAMPILAN: list[str] = [
    "Otomatis",
    "Ribu Rp",
    "Juta Rp",
    "Miliar Rp",
    "Triliun Rp",
    "Rupiah",
]

COLUMN_ALIASES: dict[str, list[str]] = {
    "tahun": ["tahun", "year", "thn", "periode"],
    "kode_kategori": ["kode_kategori", "kode_sektor", "kode", "kategori", "kbli", "code", "kode_sub", "kode_subsektor"],
    "subsektor": [
        "subsektor",
        "nama_subsektor",
        "subkategori",
        "lapangan_usaha",
        "sektor",
        "nama_sektor",
        "uraian",
        "komponen",
        "industry",
    ],
    "adhb": [
        "adhb",
        "nilai_adhb",
        "atas_dasar_harga_berlaku",
        "pdrb_adhb",
        "adhb_juta",
        "adhb_miliar",
        "adhb_triliun",
        "adhb_ribu",
        "current_price",
        "nominal",
    ],
    "adhk": [
        "adhk",
        "nilai_adhk",
        "adhk_2010",
        "harga_konstan",
        "adhk_juta",
        "adhk_miliar",
        "adhk_triliun",
        "adhk_ribu",
        "constant_price",
        "riil",
    ],
    "volume": ["volume", "kuantum", "kuantitas", "produksi", "qty", "jumlah_produksi", "q"],
    "harga_berlaku": ["harga_berlaku", "harga_produsen", "harga_t", "tarif_berlaku", "harga", "price", "p_t"],
    "harga_dasar": ["harga_dasar", "harga_tahun_dasar", "harga_2010", "harga_0", "p_0", "base_price"],
    "output": ["output", "output_adhb", "nilai_output", "omzet", "pendapatan_bruto"],
    "output_adhk": ["output_adhk", "output_konstan", "nilai_output_adhk"],
    "konsumsi_antara": ["konsumsi_antara", "biaya_antara", "input_antara", "biaya_produksi", "ka", "ka_adhb"],
    "konsumsi_antara_adhk": ["konsumsi_antara_adhk", "biaya_antara_adhk", "ka_adhk", "ka_konstan"],
    "rasio_ntb": ["rasio_ntb", "rasio_nilai_tambah", "ntb_ratio", "ratio_ntb"],
    "indeks_harga": ["indeks_harga", "ihk", "ihp", "ihpb", "deflator", "indeks_deflator", "ihi_input", "cpi", "ppi"],
    "indeks_produksi": ["indeks_produksi", "indeks_volume", "ekstrapolator", "ip_indeks", "index_produksi"],
    "adhk_basis_awal": ["adhk_basis", "adhk_basis_awal", "adhk_0", "nilai_dasar_adhk"],
    "belanja_pegawai": ["belanja_pegawai", "upah", "gaji", "kompensasi_pegawai"],
    "surplus_usaha": ["surplus_usaha", "laba", "laba_rugi", "keuntungan", "surplus"],
    "penyusutan": ["penyusutan", "depresiasi", "depreciation"],
    "pajak_neto": ["pajak_neto", "pajak_dikurangi_subsidi", "pajak"],
    "jumlah_tenaga_kerja": ["jumlah_tenaga_kerja", "tenaga_kerja", "pekerja", "jml_tk"],
    "output_per_tk": ["output_per_tk", "output_per_pekerja", "produktivitas"],
    "penduduk": ["penduduk", "jumlah_penduduk", "populasi", "population"],
    "status_angka": ["status_angka", "status", "keterangan_angka", "catatan"],
}

REGEX_BARIS_TOTAL = (
    r"\b(?:total|subtotal|sub_total|sub-total|jumlah|grand\s*total|grand_total)\b"
    r"|produk\s+domestik\s+regional\s+bruto"
    r"|gross\s+regional\s+domestic\s+product"
    r"|total\s+pdrb"
    r"|^\s*pdrb\s*$"
    r"|^\s*catatan\b"
)


# ==============================================================================
# HELPER SATUAN & FORMAT ANGKA INDONESIA
# ==============================================================================

def faktor_konversi(satuan_input: str, satuan_tampilan: str) -> float:
    """Faktor pembagi dari satuan_input -> satuan_tampilan."""
    r_in = SATUAN_KE_RUPIAH.get(satuan_input, 1_000_000.0)
    r_out = SATUAN_KE_RUPIAH.get(satuan_tampilan, r_in)
    return r_in / r_out


def tentukan_satuan_otomatis(nilai_maks_input: float, satuan_input: str) -> str:
    """Pilih satuan paling mudah dibaca berdasarkan nilai maksimum (dalam satuan input)."""
    if nilai_maks_input is None or np.isnan(nilai_maks_input) or nilai_maks_input == 0:
        return satuan_input if satuan_input in SATUAN_KE_RUPIAH else "Miliar Rp"
    nilai_rp = abs(float(nilai_maks_input)) * SATUAN_KE_RUPIAH.get(satuan_input, 1.0)
    if nilai_rp >= 1_000_000_000_000:
        return "Triliun Rp"
    if nilai_rp >= 1_000_000_000:
        return "Miliar Rp"
    if nilai_rp >= 1_000_000:
        return "Juta Rp"
    if nilai_rp >= 1_000:
        return "Ribu Rp"
    return "Rupiah"


def resolusi_satuan(satuan_pilihan: str, satuan_input: str, nilai_maks_input: float) -> str:
    if satuan_pilihan == "Otomatis":
        return tentukan_satuan_otomatis(nilai_maks_input, satuan_input)
    return satuan_pilihan


def format_angka_id(val: float | None, desimal: int = 2, tanda_plus: bool = False) -> str:
    """Format angka gaya Indonesia: titik ribuan, koma desimal (mis. 1.234,56)."""
    if val is None or (isinstance(val, float) and np.isnan(val)) or pd.isna(val):
        return "N/A"
    sign_fmt = "+" if tanda_plus else ""
    raw = f"{float(val):{sign_fmt},.{desimal}f}"
    return raw.replace(",", "_").replace(".", ",").replace("_", ".")


def format_nilai_skala(
    val_input: float | None,
    satuan_input: str,
    satuan_tampilan: str,
    desimal: int = 2,
    tampilkan_satuan: bool = True,
) -> str:
    """Konversi dan format satu nilai uang dari satuan_input ke satuan_tampilan."""
    if val_input is None or pd.isna(val_input):
        return "N/A"
    val_konv = float(val_input) * faktor_konversi(satuan_input, satuan_tampilan)
    angka = format_angka_id(val_konv, desimal=desimal)
    if not tampilkan_satuan:
        return angka
    return f"{angka} {SATUAN_SINGKAT.get(satuan_tampilan, satuan_tampilan)}"


# ==============================================================================
# PARSING ANGKA, DETEKSI KOLOM, & BACA FILE / UNPIVOT WIDE TABLE
# ==============================================================================

def _normalisasi_nama_kolom(col: Any) -> str:
    s = str(col).strip().lower()
    s = re.sub(r"[\s\-/]+", "_", s)
    s = re.sub(r"[^\w_]", "", s)
    return s


def baca_file_ke_sheets(file_bytes: bytes, nama_file: str) -> dict[str, pd.DataFrame]:
    """Baca CSV (auto-detect separator ; atau ,) atau seluruh sheet dari Excel (.xlsx)."""
    if nama_file.lower().endswith(".csv"):
        try:
            sample = file_bytes[:4096].decode("utf-8-sig")
            enc = "utf-8-sig"
        except UnicodeDecodeError:
            sample = file_bytes[:4096].decode("latin-1")
            enc = "latin-1"
        first_lines = [ln for ln in sample.splitlines() if ln.strip()][:3]
        first = first_lines[0] if first_lines else ""
        sep = ";" if first.count(";") > first.count(",") else ","
        df = pd.read_csv(io.BytesIO(file_bytes), sep=sep, encoding=enc)
        return {"Sheet1": df}

    xls = pd.ExcelFile(io.BytesIO(file_bytes))
    return {str(name): xls.parse(name) for name in xls.sheet_names}


def deteksi_kolom_tahun_lebar(columns: list[Any]) -> list[tuple[Any, int, str]]:
    """
    Deteksi kolom berbentuk tahun (ala tabel besar lampiran BPS):
    mis. '2019', 2020, '2022*', '2023**'.
    Mengembalikan list [(nama_kolom_asli, tahun_int, status_bintang)].
    """
    hasil: list[tuple[Any, int, str]] = []
    for col in columns:
        s = str(col).strip()
        m = re.match(r"^((?:19|20)\d{2})\s*(\**)$", s)
        if m:
            thn = int(m.group(1))
            stars = len(m.group(2))
            status = "Sementara" if stars == 1 else ("Sangat Sementara" if stars >= 2 else "Tetap")
            hasil.append((col, thn, status))
    return hasil


def unpivot_tabel_lebar(
    df: pd.DataFrame,
    nilai_kolom: str = "adhb",
    col_kode: str | None = None,
    col_nama: str | None = None,
) -> pd.DataFrame:
    """
    Ubah tabel format lebar (kolom = tahun-tahun) menjadi format panjang (tidy):
    kolom -> ['tahun', 'kode_kategori', 'subsektor', nilai_kolom, 'status_angka'].
    """
    kol_tahun = deteksi_kolom_tahun_lebar(list(df.columns))
    if not kol_tahun:
        return pd.DataFrame()

    non_year_cols = [c for c in df.columns if c not in {k[0] for k in kol_tahun}]
    if col_nama is None:
        for c in non_year_cols:
            cn = _normalisasi_nama_kolom(c)
            if any(k in cn for k in ("lapangan", "uraian", "subsektor", "sektor", "industry", "nama")):
                col_nama = c
                break
        if col_nama is None and non_year_cols:
            col_nama = non_year_cols[-1]
    if col_kode is None:
        for c in non_year_cols:
            if c == col_nama:
                continue
            cn = _normalisasi_nama_kolom(c)
            if any(k in cn for k in ("kode", "kategori", "category", "kbli")):
                col_kode = c
                break

    rows: list[dict[str, Any]] = []
    for _, r in df.iterrows():
        nama_val = "" if (col_nama is None or pd.isna(r[col_nama])) else str(r[col_nama]).strip()
        kode_val = "" if (col_kode is None or pd.isna(r[col_kode])) else str(r[col_kode]).strip()
        for col_orig, thn, status_hdr in kol_tahun:
            val_raw = r[col_orig]
            rows.append(
                {
                    "tahun": thn,
                    "kode_kategori": kode_val,
                    "subsektor": nama_val,
                    nilai_kolom: val_raw,
                    "status_angka": status_hdr,
                }
            )
    return pd.DataFrame(rows)


def gabung_tabel_wide_adhb_adhk(
    df_adhb_wide: pd.DataFrame,
    df_adhk_wide: pd.DataFrame | None = None,
) -> pd.DataFrame:
    """Gabungkan 1 atau 2 tabel lebar (ADHB & opsional ADHK) menjadi 1 DataFrame panjang."""
    long_b = unpivot_tabel_lebar(df_adhb_wide, nilai_kolom="adhb")
    if df_adhk_wide is None or df_adhk_wide.empty:
        return long_b
    long_k = unpivot_tabel_lebar(df_adhk_wide, nilai_kolom="adhk")
    if long_b.empty:
        return long_k
    if long_k.empty:
        return long_b

    # Normalisasi kunci join berdasarkan tahun + kode/nama bersih
    def _mk_key(frame: pd.DataFrame) -> pd.Series:
        nama_norm = frame["subsektor"].astype(str).str.lower().str.strip().str.replace(r"\s+", " ", regex=True)
        kode_norm = frame["kode_kategori"].astype(str).str.upper().str.strip()
        return frame["tahun"].astype(str) + "|" + kode_norm + "|" + nama_norm

    long_b = long_b.copy()
    long_k = long_k.copy()
    long_b["_jk"] = _mk_key(long_b)
    long_k["_jk"] = _mk_key(long_k)

    merged = long_b.merge(
        long_k[["_jk", "adhk"]],
        on="_jk",
        how="left",
    ).drop(columns=["_jk"])
    return merged


def deteksi_mapping_kolom(columns: list[str]) -> dict[str, str | None]:
    """Deteksi otomatis kolom standar (baik kolom ADHB/ADHK maupun komponen derivasi)."""
    norm_map = {col: _normalisasi_nama_kolom(col) for col in columns}
    hasil: dict[str, str | None] = {}
    terpakai: set[str] = set()

    for target, aliases in COLUMN_ALIASES.items():
        ketemu: str | None = None
        for raw_col, norm_col in norm_map.items():
            if raw_col in terpakai:
                continue
            if norm_col in aliases:
                ketemu = raw_col
                break
        if ketemu is None:
            for raw_col, norm_col in norm_map.items():
                if raw_col in terpakai:
                    continue
                if any(alias in norm_col for alias in aliases if len(alias) >= 4):
                    ketemu = raw_col
                    break
        hasil[target] = ketemu
        if ketemu is not None:
            terpakai.add(ketemu)
    return hasil


def parse_angka_dan_status(value: Any, format_mode: str = "Otomatis") -> tuple[float, str]:
    """Konversi string angka (Indonesia/Internasional, termasuk * / **) ke float + status."""
    if value is None or (isinstance(value, float) and np.isnan(value)):
        return np.nan, ""
    if isinstance(value, (int, float, np.number)) and not isinstance(value, bool):
        return float(value), ""

    s = str(value).strip()
    if s == "" or s.lower() in {"-", "–", "—", "..", "...", "n/a", "na", "null", "none", "nan"}:
        return np.nan, ""

    status = ""
    star_match = re.search(r"(\*+)", s)
    if star_match:
        bintang = len(star_match.group(1))
        status = "Sementara" if bintang == 1 else ("Sangat Sementara" if bintang == 2 else "Estimasi")
        s = re.sub(r"\*+", "", s).strip()

    s = re.sub(r"(?i)rp\.?\s*", "", s)
    s = s.replace(" ", "").replace("\u00a0", "")
    if s.startswith("(") and s.endswith(")"):
        s = "-" + s[1:-1]

    if not re.search(r"\d", s):
        return np.nan, status

    has_dot = "." in s
    has_comma = "," in s

    if format_mode.startswith("Indonesia"):
        s_clean = s.replace(".", "").replace(",", ".")
    elif format_mode.startswith("Internasional"):
        s_clean = s.replace(",", "")
    else:
        if has_dot and has_comma:
            if s.rfind(",") > s.rfind("."):
                s_clean = s.replace(".", "").replace(",", ".")
            else:
                s_clean = s.replace(",", "")
        elif has_comma and not has_dot:
            if s.count(",") > 1:
                s_clean = s.replace(",", "")
            elif re.match(r"^-?\d+,\d{1,2}$", s) or re.match(r"^-?\d+,\d{4,}$", s):
                s_clean = s.replace(",", ".")
            else:
                s_clean = s.replace(",", "")
        elif has_dot and not has_comma:
            if s.count(".") > 1 or re.match(r"^-?\d{1,3}\.\d{3}$", s):
                s_clean = s.replace(".", "")
            else:
                s_clean = s
        else:
            s_clean = s

    try:
        return float(s_clean), status
    except ValueError:
        return np.nan, status


def _rapikan_nama_tampil(nama_raw: str, match_info: dict[str, Any]) -> str:
    s = re.sub(r"\s+", " ", str(nama_raw).strip())
    if s.islower() or s.isupper():
        if match_info["match_level"].startswith("subsektor") and match_info["kode_sub"] in SUBSEKTOR_BY_KODE:
            return match_info["nama_sub_std"]
        if match_info["kode_sektor"] in SEKTOR_BY_KODE and match_info["match_level"] == "sektor_agregat":
            return SEKTOR_BY_KODE[match_info["kode_sektor"]].nama
        return s.title()
    # Rapikan bilingual "Pertanian/Agriculture" -> tetap tampilkan bagian Indonesia yang rapi
    if "/" in s and len(s) > 40:
        indo_part = s.split("/")[0].strip()
        if len(indo_part) >= 5:
            return indo_part
    return s


# ==============================================================================
# LAYER 1 -> LAYER 2: CLEANING + DERIVASI ADHB/ADHK + KLASIFIKASI 2 LEVEL
# ==============================================================================

def proses_data_mentah(
    raw_df: pd.DataFrame,
    mapping: dict[str, str | None],
    *,
    metode_hitung: str = "direct",
    metode_adhk_produksi: str = "revaluasi",
    rasio_ntb_default: float = 1.0,
    indeks_harga_map: dict[int, float] | None = None,
    tahun_dasar: int = 2010,
    buang_baris_total: bool = True,
    format_angka: str = "Otomatis",
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Membersihkan raw_df, menurunkan ADHB/ADHK bila belum tersedia,
    dan memetakan setiap baris ke Sektor & Subsektor KBLI 2009.
    """
    clean_rows: list[dict[str, Any]] = []
    dropped_rows: list[dict[str, Any]] = []
    idx_map = indeks_harga_map or {}

    def _get(row: pd.Series, field: str) -> Any:
        col = mapping.get(field)
        if col is None or col not in row.index:
            return np.nan
        return row[col]

    # Pre-scan harga tahun dasar (P0) per subsektor jika metode produksi_harga + revaluasi & kolom harga_dasar tidak ada
    auto_p0_map: dict[str, float] = {}
    if metode_hitung == "produksi_harga" and metode_adhk_produksi == "revaluasi" and mapping.get("harga_dasar") is None:
        col_t = mapping.get("tahun")
        col_s = mapping.get("subsektor")
        col_h = mapping.get("harga_berlaku")
        if col_t and col_s and col_h:
            for _, r in raw_df.iterrows():
                t_val = pd.to_numeric(r[col_t], errors="coerce")
                if pd.notna(t_val) and int(t_val) == int(tahun_dasar):
                    nm = str(r[col_s]).strip().lower()
                    hv, _ = parse_angka_dan_status(r[col_h], format_angka)
                    if nm and not np.isnan(hv):
                        auto_p0_map[nm] = hv

    # Pre-scan ADHK basis awal (tahun dasar) per subsektor untuk ekstrapolasi bila kolom adhk_basis_awal tidak ada
    auto_adhk0_map: dict[str, float] = {}
    if mapping.get("adhk_basis_awal") is None and mapping.get("adhk") is not None:
        col_t = mapping.get("tahun")
        col_s = mapping.get("subsektor")
        col_k = mapping.get("adhk")
        if col_t and col_s and col_k:
            for _, r in raw_df.iterrows():
                t_val = pd.to_numeric(r[col_t], errors="coerce")
                if pd.notna(t_val) and int(t_val) == int(tahun_dasar):
                    nm = str(r[col_s]).strip().lower()
                    kv, _ = parse_angka_dan_status(r[col_k], format_angka)
                    if nm and not np.isnan(kv):
                        auto_adhk0_map[nm] = kv

    for idx, row in raw_df.iterrows():
        raw_sub = "" if pd.isna(_get(row, "subsektor")) else str(_get(row, "subsektor")).strip()
        raw_kode = "" if pd.isna(_get(row, "kode_kategori")) else str(_get(row, "kode_kategori")).strip()
        raw_thn = _get(row, "tahun")
        raw_stat = "" if pd.isna(_get(row, "status_angka")) else str(_get(row, "status_angka")).strip()

        def _buang(alasan: str) -> None:
            dropped_rows.append(
                {
                    "baris_asal": int(idx) + 1 if isinstance(idx, (int, np.integer)) else str(idx),
                    "tahun_raw": "" if pd.isna(raw_thn) else str(raw_thn),
                    "kode_raw": raw_kode,
                    "subsektor_raw": raw_sub,
                    "alasan_saring": alasan,
                }
            )

        if raw_sub == "":
            _buang("Nama sektor/subsektor kosong")
            continue
        if buang_baris_total and re.search(REGEX_BARIS_TOTAL, raw_sub.lower()):
            _buang("Baris agregat (TOTAL/SUBTOTAL/JUMLAH/PDRB/Catatan)")
            continue

        thn_num = pd.to_numeric(raw_thn, errors="coerce")
        if pd.isna(thn_num):
            _buang("Tahun tidak valid / kosong")
            continue
        tahun = int(thn_num)

        adhb_r, st_a = parse_angka_dan_status(_get(row, "adhb"), format_angka)
        adhk_r, st_k = parse_angka_dan_status(_get(row, "adhk"), format_angka)
        vol, _ = parse_angka_dan_status(_get(row, "volume"), format_angka)
        hb, _ = parse_angka_dan_status(_get(row, "harga_berlaku"), format_angka)
        hd, _ = parse_angka_dan_status(_get(row, "harga_dasar"), format_angka)
        if np.isnan(hd):
            hd = auto_p0_map.get(raw_sub.lower(), np.nan)

        out_v, _ = parse_angka_dan_status(_get(row, "output"), format_angka)
        out_k, _ = parse_angka_dan_status(_get(row, "output_adhk"), format_angka)
        ka_v, _ = parse_angka_dan_status(_get(row, "konsumsi_antara"), format_angka)
        ka_k, _ = parse_angka_dan_status(_get(row, "konsumsi_antara_adhk"), format_angka)
        r_ntb, _ = parse_angka_dan_status(_get(row, "rasio_ntb"), format_angka)
        if np.isnan(r_ntb) or r_ntb <= 0:
            r_ntb = rasio_ntb_default
        elif r_ntb > 1.5:
            # Jika diisi persen (mis. 62 bukan 0.62)
            r_ntb = r_ntb / 100.0

        idx_h, _ = parse_angka_dan_status(_get(row, "indeks_harga"), format_angka)
        if np.isnan(idx_h) and tahun in idx_map:
            idx_h = float(idx_map[tahun])

        idx_q, _ = parse_angka_dan_status(_get(row, "indeks_produksi"), format_angka)
        adhk_0, _ = parse_angka_dan_status(_get(row, "adhk_basis_awal"), format_angka)
        if np.isnan(adhk_0):
            adhk_0 = auto_adhk0_map.get(raw_sub.lower(), np.nan)

        upah, _ = parse_angka_dan_status(_get(row, "belanja_pegawai"), format_angka)
        surplus, _ = parse_angka_dan_status(_get(row, "surplus_usaha"), format_angka)
        dep, _ = parse_angka_dan_status(_get(row, "penyusutan"), format_angka)
        pajak, _ = parse_angka_dan_status(_get(row, "pajak_neto"), format_angka)
        jml_tk, _ = parse_angka_dan_status(_get(row, "jumlah_tenaga_kerja"), format_angka)
        out_tk, _ = parse_angka_dan_status(_get(row, "output_per_tk"), format_angka)
        pop_val, _ = parse_angka_dan_status(_get(row, "penduduk"), format_angka)

        adhb_val, adhk_val, metode_label = hitung_adhb_adhk_baris(
            metode=metode_hitung,
            adhb_raw=adhb_r,
            adhk_raw=adhk_r,
            volume=vol,
            harga_berlaku=hb,
            harga_dasar=hd,
            output_val=out_v,
            output_adhk=out_k,
            konsumsi_antara=ka_v,
            konsumsi_antara_adhk=ka_k,
            rasio_ntb=r_ntb,
            indeks_harga=idx_h,
            indeks_produksi=idx_q,
            adhk_basis_awal=adhk_0,
            metode_adhk_produksi=metode_adhk_produksi,
            belanja_pegawai=upah,
            surplus_usaha=surplus,
            penyusutan=dep,
            pajak_neto=pajak,
            jumlah_tenaga_kerja=jml_tk,
            output_per_tk=out_tk,
        )

        if np.isnan(adhb_val) or np.isnan(adhk_val):
            _buang(f"Gagal hitung ADHB/ADHK ({metode_label})")
            continue

        match_info = klasifikasi_dua_level(raw_kode, raw_sub)
        nama_bersih = _rapikan_nama_tampil(raw_sub, match_info)

        if raw_stat and raw_stat.lower() not in {"nan", "none"}:
            status_angka = raw_stat
        elif st_a or st_k:
            status_angka = st_a or st_k
        elif metode_hitung != "direct":
            status_angka = "Hasil Hitung"
        else:
            status_angka = "Tetap"

        clean_rows.append(
            {
                "tahun": tahun,
                "kode_sektor": match_info["kode_sektor"],
                "nama_sektor": match_info["nama_sektor"],
                "kelompok_makro": match_info["kelompok_makro"],
                "kode_sub": match_info["kode_sub"],
                "subsektor": nama_bersih,
                "match_level": match_info["match_level"],
                "matched_keyword": match_info["matched_keyword"],
                "adhb": float(adhb_val),
                "adhk": float(adhk_val),
                "penduduk": float(pop_val) if not np.isnan(pop_val) else np.nan,
                "status_angka": status_angka,
                "metode_hitung": metode_label,
            }
        )

    clean_df = pd.DataFrame(clean_rows)
    audit_df = pd.DataFrame(dropped_rows)
    return clean_df, audit_df


# ==============================================================================
# LAYER 2 -> LAYER 3: KALKULASI BERJENJANG (SUBSEKTOR -> SEKTOR -> MAKRO)
# ==============================================================================

def _prioritaskan_status(series: pd.Series) -> str:
    vals = [str(v).strip() for v in series.dropna() if str(v).strip() != ""]
    if not vals:
        return "Tetap"
    prioritas = ["Estimasi", "Sangat Sementara", "Sementara", "Hasil Hitung", "Tetap"]
    for p in prioritas:
        if p in vals:
            return p
    return vals[0]


def _tambah_yoy_ihi(df: pd.DataFrame, key_cols: list[str], adhb_col: str = "adhb", adhk_col: str = "adhk") -> pd.DataFrame:
    """Tambahkan kolom IHI, YoY ADHB/ADHK, dan Laju IHI berbasis merge tepat (tahun - 1)."""
    out = df.copy()
    out["ihi"] = np.where(
        out[adhk_col] != 0,
        (out[adhb_col] / out[adhk_col]) * 100.0,
        np.nan,
    )
    prev = out[key_cols + ["tahun", adhb_col, adhk_col, "ihi"]].copy()
    prev["tahun"] = prev["tahun"] + 1
    prev = prev.rename(
        columns={
            adhb_col: "_prev_adhb",
            adhk_col: "_prev_adhk",
            "ihi": "_prev_ihi",
        }
    )
    out = out.merge(prev, on=key_cols + ["tahun"], how="left")
    out["yoy_adhb_pct"] = np.where(
        out["_prev_adhb"].fillna(0) != 0,
        ((out[adhb_col] / out["_prev_adhb"]) - 1.0) * 100.0,
        np.nan,
    )
    out["yoy_adhk_pct"] = np.where(
        out["_prev_adhk"].fillna(0) != 0,
        ((out[adhk_col] / out["_prev_adhk"]) - 1.0) * 100.0,
        np.nan,
    )
    out["laju_ihi_pct"] = np.where(
        out["_prev_ihi"].fillna(0) != 0,
        ((out["ihi"] / out["_prev_ihi"]) - 1.0) * 100.0,
        np.nan,
    )
    return out


def hitung_metrik_berjenjang(clean_df: pd.DataFrame) -> dict[str, Any]:
    """
    Kalkulasi bottom-up 3 tingkat:
    1. sub_df: seluruh metrik per (tahun, kode_sektor, subsektor)
    2. sektor_df: gabungan seluruh subsektor di dalam tiap sektor A..R,S,T,U
    3. makro_df: agregasi per (tahun, kelompok_makro)
    4. total_df: ringkasan total PDRB tahunan (+ per kapita jika ada penduduk)
    5. audit_math: pemeriksaan konsistensi matematis menyeluruh
    """
    work = clean_df.copy()
    work["tahun"] = pd.to_numeric(work["tahun"], errors="coerce")
    work["adhb"] = pd.to_numeric(work["adhb"], errors="coerce")
    work["adhk"] = pd.to_numeric(work["adhk"], errors="coerce")
    if "penduduk" not in work.columns:
        work["penduduk"] = np.nan
    work["penduduk"] = pd.to_numeric(work["penduduk"], errors="coerce")
    work = work.dropna(subset=["tahun", "subsektor", "adhb", "adhk"]).copy()
    work["tahun"] = work["tahun"].astype(int)

    for col, default in [
        ("kode_sektor", "—"),
        ("nama_sektor", "Belum Terpetakan"),
        ("kelompok_makro", "Belum Terpetakan"),
        ("kode_sub", "—"),
        ("match_level", "manual"),
        ("matched_keyword", ""),
        ("status_angka", "Tetap"),
        ("metode_hitung", "Langsung dari data sumber"),
    ]:
        if col not in work.columns:
            work[col] = default

    jml_duplikat = int(work.duplicated(subset=["tahun", "kode_sektor", "subsektor"]).sum())

    # ---- LEVEL 1: SUBSEKTOR ----
    sub_agg = work.groupby(["tahun", "kode_sektor", "subsektor"], as_index=False).agg(
        nama_sektor=("nama_sektor", "first"),
        kelompok_makro=("kelompok_makro", "first"),
        kode_sub=("kode_sub", "first"),
        match_level=("match_level", "first"),
        matched_keyword=("matched_keyword", "first"),
        adhb=("adhb", "sum"),
        adhk=("adhk", "sum"),
        penduduk=("penduduk", "max"),
        status_angka=("status_angka", _prioritaskan_status),
        metode_hitung=("metode_hitung", "first"),
    )

    # ---- LEVEL 2: SEKTOR (GABUNGAN SEMUA SUBSEKTOR DI DALAMNYA) ----
    sek_agg = sub_agg.groupby(["tahun", "kode_sektor"], as_index=False).agg(
        nama_sektor=("nama_sektor", "first"),
        kelompok_makro=("kelompok_makro", "first"),
        adhb=("adhb", "sum"),
        adhk=("adhk", "sum"),
        penduduk=("penduduk", "max"),
        jml_subsektor=("subsektor", "nunique"),
        status_angka=("status_angka", _prioritaskan_status),
        metode_hitung=("metode_hitung", lambda s: ", ".join(sorted(set(str(x) for x in s if pd.notna(x))))),
    )

    # ---- LEVEL 3: TOTAL MAKRO TAHUNAN ----
    total_agg = sek_agg.groupby("tahun", as_index=False).agg(
        total_adhb=("adhb", "sum"),
        total_adhk=("adhk", "sum"),
        penduduk=("penduduk", "max"),
        jml_sektor=("kode_sektor", "nunique"),
        jml_subsektor=("jml_subsektor", "sum"),
        status_angka=("status_angka", _prioritaskan_status),
    ).sort_values("tahun").reset_index(drop=True)

    total_df = _tambah_yoy_ihi(total_agg, key_cols=[], adhb_col="total_adhb", adhk_col="total_adhk") if False else total_agg.copy()
    # Hitung manual total tanpa key_cols merge agar bersih
    total_df["ihi"] = np.where(total_df["total_adhk"] != 0, (total_df["total_adhb"] / total_df["total_adhk"]) * 100.0, np.nan)
    prev_tot = total_df[["tahun", "total_adhb", "total_adhk", "ihi"]].copy()
    prev_tot["tahun"] = prev_tot["tahun"] + 1
    prev_tot = prev_tot.rename(columns={"total_adhb": "_p_adhb", "total_adhk": "_p_adhk", "ihi": "_p_ihi"})
    total_df = total_df.merge(prev_tot, on="tahun", how="left")
    total_df["yoy_adhb_pct"] = np.where(total_df["_p_adhb"].fillna(0) != 0, ((total_df["total_adhb"] / total_df["_p_adhb"]) - 1.0) * 100.0, np.nan)
    total_df["yoy_adhk_pct"] = np.where(total_df["_p_adhk"].fillna(0) != 0, ((total_df["total_adhk"] / total_df["_p_adhk"]) - 1.0) * 100.0, np.nan)
    total_df["laju_ihi_pct"] = np.where(total_df["_p_ihi"].fillna(0) != 0, ((total_df["ihi"] / total_df["_p_ihi"]) - 1.0) * 100.0, np.nan)
    total_df = total_df.drop(columns=["_p_adhb", "_p_adhk", "_p_ihi"])

    has_penduduk = bool(total_df["penduduk"].notna().any())
    if has_penduduk:
        total_df["pdrb_per_kapita_adhb"] = np.where(total_df["penduduk"].fillna(0) > 0, total_df["total_adhb"] / total_df["penduduk"], np.nan)
        total_df["pdrb_per_kapita_adhk"] = np.where(total_df["penduduk"].fillna(0) > 0, total_df["total_adhk"] / total_df["penduduk"], np.nan)
    else:
        total_df["pdrb_per_kapita_adhb"] = np.nan
        total_df["pdrb_per_kapita_adhk"] = np.nan

    # Lengkapi metrik SEKTOR
    sektor_df = sek_agg.merge(
        total_df[["tahun", "total_adhb", "total_adhk"]],
        on="tahun",
        how="left",
    )
    prev_tot_k = total_df[["tahun", "total_adhk"]].copy()
    prev_tot_k["tahun"] = prev_tot_k["tahun"] + 1
    prev_tot_k = prev_tot_k.rename(columns={"total_adhk": "_prev_total_adhk"})
    sektor_df = sektor_df.merge(prev_tot_k, on="tahun", how="left")
    sektor_df["pangsa_adhb_pct"] = np.where(sektor_df["total_adhb"] != 0, (sektor_df["adhb"] / sektor_df["total_adhb"]) * 100.0, np.nan)
    sektor_df["pangsa_adhk_pct"] = np.where(sektor_df["total_adhk"] != 0, (sektor_df["adhk"] / sektor_df["total_adhk"]) * 100.0, np.nan)

    sektor_df = _tambah_yoy_ihi(sektor_df, key_cols=["kode_sektor"])
    prev_ps = sektor_df[["tahun", "kode_sektor", "pangsa_adhb_pct"]].copy()
    prev_ps["tahun"] = prev_ps["tahun"] + 1
    prev_ps = prev_ps.rename(columns={"pangsa_adhb_pct": "_prev_pangsa"})
    sektor_df = sektor_df.merge(prev_ps, on=["tahun", "kode_sektor"], how="left")
    sektor_df["delta_pangsa_pp"] = sektor_df["pangsa_adhb_pct"] - sektor_df["_prev_pangsa"]
    sektor_df["sumber_pertumbuhan_pp"] = np.where(
        sektor_df["_prev_total_adhk"].fillna(0) != 0,
        ((sektor_df["adhk"] - sektor_df["_prev_adhk"]) / sektor_df["_prev_total_adhk"]) * 100.0,
        np.nan,
    )
    sektor_df = sektor_df.drop(columns=["total_adhb", "total_adhk", "_prev_total_adhk", "_prev_adhb", "_prev_adhk", "_prev_ihi", "_prev_pangsa"])

    # Urutkan sesuai urutan kode A..R,S,T,U
    kode_order = {s.kode: i for i, s in enumerate(SEKTOR_MASTER)}
    sektor_df["_ord"] = sektor_df["kode_sektor"].map(lambda k: kode_order.get(k, 999))
    sektor_df = sektor_df.sort_values(["tahun", "_ord", "kode_sektor"], ascending=[False, True, True]).drop(columns=["_ord"]).reset_index(drop=True)

    # Lengkapi metrik SUBSEKTOR (terhadap Sektor Induk DAN terhadap Total PDRB!)
    sub_df = sub_agg.merge(
        sektor_df[["tahun", "kode_sektor", "adhb", "adhk"]].rename(columns={"adhb": "_sek_adhb", "adhk": "_sek_adhk"}),
        on=["tahun", "kode_sektor"],
        how="left",
    )
    prev_sek_k = sektor_df[["tahun", "kode_sektor", "adhk"]].copy()
    prev_sek_k["tahun"] = prev_sek_k["tahun"] + 1
    prev_sek_k = prev_sek_k.rename(columns={"adhk": "_prev_sek_adhk"})
    sub_df = sub_df.merge(prev_sek_k, on=["tahun", "kode_sektor"], how="left")
    sub_df = sub_df.merge(total_df[["tahun", "total_adhb", "total_adhk"]], on="tahun", how="left")
    sub_df = sub_df.merge(prev_tot_k, on="tahun", how="left")

    sub_df["pangsa_sektor_pct"] = np.where(sub_df["_sek_adhb"] != 0, (sub_df["adhb"] / sub_df["_sek_adhb"]) * 100.0, np.nan)
    sub_df["pangsa_adhb_pct"] = np.where(sub_df["total_adhb"] != 0, (sub_df["adhb"] / sub_df["total_adhb"]) * 100.0, np.nan)
    sub_df["pangsa_adhk_pct"] = np.where(sub_df["total_adhk"] != 0, (sub_df["adhk"] / sub_df["total_adhk"]) * 100.0, np.nan)

    sub_df = _tambah_yoy_ihi(sub_df, key_cols=["kode_sektor", "subsektor"])
    prev_sub_p = sub_df[["tahun", "kode_sektor", "subsektor", "pangsa_adhb_pct", "pangsa_sektor_pct"]].copy()
    prev_sub_p["tahun"] = prev_sub_p["tahun"] + 1
    prev_sub_p = prev_sub_p.rename(columns={"pangsa_adhb_pct": "_prev_p_tot", "pangsa_sektor_pct": "_prev_p_sek"})
    sub_df = sub_df.merge(prev_sub_p, on=["tahun", "kode_sektor", "subsektor"], how="left")
    sub_df["delta_pangsa_pp"] = sub_df["pangsa_adhb_pct"] - sub_df["_prev_p_tot"]
    sub_df["delta_pangsa_sektor_pp"] = sub_df["pangsa_sektor_pct"] - sub_df["_prev_p_sek"]
    sub_df["sog_sektor_pp"] = np.where(
        sub_df["_prev_sek_adhk"].fillna(0) != 0,
        ((sub_df["adhk"] - sub_df["_prev_adhk"]) / sub_df["_prev_sek_adhk"]) * 100.0,
        np.nan,
    )
    sub_df["sumber_pertumbuhan_pp"] = np.where(
        sub_df["_prev_total_adhk"].fillna(0) != 0,
        ((sub_df["adhk"] - sub_df["_prev_adhk"]) / sub_df["_prev_total_adhk"]) * 100.0,
        np.nan,
    )
    sub_df = sub_df.drop(
        columns=[
            "_sek_adhb", "_sek_adhk", "_prev_sek_adhk", "total_adhb", "total_adhk",
            "_prev_total_adhk", "_prev_adhb", "_prev_adhk", "_prev_ihi", "_prev_p_tot", "_prev_p_sek",
        ]
    )
    sub_df = sub_df.sort_values(["tahun", "kode_sektor", "adhb"], ascending=[False, True, False]).reset_index(drop=True)

    # ---- LEVEL KELOMPOK EKONOMI MAKRO ----
    makro_df = sektor_df.groupby(["tahun", "kelompok_makro"], as_index=False).agg(
        adhb=("adhb", "sum"),
        adhk=("adhk", "sum"),
        pangsa_adhb_pct=("pangsa_adhb_pct", "sum"),
        pangsa_adhk_pct=("pangsa_adhk_pct", "sum"),
        sumber_pertumbuhan_pp=("sumber_pertumbuhan_pp", lambda s: s.sum(min_count=1)),
        jml_sektor=("kode_sektor", "nunique"),
        jml_subsektor=("jml_subsektor", "sum"),
    )
    makro_df = _tambah_yoy_ihi(makro_df, key_cols=["kelompok_makro"]).drop(columns=["_prev_adhb", "_prev_adhk", "_prev_ihi"])
    makro_df = makro_df.sort_values(["tahun", "kelompok_makro"]).reset_index(drop=True)

    # ---- AUDIT REKONSILIASI MATEMATIS ----
    checks_tahun: dict[int, dict[str, Any]] = {}
    for _, rt in total_df.iterrows():
        t = int(rt["tahun"])
        st_sek = sektor_df[sektor_df["tahun"] == t]
        sum_pangsa = float(st_sek["pangsa_adhb_pct"].sum()) if not st_sek.empty else np.nan
        sum_sog = float(st_sek["sumber_pertumbuhan_pp"].sum()) if st_sek["sumber_pertumbuhan_pp"].notna().any() else np.nan
        yoy_t = float(rt["yoy_adhk_pct"]) if pd.notna(rt["yoy_adhk_pct"]) else np.nan
        sel_sog = abs(sum_sog - yoy_t) if (not np.isnan(sum_sog) and not np.isnan(yoy_t)) else np.nan

        # Cek rollup subsektor -> sektor
        st_sub = sub_df[sub_df["tahun"] == t]
        sum_sub_adhb = float(st_sub["adhb"].sum()) if not st_sub.empty else 0.0
        sel_rollup = abs(sum_sub_adhb - float(rt["total_adhb"]))

        checks_tahun[t] = {
            "sum_pangsa": sum_pangsa,
            "pangsa_ok": (not np.isnan(sum_pangsa)) and abs(sum_pangsa - 100.0) < 0.05,
            "sum_sog": sum_sog,
            "yoy_makro": yoy_t,
            "selisih_sog": sel_sog,
            "sog_ok": np.isnan(sel_sog) or sel_sog < 0.05,
            "selisih_rollup": sel_rollup,
            "rollup_ok": sel_rollup < 0.01,
        }

    # Cek apakah dataset memang memiliki rincian multi-subsektor
    max_sub_per_sek = int(sektor_df["jml_subsektor"].max()) if not sektor_df.empty else 0

    return {
        "sub_df": sub_df,
        "sektor_df": sektor_df,
        "makro_df": makro_df,
        "total_df": total_df,
        "audit_math": {
            "has_penduduk": has_penduduk,
            "jml_duplikat": jml_duplikat,
            "has_multi_subsektor": max_sub_per_sek > 1,
            "per_tahun": checks_tahun,
        },
    }


# ==============================================================================
# GENERATOR DATA UJI SIMULASI & TEMPLATE (DIJELASKAN SEBAGAI DATA UJI BUATAN)
# ==============================================================================

def _fmt_id_raw(val: float) -> str:
    return f"{val:,.2f}".replace(",", "_").replace(".", ",").replace("_", ".")


def buat_data_simulasi_subsektor(sertakan_kotoran: bool = True) -> pd.DataFrame:
    """
    Membuat DATA UJI SIMULASI (bukan data resmi) dengan rincian SUBSEKTOR nyata
    di dalam sektor A, C, D, F, G, H, I, J, K, O, P, Q, R,S,T,U periode 2021–2025
    (satuan: Juta Rupiah) agar alur Subsektor -> Sektor -> Makro dapat diuji penuh.
    """
    profil_sub = [
        # (kode_sek, nama_sub, adhb_2021, ihi_2021, g_riil_4thn, g_ihi_4thn)
        ("A", "Tanaman Pangan", 2_250_000, 166.0, [0.012, 0.008, -0.024, 0.031], [0.038, 0.042, 0.055, 0.025]),
        ("A", "Tanaman Hortikultura", 720_000, 171.0, [0.035, 0.042, 0.028, 0.038], [0.029, 0.048, 0.032, 0.022]),
        ("A", "Peternakan", 980_000, 162.0, [0.029, 0.034, 0.031, 0.036], [0.025, 0.030, 0.028, 0.021]),
        ("A", "Perikanan", 540_000, 165.0, [0.022, 0.028, 0.025, 0.030], [0.022, 0.027, 0.024, 0.020]),
        ("B", "Pertambangan dan Penggalian Lainnya", 48_000, 144.0, [-0.015, 0.022, 0.019, 0.014], [0.035, 0.028, 0.025, 0.020]),
        ("C", "Industri Makanan dan Minuman", 10_400_000, 149.0, [0.058, 0.062, 0.065, 0.061], [0.026, 0.022, 0.021, 0.019]),
        ("C", "Industri Tekstil dan Pakaian Jadi", 6_100_000, 142.0, [0.021, -0.032, 0.018, 0.029], [0.021, 0.019, 0.018, 0.016]),
        ("C", "Industri Alat Angkutan", 14_800_000, 148.0, [0.074, 0.068, 0.061, 0.067], [0.022, 0.020, 0.019, 0.018]),
        ("C", "Industri Kimia, Farmasi, dan Obat Tradisional", 5_200_000, 145.0, [0.049, 0.044, 0.052, 0.056], [0.024, 0.021, 0.020, 0.019]),
        ("C", "Industri Karet, Barang dari Karet, dan Plastik", 4_100_000, 144.0, [0.042, 0.038, 0.047, 0.049], [0.023, 0.022, 0.019, 0.018]),
        ("D", "Ketenagalistrikan", 390_000, 162.0, [0.032, 0.036, 0.042, 0.045], [0.012, 0.011, 0.010, 0.010]),
        ("D", "Pengadaan Gas dan Produksi Es", 115_000, 165.0, [0.018, 0.024, 0.028, 0.031], [0.016, 0.014, 0.012, 0.012]),
        ("E", "Pengadaan Air Bersih", 19_000, 166.0, [0.024, 0.028, 0.031, 0.033], [0.011, 0.010, 0.012, 0.011]),
        ("E", "Pengelolaan Sampah, Limbah dan Daur Ulang", 8_200, 168.0, [0.045, 0.038, 0.049, 0.052], [0.015, 0.014, 0.015, 0.014]),
        ("F", "Konstruksi Gedung", 2_380_000, 164.0, [0.022, 0.039, 0.044, 0.048], [0.039, 0.034, 0.028, 0.024]),
        ("F", "Konstruksi Bangunan Sipil", 2_960_000, 165.0, [0.014, 0.032, 0.049, 0.053], [0.041, 0.036, 0.030, 0.025]),
        ("G", "Perdagangan Mobil, Sepeda Motor dan Reparasinya", 1_920_000, 146.0, [0.046, 0.039, 0.043, 0.047], [0.018, 0.022, 0.020, 0.018]),
        ("G", "Perdagangan Besar dan Eceran, Bukan Mobil dan Sepeda Motor", 6_140_000, 146.0, [0.036, 0.033, 0.041, 0.044], [0.015, 0.023, 0.021, 0.019]),
        ("H", "Angkutan Darat", 1_110_000, 166.0, [0.062, 0.104, 0.072, 0.066], [0.048, 0.069, 0.034, 0.024]),
        ("H", "Pergudangan dan Jasa Penunjang Angkutan, Pos dan Kurir", 615_000, 164.0, [0.048, 0.091, 0.082, 0.079], [0.041, 0.055, 0.029, 0.022]),
        ("I", "Penyediaan Akomodasi", 265_000, 137.0, [0.071, 0.082, 0.064, 0.060], [0.032, 0.036, 0.025, 0.021]),
        ("I", "Penyediaan Makan dan Minum", 515_000, 139.0, [0.058, 0.062, 0.065, 0.063], [0.035, 0.038, 0.027, 0.022]),
        ("J", "Telekomunikasi", 940_000, 95.5, [0.048, 0.076, 0.082, 0.085], [-0.029, -0.008, -0.005, -0.004]),
        ("J", "Pemrograman, Konsultasi Komputer dan Teknologi Informasi", 355_000, 98.0, [0.092, 0.118, 0.125, 0.130], [0.008, 0.010, 0.011, 0.010]),
        ("K", "Jasa Perantara Keuangan", 1_290_000, 162.0, [-0.004, 0.028, 0.041, 0.046], [0.088, 0.021, 0.019, 0.018]),
        ("K", "Asuransi dan Dana Pensiun", 535_000, 161.0, [0.012, 0.026, 0.035, 0.038], [0.062, 0.023, 0.020, 0.019]),
        ("L", "Persewaan Bangunan Tempat Tinggal", 960_000, 138.0, [0.054, 0.057, 0.051, 0.049], [0.011, 0.008, 0.012, 0.013]),
        ("M,N", "Jasa Profesional, Ilmiah dan Teknis", 345_000, 157.0, [0.094, 0.064, 0.059, 0.062], [0.012, 0.038, 0.024, 0.021]),
        ("O", "Administrasi Pemerintahan, Pertahanan, dan Jaminan Sosial Wajib", 855_000, 175.0, [-0.016, 0.016, 0.028, 0.025], [-0.002, 0.011, 0.015, 0.016]),
        ("P", "Jasa Pendidikan Pemerintah", 980_000, 159.0, [0.018, 0.038, 0.034, 0.036], [0.016, 0.019, 0.018, 0.017]),
        ("P", "Jasa Pendidikan Swasta", 735_000, 158.0, [0.026, 0.045, 0.042, 0.044], [0.018, 0.021, 0.020, 0.019]),
        ("Q", "Jasa Kesehatan Pemerintah", 195_000, 151.0, [0.042, 0.049, 0.046, 0.048], [0.014, 0.028, 0.021, 0.019]),
        ("Q", "Jasa Kesehatan Swasta dan Kegiatan Sosial", 168_000, 151.0, [0.054, 0.059, 0.056, 0.058], [0.015, 0.029, 0.022, 0.020]),
        ("R,S,T,U", "Kesenian, Hiburan dan Rekreasi", 620_000, 147.0, [0.118, 0.084, 0.072, 0.068], [0.024, 0.034, 0.024, 0.020]),
        ("R,S,T,U", "Kegiatan Jasa Lainnya & Reparasi Barang Pribadi", 910_000, 147.0, [0.079, 0.061, 0.056, 0.054], [0.019, 0.028, 0.021, 0.019]),
    ]

    tahun_list = [2021, 2022, 2023, 2024, 2025]
    pop_map = {2021: 1_008_900, 2022: 1_023_100, 2023: 1_037_000, 2024: 1_051_200, 2025: 1_065_500}
    tanda_map = {2021: "", 2022: "", 2023: "", 2024: "*", 2025: "**"}

    rows: list[dict[str, Any]] = []
    tot_2025 = {"adhb": 0.0, "adhk": 0.0}

    for kode_sek, nama_sub, adhb_2021, ihi_2021, g_riil, g_ihi in profil_sub:
        adhk_cur = adhb_2021 / (ihi_2021 / 100.0)
        ihi_cur = ihi_2021
        for i, thn in enumerate(tahun_list):
            if i > 0:
                adhk_cur *= 1.0 + g_riil[i - 1]
                ihi_cur *= 1.0 + g_ihi[i - 1]
            adhb_cur = round(adhk_cur * (ihi_cur / 100.0), 2)
            adhk_val = round(adhk_cur, 2)
            if thn == 2025:
                tot_2025["adhb"] += adhb_cur
                tot_2025["adhk"] += adhk_val
            if sertakan_kotoran:
                tanda = tanda_map[thn]
                nama_tampil = f"  {nama_sub.lower()} " if (thn == 2025 and nama_sub == "Tanaman Pangan") else nama_sub
                rows.append(
                    {
                        "Tahun": thn,
                        "Kategori": "" if (kode_sek == "J" and thn == 2024) else kode_sek,
                        "Subsektor / Lapangan Usaha": nama_tampil,
                        "ADHB": f"{_fmt_id_raw(adhb_cur)}{tanda}",
                        "ADHK": f"{_fmt_id_raw(adhk_val)}{tanda}",
                        "Penduduk": pop_map[thn],
                    }
                )
            else:
                rows.append(
                    {
                        "tahun": thn,
                        "kode_kategori": kode_sek,
                        "subsektor": nama_sub,
                        "adhb": adhb_cur,
                        "adhk": adhk_val,
                        "penduduk": pop_map[thn],
                        "status_angka": "Tetap" if thn <= 2023 else ("Sementara" if thn == 2024 else "Sangat Sementara"),
                    }
                )

    if sertakan_kotoran:
        rows.append(
            {
                "Tahun": 2025,
                "Kategori": "",
                "Subsektor / Lapangan Usaha": "TOTAL PDRB",
                "ADHB": f"{_fmt_id_raw(tot_2025['adhb'])}**",
                "ADHK": f"{_fmt_id_raw(tot_2025['adhk'])}**",
                "Penduduk": pop_map[2025],
            }
        )
        rows.append(
            {
                "Tahun": 2025,
                "Kategori": "",
                "Subsektor / Lapangan Usaha": "Catatan: * sementara ** sangat sementara",
                "ADHB": "-",
                "ADHK": "..",
                "Penduduk": np.nan,
            }
        )
    return pd.DataFrame(rows)


def buat_data_simulasi_tanpa_adhb_adhk() -> pd.DataFrame:
    """
    Membuat DATA UJI MENTAH TANPA KOLOM ADHB/ADHK (hanya Volume, Harga Berlaku, Harga Dasar, Rasio NTB)
    untuk mendemonstrasikan fitur kalkulasi otomatis ADHB & ADHK.
    """
    data = [
        ("Tanaman Pangan", 420_000, 6_200, 4_100, 0.72),
        ("Perikanan", 85_000, 26_000, 17_500, 0.68),
        ("Industri Makanan dan Minuman", 650_000, 18_500, 12_800, 0.34),
        ("Ketenagalistrikan", 1_450_000, 1_450, 980, 0.42),
        ("Angkutan Darat", 310_000, 9_500, 6_100, 0.56),
        ("Penyediaan Akomodasi", 240_000, 460_000, 320_000, 0.60),
    ]
    rows: list[dict[str, Any]] = []
    for nama, vol_2022, p_2022, p0, rasio in data:
        for i, thn in enumerate([2022, 2023, 2024, 2025]):
            vol = round(vol_2022 * ((1.042 + (0.015 if "Akomodasi" in nama else 0.0)) ** i), 0)
            p_t = round(p_2022 * ((1.032) ** i), 0)
            rows.append(
                {
                    "tahun": thn,
                    "subsektor": nama,
                    "volume": vol,
                    "harga_berlaku": p_t,
                    "harga_dasar": p0,
                    "rasio_ntb": rasio,
                }
            )
    return pd.DataFrame(rows)


def buat_template_csv(jenis: str) -> pd.DataFrame:
    """Berbagai template CSV siap pakai sesuai struktur data pengguna."""
    if jenis == "wide_bps":
        return pd.DataFrame(
            [
                {"Kategori": "A", "Lapangan Usaha": "Tanaman Pangan", "2021": "2.250.000,00", "2022*": "2.360.000,00", "2023**": "2.480.000,00"},
                {"Kategori": "A", "Lapangan Usaha": "Perikanan", "2021": "540.000,00", "2022*": "565.000,00", "2023**": "595.000,00"},
                {"Kategori": "C", "Lapangan Usaha": "Industri Makanan dan Minuman", "2021": "10.400.000,00", "2022*": "11.280.000,00", "2023**": "12.240.000,00"},
            ]
        )
    if jenis == "raw_produksi_harga":
        return buat_data_simulasi_tanpa_adhb_adhk().head(8)
    if jenis == "raw_hanya_adhb":
        return pd.DataFrame(
            [
                {"tahun": 2022, "subsektor": "Tanaman Pangan", "adhb": 2_360_000.0, "indeks_harga": 172.0},
                {"tahun": 2023, "subsektor": "Tanaman Pangan", "adhb": 2_480_000.0, "indeks_harga": 179.5},
                {"tahun": 2022, "subsektor": "Telekomunikasi", "adhb": 990_000.0, "indeks_harga": 93.4},
                {"tahun": 2023, "subsektor": "Telekomunikasi", "adhb": 1_060_000.0, "indeks_harga": 92.8},
            ]
        )
    # Default: long_lengkap
    return pd.DataFrame(
        [
            {"tahun": 2023, "kode_kategori": "A", "subsektor": "Tanaman Pangan", "adhb": 2480000.0, "adhk": 1410000.0, "penduduk": 1037068, "status_angka": "Tetap"},
            {"tahun": 2023, "kode_kategori": "A", "subsektor": "Perikanan", "adhb": 595000.0, "adhk": 350000.0, "penduduk": 1037068, "status_angka": "Tetap"},
            {"tahun": 2023, "kode_kategori": "C", "subsektor": "Industri Makanan dan Minuman", "adhb": 12240000.0, "adhk": 7820000.0, "penduduk": 1037068, "status_angka": "Tetap"},
            {"tahun": 2024, "kode_kategori": "A", "subsektor": "Tanaman Pangan", "adhb": 2590000.0, "adhk": 1442000.0, "penduduk": 1051200, "status_angka": "Sementara"},
            {"tahun": 2024, "kode_kategori": "A", "subsektor": "Perikanan", "adhb": 625000.0, "adhk": 361000.0, "penduduk": 1051200, "status_angka": "Sementara"},
            {"tahun": 2024, "kode_kategori": "C", "subsektor": "Industri Makanan dan Minuman", "adhb": 13150000.0, "adhk": 8260000.0, "penduduk": 1051200, "status_angka": "Sementara"},
        ]
    )


def _tebak_wilayah_dari_nama_file(nama_file: str) -> str:
    """Ambil nama wilayah/dataset rapi dari nama file tanpa harus diketik manual."""
    stem = re.sub(r"\.(csv|xlsx|xls)$", "", str(nama_file), flags=re.IGNORECASE)
    stem = re.sub(r"^(sample|contoh|data|raw|clean|tabel|pdrb)[_\-\s]+", "", stem, flags=re.IGNORECASE)
    stem = re.sub(r"[_\-]+", " ", stem).strip()
    if not stem:
        return "Dataset Impor"
    return stem.title()


def _tebak_satuan_dari_teks(teks: str) -> str:
    low = teks.lower()
    if "triliun" in low or "trillion" in low:
        return "Triliun Rp"
    if "miliar" in low or "milyar" in low or "billion" in low:
        return "Miliar Rp"
    if "juta" in low or "million" in low:
        return "Juta Rp"
    if "ribu" in low or "thousand" in low:
        return "Ribu Rp"
    return "Juta Rp"


def analisis_otomatis_file(
    file_bytes: bytes,
    nama_file: str,
    *,
    file_kedua_bytes: bytes | None = None,
    nama_file_kedua: str | None = None,
    tahun_dasar: int = 2010,
    asumsi_inflasi_pct: float = 3.0,
) -> dict[str, Any]:
    """
    Analisis pra-impor otomatis terhadap file CSV/Excel tanpa mengharuskan pengguna
    memetakan kolom atau mengisi form secara manual.
    """
    sheets = baca_file_ke_sheets(file_bytes, nama_file)
    sheet_names = list(sheets.keys())

    # Pilih sheet terbaik (cari sheet yang punya kolom tahun lebar atau kolom wajib terbanyak)
    sheet_utama = sheet_names[0]
    sheet_adhk_pair: str | None = None
    for sname in sheet_names:
        low_s = sname.lower()
        if "adhb" in low_s or "berlaku" in low_s:
            sheet_utama = sname
        elif "adhk" in low_s or "konstan" in low_s:
            sheet_adhk_pair = sname

    df_awal = sheets[sheet_utama]
    kol_wide = deteksi_kolom_tahun_lebar(list(df_awal.columns))
    format_tabel = "Format panjang (Long/Tidy)"

    if len(kol_wide) >= 2:
        format_tabel = f"Format lebar ala BPS ({len(kol_wide)} kolom tahun)"
        df_adhk_wide = None
        if file_kedua_bytes is not None and nama_file_kedua:
            sh2 = baca_file_ke_sheets(file_kedua_bytes, nama_file_kedua)
            df_adhk_wide = sh2[list(sh2.keys())[0]]
        elif sheet_adhk_pair and sheet_adhk_pair != sheet_utama:
            df_adhk_wide = sheets[sheet_adhk_pair]
        raw_prepared = gabung_tabel_wide_adhb_adhk(df_awal, df_adhk_wide)
    else:
        raw_prepared = df_awal.copy()

    mapping = deteksi_mapping_kolom(list(raw_prepared.columns))
    metode = deteksi_rekomendasi_metode(mapping)

    # Deteksi satuan otomatis dari nama kolom + nama sheet + nama file
    teks_petunjuk = " ".join([nama_file, sheet_utama] + [str(c) for c in raw_prepared.columns])
    satuan_terdeteksi = _tebak_satuan_dari_teks(teks_petunjuk)
    if metode == "produksi_harga":
        satuan_terdeteksi = "Rupiah"

    # Jika butuh indeks harga tetapi tidak ada di file, bangun indeks otomatis dari asumsi inflasi
    indeks_map: dict[int, float] = {}
    catatan_otomatis: list[str] = []
    if metode in ("deflasi_dari_adhb", "reflasi_dari_adhk", "ntb_output_biaya", "pendekatan_biaya") and mapping.get("indeks_harga") is None:
        col_t = mapping.get("tahun")
        if col_t and col_t in raw_prepared.columns:
            thn_list = sorted(pd.to_numeric(raw_prepared[col_t], errors="coerce").dropna().astype(int).unique().tolist())
            if thn_list:
                span_min = min(min(thn_list), tahun_dasar)
                span_max = max(max(thn_list), tahun_dasar)
                indeks_map = bangun_indeks_dari_inflasi(
                    thn_list,
                    {t: asumsi_inflasi_pct for t in range(span_min, span_max + 1)},
                    tahun_dasar,
                )
                catatan_otomatis.append(
                    f"Kolom indeks harga tidak ditemukan; sistem membangun indeks deflator otomatis "
                    f"(asumsi inflasi {asumsi_inflasi_pct:.1f}%/tahun, TD {tahun_dasar}=100)."
                )

    clean_df, audit_df = proses_data_mentah(
        raw_prepared,
        mapping,
        metode_hitung=metode,
        metode_adhk_produksi="revaluasi",
        indeks_harga_map=indeks_map,
        tahun_dasar=tahun_dasar,
        buang_baris_total=True,
        format_angka="Otomatis",
    )

    hasil_calc = hitung_metrik_berjenjang(clean_df) if not clean_df.empty else None
    wilayah_auto = _tebak_wilayah_dari_nama_file(nama_file)
    thn_vals = sorted(clean_df["tahun"].unique().tolist()) if not clean_df.empty else []
    rentang = f"{thn_vals[0]}–{thn_vals[-1]}" if len(thn_vals) >= 2 else (str(thn_vals[0]) if thn_vals else "—")

    return {
        "valid": (not clean_df.empty) and (hasil_calc is not None),
        "judul_auto": f"{wilayah_auto} ({rentang})" if rentang != "—" else f"Import {nama_file}",
        "wilayah_auto": wilayah_auto,
        "format_tabel": format_tabel,
        "satuan_auto": satuan_terdeteksi,
        "metode_auto": metode,
        "metode_label": METODE_OPTIONS[metode]["label"],
        "mapping": mapping,
        "indeks_map": indeks_map,
        "raw_df": raw_prepared,
        "clean_df": clean_df,
        "audit_df": audit_df,
        "hasil_calc": hasil_calc,
        "rentang_tahun": rentang,
        "catatan_otomatis": catatan_otomatis,
        "sheet_utama": sheet_utama,
        "sheet_names": sheet_names,
    }
