"""
Modul Pengambilan Data Eksternal Resmi (tanpa scraping / tanpa bypass CAPTCHA).

Sumber yang didukung:
1. World Bank Open Data API (gratis, tanpa API key):
   Indikator PDB/PDRB Indonesia berdasarkan sektor luas (Pertanian, Industri/Manufaktur,
   Jasa, Total PDB) harga berlaku & harga konstan + jumlah penduduk.
2. BPS WebAPI Resmi (https://webapi.bps.go.id/v1/api/):
   Memerlukan API Key gratis milik pengguna dari https://webapi.bps.go.id/developer/
   untuk mencari & menarik tabel statistik dinamis per domain (Nasional/Provinsi/Kab-Kota).
3. Tautan URL Publik CSV / Excel (.xlsx):
   Untuk portal Satu Data Indonesia / Open Data daerah / GitHub raw CSV.
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import re
import time
from typing import Any
from urllib.parse import quote, urlparse

import pandas as pd
import requests

from utils.pdrb_engine import baca_file_ke_sheets

DEFAULT_TIMEOUT = 30
WB_TIMEOUT = 35
HTTP_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0 Safari/537.36",
    "Accept": "application/json, text/plain, */*",
}


def _samarkan_api_key(teks: str, api_key: str = "") -> str:
    """Samarkan API Key BPS agar tidak pernah bocor di pesan error atau log."""
    hasil = str(teks or "")
    key_clean = str(api_key or "").strip()
    if key_clean:
        hasil = hasil.replace(key_clean, "***")
    hasil = re.sub(r"/key/[^/\s]+", "/key/***", hasil)
    return hasil

# Indikator World Bank untuk Indonesia (nilai dalam USD / harga konstan 2015 USD)
WB_SEKTOR_INDICATORS: list[dict[str, str]] = [
    {
        "kode": "A",
        "nama": "Pertanian, Kehutanan, dan Perikanan",
        "adhb_ind": "NV.AGR.TOTL.CD",
        "adhk_ind": "NV.AGR.TOTL.KD",
    },
    {
        "kode": "C",
        "nama": "Industri Pengolahan (Manufaktur)",
        "adhb_ind": "NV.IND.MANF.CD",
        "adhk_ind": "NV.IND.MANF.KD",
    },
    {
        "kode": "B",
        "nama": "Industri Lainnya (Tambang, Listrik, Air, Konstruksi)*",
        "adhb_ind": "NV.IND.TOTL.CD",
        "adhk_ind": "NV.IND.TOTL.KD",
    },
    {
        "kode": "G",
        "nama": "Sektor Jasa (Agregat Tersier)*",
        "adhb_ind": "NV.SRV.TOTL.CD",
        "adhk_ind": "NV.SRV.TOTL.KD",
    },
]

WB_POP_INDICATOR = "SP.POP.TOTL"


def _wb_fetch_series(country: str, indicator: str, tahun_mulai: int, tahun_akhir: int) -> dict[int, float]:
    url = f"https://api.worldbank.org/v2/country/{quote(country)}/indicator/{quote(indicator)}"
    params = {
        "format": "json",
        "date": f"{tahun_mulai}:{tahun_akhir}",
        "per_page": 100,
    }
    last_err: Exception | None = None
    payload: Any = None
    for attempt in range(2):
        try:
            resp = requests.get(url, params=params, headers=HTTP_HEADERS, timeout=WB_TIMEOUT)
            resp.raise_for_status()
            payload = resp.json()
            last_err = None
            break
        except requests.exceptions.Timeout as err:
            last_err = ValueError("Koneksi ke World Bank Open Data API habis waktu (timeout). Coba lagi beberapa saat.")
            if attempt == 0:
                time.sleep(0.8)
                continue
        except requests.exceptions.HTTPError as err:
            code = err.response.status_code if err.response is not None else "tidak diketahui"
            if err.response is not None and err.response.status_code >= 500 and attempt == 0:
                time.sleep(0.8)
                continue
            raise ValueError(f"World Bank Open Data API menolak permintaan (HTTP {code}) untuk kode negara '{country}'.") from err
        except requests.exceptions.RequestException as err:
            raise ValueError(f"Gagal terhubung ke World Bank Open Data API: {err}") from err
        except ValueError as err:
            raise ValueError("Respons dari World Bank Open Data API tidak berformat JSON yang valid.") from err

    if last_err is not None:
        raise last_err

    if isinstance(payload, list) and len(payload) == 1 and isinstance(payload[0], dict) and "message" in payload[0]:
        raise ValueError(
            f"Kode negara '{country}' tidak dikenali oleh World Bank API. Gunakan kode ISO-3 yang valid (mis. IDN, MYS, SGP)."
        )
    if not isinstance(payload, list) or len(payload) < 2 or not payload[1]:
        return {}
    hasil: dict[int, float] = {}
    for item in payload[1]:
        yr = item.get("date")
        val = item.get("value")
        if yr and val is not None:
            hasil[int(yr)] = float(val)
    return hasil


def ambil_data_world_bank(
    country_code: str = "IDN",
    tahun_mulai: int = 2019,
    tahun_akhir: int = 2024,
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """
    Tarik PDB sektoral dari World Bank Open Data API (USD) secara paralel dengan retry otomatis.
    Catatan: Nilai 'Industri Lainnya' dihitung sebagai (Total Industri − Manufaktur)
    agar tidak terjadi penghitungan ganda.
    """
    kode_negara = country_code.strip().upper()
    if not kode_negara:
        raise ValueError("Kode negara ISO-3 belum diisi (contoh: IDN).")
    if tahun_mulai > tahun_akhir:
        raise ValueError("Tahun mulai tidak boleh lebih besar dari tahun akhir.")

    # Tarik seluruh indikator secara paralel agar 5-6x lebih cepat & tidak mudah timeout
    tasks: list[tuple[str, str, str]] = [("POP", "pop", WB_POP_INDICATOR)]
    for item in WB_SEKTOR_INDICATORS:
        tasks.append((item["kode"], "adhb", item["adhb_ind"]))
        tasks.append((item["kode"], "adhk", item["adhk_ind"]))

    fetched: dict[tuple[str, str], dict[int, float]] = {}
    with ThreadPoolExecutor(max_workers=6) as pool:
        fut_map = {
            pool.submit(_wb_fetch_series, kode_negara, ind, tahun_mulai, tahun_akhir): (kode, kind)
            for kode, kind, ind in tasks
        }
        for fut, (kode, kind) in fut_map.items():
            try:
                fetched[(kode, kind)] = fut.result()
            except ValueError:
                if kode == "POP":
                    fetched[(kode, kind)] = {}  # Penduduk bersifat opsional
                else:
                    raise

    pop_map = fetched.get(("POP", "pop"), {})
    data_map: dict[str, dict[str, dict[int, float]]] = {
        item["kode"]: {
            "adhb": fetched.get((item["kode"], "adhb"), {}),
            "adhk": fetched.get((item["kode"], "adhk"), {}),
        }
        for item in WB_SEKTOR_INDICATORS
    }

    # Hindari double-counting Industri (NV.IND.TOTL sudah termasuk NV.IND.MANF)
    all_years = sorted(
        {
            y
            for d in data_map.values()
            for y in list(d["adhb"].keys()) + list(d["adhk"].keys())
        }
    )
    if not all_years:
        raise ValueError(
            f"World Bank tidak mengembalikan data untuk negara '{country_code}' ({tahun_mulai}–{tahun_akhir})."
        )

    rows: list[dict[str, Any]] = []
    for y in all_years:
        manf_b = data_map["C"]["adhb"].get(y)
        manf_k = data_map["C"]["adhk"].get(y)
        ind_tot_b = data_map["B"]["adhb"].get(y)
        ind_tot_k = data_map["B"]["adhk"].get(y)

        for item in WB_SEKTOR_INDICATORS:
            kode = item["kode"]
            val_b = data_map[kode]["adhb"].get(y)
            val_k = data_map[kode]["adhk"].get(y)
            if kode == "B" and val_b is not None and manf_b is not None:
                val_b = max(val_b - manf_b, 0.0)
            if kode == "B" and val_k is not None and manf_k is not None:
                val_k = max(val_k - manf_k, 0.0)
            if val_b is None or val_k is None:
                continue
            rows.append(
                {
                    "tahun": y,
                    "kode_kategori": kode,
                    "subsektor": item["nama"],
                    "adhb": round(val_b / 1_000_000.0, 2),  # dalam Juta USD
                    "adhk": round(val_k / 1_000_000.0, 2),
                    "penduduk": pop_map.get(y),
                    "status_angka": "Tetap",
                }
            )

    df = pd.DataFrame(rows)
    meta = {
        "sumber_detail": f"World Bank Open Data API ({country_code}, {tahun_mulai}–{tahun_akhir}) — dalam Juta USD (TD 2015)",
        "wilayah": f"World Bank — {country_code} (Makro Nasional, Juta USD)",
        "satuan_input": "Juta Rp",  # skala 10^6 agar pembulatan Ribu/Juta/Miliar/Triliun tetap konsisten
        "catatan_mata_uang": "Perhatian: angka dari World Bank bersatuan Juta USD (harga konstan 2015). Label Rp pada format skala tetap mengikuti faktor 10⁶.",
        "tahun_dasar": 2015,
    }
    return df, meta


def cari_variabel_bps(api_key: str, domain: str = "0000", keyword: str = "PDRB") -> pd.DataFrame:
    """
    Cari daftar variabel/tabel statistik dari BPS WebAPI resmi.
    Dokumentasi: https://webapi.bps.go.id/developer/
    """
    key = api_key.strip()
    dom = domain.strip()
    kw = keyword.strip()
    if not key:
        raise ValueError("API Key BPS WebAPI belum diisi.")
    if not dom:
        raise ValueError("Kode domain BPS belum diisi (contoh: 0000, 3200, 3214).")

    params_var: dict[str, str] = {"model": "var", "lang": "ind", "domain": dom, "key": key}
    if kw:
        params_var["keyword"] = kw

    try:
        resp = requests.get("https://webapi.bps.go.id/v1/api/list", params=params_var, headers=HTTP_HEADERS, timeout=DEFAULT_TIMEOUT)
        if resp.status_code in (400, 404):
            if kw:
                kw_enc = quote(kw, safe="")
                url_fb = f"https://webapi.bps.go.id/v1/api/list/model/var/lang/ind/domain/{dom}/keyword/{kw_enc}/key/{key}/"
            else:
                url_fb = f"https://webapi.bps.go.id/v1/api/list/model/var/lang/ind/domain/{dom}/key/{key}/"
            resp = requests.get(url_fb, headers=HTTP_HEADERS, timeout=DEFAULT_TIMEOUT)
        resp.raise_for_status()
        payload = resp.json()
    except requests.exceptions.Timeout as err:
        raise ValueError("Koneksi ke BPS WebAPI habis waktu (timeout). Coba lagi beberapa saat.") from err
    except requests.exceptions.RequestException as err:
        raise ValueError(_samarkan_api_key(f"Gagal menghubungi BPS WebAPI: {err}", key)) from err
    except ValueError as err:
        raise ValueError("Respons dari BPS WebAPI tidak berformat JSON yang valid.") from err

    if payload.get("status") != "OK":
        pesan = _samarkan_api_key(str(payload.get("message") or "BPS WebAPI mengembalikan status bukan OK."), key)
        raise ValueError(pesan)

    if payload.get("data-availability") != "available":
        return pd.DataFrame(columns=["var_id", "title", "subj", "unit", "last_update"])

    data_block = payload.get("data", [])
    items = data_block[1] if isinstance(data_block, list) and len(data_block) >= 2 and isinstance(data_block[1], list) else []
    rows = [
        {
            "var_id": it.get("var_id"),
            "title": it.get("title"),
            "subj": it.get("subj"),
            "unit": it.get("unit"),
            "last_update": it.get("upd"),
        }
        for it in items
    ]
    df = pd.DataFrame(rows, columns=["var_id", "title", "subj", "unit", "last_update"])
    if df.empty:
        return df

    if kw:
        kw_low = kw.lower()
        title_s = df["title"].fillna("").astype(str).str.lower()
        subj_s = df["subj"].fillna("").astype(str).str.lower()
        cocok = title_s.str.contains(re.escape(kw_low), regex=True) | subj_s.str.contains(re.escape(kw_low), regex=True)
        if cocok.any():
            df = df[cocok].copy()

    title_rank = df["title"].fillna("").astype(str).str.lower()
    df["_prio"] = 2
    df.loc[title_rank.str.contains("pdrb", regex=False), "_prio"] = 1
    df.loc[title_rank.str.contains("lapangan usaha", regex=False), "_prio"] = 0
    df = df.sort_values(by="_prio", kind="mergesort").drop(columns=["_prio"]).reset_index(drop=True)
    return df


def _deteksi_satuan_bps(unit_str: str) -> str:
    low = str(unit_str or "").lower()
    if "triliun" in low or "trillion" in low:
        return "Triliun Rp"
    if "miliar" in low or "milyar" in low or "billion" in low:
        return "Miliar Rp"
    if "juta" in low or "million" in low:
        return "Juta Rp"
    if "ribu" in low or "thousand" in low:
        return "Ribu Rp"
    return "Juta Rp"


# Kurva referensi Indeks Harga Implisit (IHI) Indonesia (TD 2010 = 100) untuk derivasi otomatis bila
# tabel eksternal hanya memuat satu seri harga (ADHB saja atau ADHK saja).
IHI_REFERENSI_ID: dict[int, float] = {
    2010: 100.0,
    2011: 107.5,
    2012: 111.5,
    2013: 117.1,
    2014: 123.4,
    2015: 128.3,
    2016: 131.5,
    2017: 137.1,
    2018: 142.3,
    2019: 144.6,
    2020: 144.0,
    2021: 152.6,
    2022: 167.2,
    2023: 169.8,
    2024: 173.5,
    2025: 177.8,
    2026: 182.2,
}


def bangun_ihi_otomatis_id(tahun_list: list[int], tahun_dasar: int = 2010) -> dict[int, float]:
    """Bangun peta indeks harga otomatis berbasis kurva IHI historis Indonesia (tanpa input manual)."""
    hasil: dict[int, float] = {}
    base_ref = IHI_REFERENSI_ID.get(tahun_dasar, 100.0)
    for t in sorted(set(int(y) for y in tahun_list)):
        if t in IHI_REFERENSI_ID:
            val = IHI_REFERENSI_ID[t]
        elif t > 2026:
            val = IHI_REFERENSI_ID[2026] * (1.025 ** (t - 2026))
        else:
            val = IHI_REFERENSI_ID[2010] / (1.03 ** (2010 - t))
        hasil[t] = round((val / base_ref) * 100.0, 2)
    return hasil


def ambil_data_bps_var(api_key: str, domain: str, var_id: str) -> tuple[pd.DataFrame, dict[str, Any]]:
    """
    Ambil isi data variabel dari BPS WebAPI resmi (model/data) dan analisis otomatis:
    - Deteksi satuan otomatis dari metadata BPS (Juta / Miliar / Triliun Rupiah)
    - Deteksi otomatis apakah turvar memuat ADHB + ADHK sekaligus (langsung pivot)
    - Pilih periode Tahunan (atau agregasi triwulan) agar tidak ganda
    - Siapkan metode derivasi otomatis jika hanya ada satu seri harga
    """
    key = api_key.strip()
    dom = domain.strip()
    vid = str(var_id).strip()
    if not key:
        raise ValueError("API Key BPS WebAPI belum diisi.")
    if not dom or not vid:
        raise ValueError("Kode domain dan ID variabel BPS wajib diisi.")

    kandidat_urls = [
        f"https://webapi.bps.go.id/v1/api/list/model/data/lang/ind/domain/{dom}/var/{vid}/key/{key}",
        f"https://webapi.bps.go.id/v1/api/list/model/data/domain/{dom}/var/{vid}/key/{key}",
        f"https://webapi.bps.go.id/v1/api/list/model/data/lang/ind/domain/{dom}/var/{vid}/key/{key}/",
    ]

    resp: requests.Response | None = None
    try:
        for u in kandidat_urls:
            resp = requests.get(u, headers=HTTP_HEADERS, timeout=DEFAULT_TIMEOUT)
            if resp.status_code < 400:
                break

        # Beberapa tabel dinamis BPS mewajibkan parameter periode /th/{th_id}
        if resp is not None and resp.status_code in (400, 404):
            th_url = f"https://webapi.bps.go.id/v1/api/list/model/th/domain/{dom}/var/{vid}/key/{key}"
            th_resp = requests.get(th_url, headers=HTTP_HEADERS, timeout=DEFAULT_TIMEOUT)
            if th_resp.status_code < 400:
                th_json = th_resp.json()
                th_data = th_json.get("data", [])
                th_items = th_data[1] if isinstance(th_data, list) and len(th_data) >= 2 and isinstance(th_data[1], list) else []
                th_ids = [str(it.get("th_id")) for it in th_items if it.get("th_id") is not None]
                if th_ids:
                    # Ambil hingga 5 tahun terakhir agar tetap cepat & lengkap
                    th_param = ";".join(th_ids[-5:])
                    u_th = f"https://webapi.bps.go.id/v1/api/list/model/data/lang/ind/domain/{dom}/var/{vid}/th/{th_param}/key/{key}"
                    resp = requests.get(u_th, headers=HTTP_HEADERS, timeout=DEFAULT_TIMEOUT)
                    if resp.status_code >= 400:
                        u_th_single = f"https://webapi.bps.go.id/v1/api/list/model/data/lang/ind/domain/{dom}/var/{vid}/th/{th_ids[-1]}/key/{key}"
                        resp = requests.get(u_th_single, headers=HTTP_HEADERS, timeout=DEFAULT_TIMEOUT)
    except requests.exceptions.Timeout as err:
        raise ValueError("Koneksi ke BPS WebAPI habis waktu (timeout). Coba lagi beberapa saat.") from err
    except requests.exceptions.RequestException as err:
        raise ValueError(_samarkan_api_key(f"Gagal menghubungi BPS WebAPI: {err}", key)) from err

    if resp is None or resp.status_code >= 400:
        code = resp.status_code if resp is not None else "tidak diketahui"
        detail_txt = _samarkan_api_key((resp.text or "").strip()[:160], key) if resp is not None else ""
        extra = f" Detail: {detail_txt}" if detail_txt and "<html" not in detail_txt.lower() else ""
        raise ValueError(
            _samarkan_api_key(
                f"BPS WebAPI menolak permintaan (HTTP {code}) untuk domain {dom}, var {vid}. "
                f"Pastikan tabel tersebut tersedia dan merupakan data tabel dinamis BPS.{extra}",
                key,
            )
        )

    try:
        payload = resp.json()
    except ValueError as err:
        raise ValueError("Respons data dari BPS WebAPI tidak berformat JSON yang valid.") from err

    if payload.get("status") != "OK":
        pesan = _samarkan_api_key(str(payload.get("message") or "Gagal mengambil data variabel BPS."), key)
        raise ValueError(pesan)

    if payload.get("data-availability") != "available" or not payload.get("datacontent"):
        raise ValueError(
            f"Data untuk domain {dom}, var {vid} tidak tersedia di BPS WebAPI "
            f"(status: {payload.get('data-availability', 'tidak tersedia')}). "
            "Coba pilih tabel dinamis PDRB lain."
        )

    vervars = {str(v["val"]): str(v["label"]) for v in payload.get("vervar", [])}
    tahuns = {str(t["val"]): str(t["label"]) for t in payload.get("tahun", [])}
    turvars = {str(tv["val"]): str(tv["label"]) for tv in payload.get("turvar", [])}
    turtahuns = {str(tt["val"]): str(tt["label"]) for tt in payload.get("turtahun", [])}
    datacontent = payload.get("datacontent", {})
    var_info = (payload.get("var") or [{}])[0]
    judul_var = str(var_info.get("label") or f"BPS var {var_id}")
    unit_var = str(var_info.get("unit") or "")

    # Filter turtahun: jika ada "Tahunan", gunakan itu saja agar tidak double-count dengan Triwulan I-IV
    turtahun_pilihan = turtahuns if turtahuns else {"0": ""}
    tahunan_keys = {k: v for k, v in turtahun_pilihan.items() if "tahun" in v.lower()}
    if tahunan_keys:
        turtahun_pilihan = tahunan_keys

    raw_rows: list[dict[str, Any]] = []
    for k_ver, lbl_ver in vervars.items():
        for k_tur, lbl_tur in (turvars.items() if turvars else [("0", "")]):
            for k_thn, lbl_thn in tahuns.items():
                for k_tt, lbl_tt in turtahun_pilihan.items():
                    key_cand = f"{k_ver}{var_id}{k_tur}{k_thn}{k_tt}"
                    val = datacontent.get(key_cand)
                    if val is None:
                        continue
                    raw_rows.append(
                        {
                            "tahun": lbl_thn,
                            "subsektor": lbl_ver,
                            "turunan": lbl_tur,
                            "periode": lbl_tt,
                            "nilai": val,
                        }
                    )

    if not raw_rows:
        raise ValueError(
            "Respons BPS tidak memiliki datacontent yang dapat dipetakan otomatis. "
            "Coba pilih variabel PDRB lain (mis. PDRB Menurut Lapangan Usaha dalam Juta/Miliar Rupiah)."
        )

    raw_df = pd.DataFrame(raw_rows)
    # Cek apakah turvar memuat ADHB dan ADHK sekaligus
    tur_low = raw_df["turunan"].astype(str).str.lower()
    ada_berlaku = tur_low.str.contains("berlaku|adhb", regex=True).any()
    ada_konstan = tur_low.str.contains("konstan|adhk", regex=True).any()

    if ada_berlaku and ada_konstan:
        df_b = raw_df[tur_low.str.contains("berlaku|adhb", regex=True)].groupby(["tahun", "subsektor"], as_index=False)["nilai"].sum().rename(columns={"nilai": "adhb"})
        df_k = raw_df[tur_low.str.contains("konstan|adhk", regex=True)].groupby(["tahun", "subsektor"], as_index=False)["nilai"].sum().rename(columns={"nilai": "adhk"})
        df = df_b.merge(df_k, on=["tahun", "subsektor"], how="outer")
        metode_rekom = "direct"
        catatan_auto = "ADHB dan ADHK ditemukan langsung di tabel BPS (tidak perlu estimasi deflator)."
    else:
        agg_one = raw_df.groupby(["tahun", "subsektor"], as_index=False)["nilai"].sum()
        judul_low = judul_var.lower()
        if "konstan" in judul_low or "adhk" in judul_low or ada_konstan:
            df = agg_one.rename(columns={"nilai": "adhk"})
            metode_rekom = "reflasi_dari_adhk"
            catatan_auto = "Tabel BPS hanya memuat ADHK; ADHB diturunkan otomatis memakai kurva IHI historis Indonesia (TD 2010=100)."
        else:
            df = agg_one.rename(columns={"nilai": "adhb"})
            metode_rekom = "deflasi_dari_adhb"
            catatan_auto = "Tabel BPS hanya memuat ADHB; ADHK diturunkan otomatis memakai kurva IHI historis Indonesia (TD 2010=100)."

    meta = {
        "judul_var": judul_var,
        "sumber_detail": f"BPS WebAPI domain={domain}, var={var_id} ({judul_var})",
        "wilayah": f"BPS Domain {domain}",
        "satuan_input": _deteksi_satuan_bps(unit_var or judul_var),
        "tahun_dasar": 2010,
        "metode_rekom": metode_rekom,
        "catatan_auto": catatan_auto,
    }
    return df, meta


def unduh_bytes_url_publik(url: str) -> tuple[bytes, str, str]:
    """Unduh bytes mentah file CSV atau Excel (.xlsx) dari tautan URL publik."""
    clean_url = url.strip()
    if not clean_url.lower().startswith(("https://", "http://")):
        raise ValueError("URL harus diawali dengan https:// atau http://.")
    try:
        resp = requests.get(clean_url, timeout=DEFAULT_TIMEOUT)
        resp.raise_for_status()
    except requests.exceptions.Timeout as err:
        raise ValueError("Unduhan URL habis waktu (timeout). Pastikan tautan dapat diakses.") from err
    except requests.exceptions.HTTPError as err:
        code = err.response.status_code if err.response is not None else "tidak diketahui"
        raise ValueError(f"Server URL menolak permintaan (HTTP {code}). Pastikan tautan publik dan benar.") from err
    except requests.exceptions.RequestException as err:
        raise ValueError(f"Gagal mengunduh file dari URL: {err}") from err

    ctype = resp.headers.get("Content-Type", "").lower()
    path_name = urlparse(clean_url).path.rsplit("/", 1)[-1]
    if path_name.lower().endswith((".xlsx", ".csv")):
        fname = path_name
    elif clean_url.lower().endswith(".xlsx") or "spreadsheetml" in ctype or "excel" in ctype:
        fname = "remote.xlsx"
    else:
        fname = "remote.csv"
    return resp.content, fname, clean_url


def ambil_dari_url_publik(url: str) -> tuple[dict[str, pd.DataFrame], str]:
    """Unduh file CSV atau Excel (.xlsx) dari tautan URL publik."""
    raw_bytes, fname, clean_url = unduh_bytes_url_publik(url)
    sheets = baca_file_ke_sheets(raw_bytes, fname)
    return sheets, clean_url
