"""
Mesin Derivasi / Kalkulator ADHB & ADHK Otomatis dari Data Mentah.

Digunakan ketika file/data yang diimpor pengguna BELUM memiliki kolom ADHB dan/atau ADHK
secara langsung. Mengikuti 3 pendekatan dan 3 metode konstan resmi BPS (BAB II):
1. Langsung (ADHB & ADHK sudah tersedia)
2. Pendekatan Produksi (Volume × Harga − Konsumsi Antara, atau × Rasio NTB)
   dengan opsi ADHK: Revaluasi (Q_t × P_0), Ekstrapolasi (ADHK_0 × Indeks Produksi),
   atau Deflasi (ADHB_t / Indeks Harga × 100)
3. Deflasi dari ADHB (memakai kolom Indeks Harga atau asumsi inflasi/indeks tahunan)
4. Reflasi dari ADHK (memakai kolom Indeks Harga atau asumsi inflasi/indeks tahunan)
5. Nilai Tambah Bruto (Output − Konsumsi Antara)
6. Pendekatan Pendapatan / Biaya (Upah + Surplus Usaha + Penyusutan + Pajak Neto,
   atau Tenaga Kerja × Output per Tenaga Kerja)
"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd


METODE_OPTIONS: dict[str, dict[str, str]] = {
    "direct": {
        "label": "Langsung (ADHB & ADHK sudah ada)",
        "desc": "Data mentah sudah mencantumkan nilai ADHB dan ADHK sehingga langsung dibersihkan dan dihitung.",
        "formula": "ADHB = nilai ADHB sumber | ADHK = nilai ADHK sumber",
    },
    "deflasi_dari_adhb": {
        "label": "Deflasi dari ADHB (hanya ada ADHB / nominal)",
        "desc": "Menurunkan ADHK dengan membagi ADHB terhadap indeks harga (IHK / IHP / IHPB / Deflator, tahun dasar = 100).",
        "formula": "ADHK_t = (ADHB_t / Indeks_Harga_t) × 100",
    },
    "reflasi_dari_adhk": {
        "label": "Reflasi dari ADHK (hanya ada ADHK / riil)",
        "desc": "Menurunkan ADHB dengan mengalikan ADHK terhadap indeks harga / IHI (tahun dasar = 100).",
        "formula": "ADHB_t = ADHK_t × (Indeks_Harga_t / 100)",
    },
    "produksi_harga": {
        "label": "Pendekatan produksi (Volume × Harga)",
        "desc": "Menghitung Output dari volume × harga berlaku, lalu mengurangi konsumsi antara (atau dikali rasio NTB). ADHK dihitung via Revaluasi, Ekstrapolasi, atau Deflasi.",
        "formula": "ADHB = (Q_t × P_t) − KA (atau × Rasio NTB) | ADHK = Q_t × P_0 (Revaluasi)",
    },
    "ntb_output_biaya": {
        "label": "Output − Konsumsi Antara (NTB)",
        "desc": "Menghitung nilai tambah bruto langsung dari selisih output dan biaya/konsumsi antara.",
        "formula": "ADHB = Output_ADHB − KA_ADHB | ADHK = Output_ADHK − KA_ADHK (atau deflasi)",
    },
    "pendekatan_biaya": {
        "label": "Pendekatan pendapatan / biaya (Upah + Laba + Penyusutan + Pajak)",
        "desc": "Cocok untuk sektor jasa pemerintah, sampah/limbah, badan internasional, atau jasa perorangan.",
        "formula": "ADHB = Upah + Surplus + Penyusutan + Pajak Neto | ADHK = ADHB / Indeks × 100",
    },
}


def bangun_indeks_dari_inflasi(
    tahun_list: list[int],
    inflasi_tahunan_pct: dict[int, float],
    tahun_dasar: int,
) -> dict[int, float]:
    """
    Bangun tabel indeks harga kumulatif (tahun_dasar = 100.0) dari laju inflasi tahunan (%).
    Berjalan maju (> tahun_dasar) dan mundur (< tahun_dasar).
    Contoh: tahun_dasar=2020 (100.0), inflasi 2021=2% -> 102.0, inflasi 2022=5% -> 107.1.
    """
    all_years = sorted(set(int(t) for t in tahun_list) | {int(tahun_dasar)})
    # Isi tahun yang hilang di antara min..max supaya rantai inflasi tidak terputus
    if all_years:
        span = list(range(min(all_years), max(all_years) + 1))
    else:
        return {}

    indeks: dict[int, float] = {int(tahun_dasar): 100.0}
    # Maju
    for t in span:
        if t > tahun_dasar:
            inf = float(inflasi_tahunan_pct.get(t, 0.0)) / 100.0
            prev = indeks.get(t - 1, 100.0)
            indeks[t] = round(prev * (1.0 + inf), 4)
    # Mundur
    for t in reversed(span):
        if t < tahun_dasar:
            inf_next = float(inflasi_tahunan_pct.get(t + 1, 0.0)) / 100.0
            nxt = indeks.get(t + 1, 100.0)
            pembagi = 1.0 + inf_next
            indeks[t] = round(nxt / pembagi if pembagi != 0 else nxt, 4)

    return {t: indeks[t] for t in sorted(set(int(y) for y in tahun_list)) if t in indeks}


def deteksi_rekomendasi_metode(mapping: dict[str, str | None]) -> str:
    """Rekomendasikan metode perhitungan ADHB/ADHK terbaik dari kolom yang terdeteksi."""
    has_adhb = mapping.get("adhb") is not None
    has_adhk = mapping.get("adhk") is not None
    has_vol = mapping.get("volume") is not None
    has_harga = mapping.get("harga_berlaku") is not None
    has_output = mapping.get("output") is not None
    has_ka = mapping.get("konsumsi_antara") is not None
    has_upah = mapping.get("belanja_pegawai") is not None

    if has_adhb and has_adhk:
        return "direct"
    if has_adhb and not has_adhk:
        return "deflasi_dari_adhb"
    if has_adhk and not has_adhb:
        return "reflasi_dari_adhk"
    if has_vol and has_harga:
        return "produksi_harga"
    if has_output and has_ka:
        return "ntb_output_biaya"
    if has_upah or mapping.get("jumlah_tenaga_kerja") is not None:
        return "pendekatan_biaya"
    return "direct"


def hitung_adhb_adhk_baris(
    *,
    metode: str,
    adhb_raw: float = np.nan,
    adhk_raw: float = np.nan,
    volume: float = np.nan,
    harga_berlaku: float = np.nan,
    harga_dasar: float = np.nan,
    output_val: float = np.nan,
    output_adhk: float = np.nan,
    konsumsi_antara: float = np.nan,
    konsumsi_antara_adhk: float = np.nan,
    rasio_ntb: float = 1.0,
    indeks_harga: float = np.nan,
    indeks_produksi: float = np.nan,
    adhk_basis_awal: float = np.nan,
    metode_adhk_produksi: str = "revaluasi",
    belanja_pegawai: float = np.nan,
    surplus_usaha: float = np.nan,
    penyusutan: float = np.nan,
    pajak_neto: float = np.nan,
    jumlah_tenaga_kerja: float = np.nan,
    output_per_tk: float = np.nan,
) -> tuple[float, float, str]:
    """
    Hitung pasangan (ADHB, ADHK, label_metode) untuk satu baris data mentah.
    Mengembalikan (np.nan, np.nan, alasan) bila komponen wajib tidak mencukupi.
    """
    def _num(x: float, default: float = 0.0) -> float:
        return default if (x is None or np.isnan(x)) else float(x)

    if metode == "direct":
        if np.isnan(adhb_raw) or np.isnan(adhk_raw):
            return np.nan, np.nan, "ADHB/ADHK sumber kosong"
        return float(adhb_raw), float(adhk_raw), "Langsung dari data sumber"

    if metode == "deflasi_dari_adhb":
        if np.isnan(adhb_raw):
            return np.nan, np.nan, "ADHB kosong"
        if np.isnan(indeks_harga) or indeks_harga <= 0:
            return np.nan, np.nan, "Indeks harga tidak tersedia / <= 0"
        adhk_calc = (float(adhb_raw) / float(indeks_harga)) * 100.0
        return float(adhb_raw), float(adhk_calc), "Hitung: Deflasi dari ADHB"

    if metode == "reflasi_dari_adhk":
        if np.isnan(adhk_raw):
            return np.nan, np.nan, "ADHK kosong"
        if np.isnan(indeks_harga) or indeks_harga <= 0:
            return np.nan, np.nan, "Indeks harga tidak tersedia / <= 0"
        adhb_calc = float(adhk_raw) * (float(indeks_harga) / 100.0)
        return float(adhb_calc), float(adhk_raw), "Hitung: Reflasi dari ADHK"

    if metode == "produksi_harga":
        if np.isnan(volume) or np.isnan(harga_berlaku):
            return np.nan, np.nan, "Volume atau harga berlaku kosong"
        out_berlaku = float(volume) * float(harga_berlaku)
        r_ntb = float(rasio_ntb) if (rasio_ntb is not None and not np.isnan(rasio_ntb) and rasio_ntb > 0) else 1.0
        if not np.isnan(konsumsi_antara):
            adhb_calc = out_berlaku - float(konsumsi_antara)
        else:
            adhb_calc = out_berlaku * r_ntb

        if metode_adhk_produksi == "revaluasi":
            if np.isnan(harga_dasar):
                return np.nan, np.nan, "Harga tahun dasar (P0) kosong untuk revaluasi"
            out_konstan = float(volume) * float(harga_dasar)
            if not np.isnan(konsumsi_antara_adhk):
                adhk_calc = out_konstan - float(konsumsi_antara_adhk)
            else:
                adhk_calc = out_konstan * r_ntb
            return float(adhb_calc), float(adhk_calc), "Hitung: Produksi + Revaluasi"

        if metode_adhk_produksi == "ekstrapolasi":
            if not np.isnan(adhk_basis_awal) and not np.isnan(indeks_produksi):
                adhk_calc = float(adhk_basis_awal) * (float(indeks_produksi) / 100.0)
                return float(adhb_calc), float(adhk_calc), "Hitung: Produksi + Ekstrapolasi"
            return np.nan, np.nan, "ADHK tahun dasar / indeks produksi kosong"

        # fallback deflasi
        if np.isnan(indeks_harga) or indeks_harga <= 0:
            return np.nan, np.nan, "Indeks harga kosong untuk deflasi ADHK"
        adhk_calc = (adhb_calc / float(indeks_harga)) * 100.0
        return float(adhb_calc), float(adhk_calc), "Hitung: Produksi + Deflasi"

    if metode == "ntb_output_biaya":
        if np.isnan(output_val):
            return np.nan, np.nan, "Output berlaku kosong"
        ka = _num(konsumsi_antara, 0.0)
        if np.isnan(konsumsi_antara):
            r_ntb = float(rasio_ntb) if (rasio_ntb is not None and not np.isnan(rasio_ntb) and rasio_ntb > 0) else 1.0
            adhb_calc = float(output_val) * r_ntb
        else:
            adhb_calc = float(output_val) - ka

        if not np.isnan(output_adhk):
            if not np.isnan(konsumsi_antara_adhk):
                adhk_calc = float(output_adhk) - float(konsumsi_antara_adhk)
            else:
                r_ntb = float(rasio_ntb) if (rasio_ntb is not None and not np.isnan(rasio_ntb) and rasio_ntb > 0) else 1.0
                adhk_calc = float(output_adhk) * r_ntb
            return float(adhb_calc), float(adhk_calc), "Hitung: NTB (Output − KA)"

        if np.isnan(indeks_harga) or indeks_harga <= 0:
            return np.nan, np.nan, "Output ADHK maupun indeks harga tidak tersedia"
        adhk_calc = (adhb_calc / float(indeks_harga)) * 100.0
        return float(adhb_calc), float(adhk_calc), "Hitung: NTB + Deflasi"

    if metode == "pendekatan_biaya":
        r_ntb = float(rasio_ntb) if (rasio_ntb is not None and not np.isnan(rasio_ntb) and rasio_ntb > 0) else 1.0
        ada_komponen = any(not np.isnan(x) for x in (belanja_pegawai, surplus_usaha, penyusutan, pajak_neto))
        if ada_komponen:
            adhb_calc = _num(belanja_pegawai) + _num(surplus_usaha) + _num(penyusutan) + _num(pajak_neto)
        elif not np.isnan(jumlah_tenaga_kerja) and not np.isnan(output_per_tk):
            adhb_calc = float(jumlah_tenaga_kerja) * float(output_per_tk) * r_ntb
        else:
            return np.nan, np.nan, "Komponen biaya/pendapatan atau tenaga kerja kosong"

        if not np.isnan(indeks_harga) and indeks_harga > 0:
            adhk_calc = (adhb_calc / float(indeks_harga)) * 100.0
            return float(adhb_calc), float(adhk_calc), "Hitung: Pendapatan/Biaya + Deflasi"
        if not np.isnan(adhk_basis_awal) and not np.isnan(indeks_produksi):
            adhk_calc = float(adhk_basis_awal) * (float(indeks_produksi) / 100.0)
            return float(adhb_calc), float(adhk_calc), "Hitung: Pendapatan/Biaya + Ekstrapolasi"
        return np.nan, np.nan, "Indeks harga/ekstrapolator kosong untuk ADHK"

    return np.nan, np.nan, f"Metode '{metode}' tidak dikenal"


def hitung_kalkulator_mandiri(
    *,
    metode: str,
    params: dict[str, float],
) -> dict[str, Any]:
    """
    Kalkulator interaktif satu skenario untuk menunjukkan langkah rumus ADHB & ADHK
    secara transparan kepada pengguna.
    """
    langkah: list[str] = []
    adhb_val = np.nan
    adhk_val = np.nan
    catatan = ""

    if metode == "revaluasi":
        q = params["volume"]
        p_t = params["harga_berlaku"]
        p_0 = params["harga_dasar"]
        r = params.get("rasio_ntb", 1.0)
        out_b = q * p_t
        out_k = q * p_0
        adhb_val = out_b * r
        adhk_val = out_k * r
        langkah = [
            f"Output ADHB = {q:,.2f} × {p_t:,.2f} = **{out_b:,.2f}**",
            f"NTB ADHB = Output ADHB × Rasio NTB ({r:.4f}) = **{adhb_val:,.2f}**",
            f"Output ADHK = {q:,.2f} × {p_0:,.2f} (harga tahun dasar) = **{out_k:,.2f}**",
            f"NTB ADHK = Output ADHK × Rasio NTB ({r:.4f}) = **{adhk_val:,.2f}**",
        ]
        catatan = "Umum dipakai BPS pada Sektor A (Pertanian), B (Migas/Batubara), D (Listrik/Gas), dan I (Akomodasi)."

    elif metode == "ekstrapolasi":
        adhk_0 = params["adhk_basis"]
        idx_q = params["indeks_produksi"]
        idx_p = params["indeks_harga"]
        adhk_val = adhk_0 * (idx_q / 100.0)
        adhb_val = adhk_val * (idx_p / 100.0)
        langkah = [
            f"ADHK_t = ADHK_0 ({adhk_0:,.2f}) × (Indeks Produksi {idx_q:,.2f} / 100) = **{adhk_val:,.2f}**",
            f"ADHB_t = ADHK_t ({adhk_val:,.2f}) × (Indeks Harga {idx_p:,.2f} / 100) = **{adhb_val:,.2f}**",
        ]
        catatan = "Umum dipakai BPS pada Sektor C (Industri Non-Migas), H (Angkutan), L (Real Estat), dan O (Pemerintahan)."

    elif metode == "deflasi":
        adhb_in = params["adhb"]
        idx_p = params["indeks_harga"]
        adhb_val = adhb_in
        adhk_val = (adhb_in / idx_p) * 100.0 if idx_p > 0 else np.nan
        langkah = [
            f"ADHB_t (nilai nominal sumber) = **{adhb_val:,.2f}**",
            f"ADHK_t = ({adhb_in:,.2f} / Indeks Harga {idx_p:,.2f}) × 100 = **{adhk_val:,.2f}**",
        ]
        catatan = "Umum dipakai BPS pada Sektor F (Konstruksi/IHPB), G (Reparasi), I (Makan Minum), J (Infokom), K (Keuangan), dan R–U."

    elif metode == "ntb":
        out_b = params["output_adhb"]
        ka_b = params["konsumsi_antara_adhb"]
        idx_p = params["indeks_harga"]
        adhb_val = out_b - ka_b
        if params.get("pakai_ka_konstan", 0.0) == 1.0:
            out_k = params["output_adhk"]
            ka_k = params["konsumsi_antara_adhk"]
            adhk_val = out_k - ka_k
            langkah = [
                f"NTB ADHB = Output ({out_b:,.2f}) − Konsumsi Antara ({ka_b:,.2f}) = **{adhb_val:,.2f}**",
                f"NTB ADHK = Output Konstan ({out_k:,.2f}) − KA Konstan ({ka_k:,.2f}) = **{adhk_val:,.2f}**",
            ]
        else:
            adhk_val = (adhb_val / idx_p) * 100.0 if idx_p > 0 else np.nan
            langkah = [
                f"NTB ADHB = Output ({out_b:,.2f}) − Konsumsi Antara ({ka_b:,.2f}) = **{adhb_val:,.2f}**",
                f"NTB ADHK = ({adhb_val:,.2f} / Indeks Harga {idx_p:,.2f}) × 100 = **{adhk_val:,.2f}**",
            ]
        catatan = "Definisi dasar nilai tambah bruto (NTB): Output dikurangi seluruh biaya/konsumsi antara."

    elif metode == "biaya":
        upah = params["belanja_pegawai"]
        surplus = params["surplus_usaha"]
        dep = params["penyusutan"]
        pajak = params["pajak_neto"]
        idx_p = params["indeks_harga"]
        adhb_val = upah + surplus + dep + pajak
        adhk_val = (adhb_val / idx_p) * 100.0 if idx_p > 0 else np.nan
        langkah = [
            f"ADHB_t = Upah ({upah:,.2f}) + Surplus ({surplus:,.2f}) + Penyusutan ({dep:,.2f}) + Pajak Neto ({pajak:,.2f}) = **{adhb_val:,.2f}**",
            f"ADHK_t = ({adhb_val:,.2f} / Indeks Harga {idx_p:,.2f}) × 100 = **{adhk_val:,.2f}**",
        ]
        catatan = "Digunakan BPS untuk Administrasi Pemerintahan (O), Pengelolaan Sampah (E), dan Badan Internasional (U)."

    ihi = (adhb_val / adhk_val) * 100.0 if (not np.isnan(adhb_val) and not np.isnan(adhk_val) and adhk_val != 0) else np.nan
    return {
        "adhb": adhb_val,
        "adhk": adhk_val,
        "ihi": ihi,
        "langkah": langkah,
        "catatan": catatan,
    }


def normalisasi_tahun_tabel_asumsi(df: pd.DataFrame) -> dict[int, float]:
    """Ambil dict {tahun: indeks_harga} dari dataframe editor asumsi indeks."""
    hasil: dict[int, float] = {}
    if df is None or df.empty:
        return hasil
    for _, row in df.iterrows():
        t = pd.to_numeric(row.get("tahun"), errors="coerce")
        idx = pd.to_numeric(row.get("indeks_harga"), errors="coerce")
        if pd.notna(t) and pd.notna(idx) and float(idx) > 0:
            hasil[int(t)] = float(idx)
    return hasil
