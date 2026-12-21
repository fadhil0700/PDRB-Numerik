"""
Mesin Narasi & Deteksi Anomali Otomatis (gaya laporan BAB II–IV BPS).
Bekerja untuk SEMUA dataset (import user, data eksternal, maupun data simulasi),
baik di level Subsektor maupun level Sektor.
"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

from utils.kbli_catalog import ambil_info_metodologi
from utils.pdrb_engine import format_angka_id, format_nilai_skala


def _hitung_cagr(series: pd.DataFrame, col: str) -> float:
    s = series.dropna(subset=[col]).sort_values("tahun")
    if len(s) < 2:
        return np.nan
    v0 = float(s.iloc[0][col])
    v1 = float(s.iloc[-1][col])
    n = int(s.iloc[-1]["tahun"]) - int(s.iloc[0]["tahun"])
    if v0 <= 0 or v1 <= 0 or n <= 0:
        return np.nan
    return ((v1 / v0) ** (1.0 / n) - 1.0) * 100.0


def deteksi_anomali_seri(
    seri_df: pd.DataFrame,
    total_df: pd.DataFrame,
    *,
    kode_sektor: str,
    nama_entitas: str,
    level: str = "sektor",
) -> list[dict[str, str]]:
    """
    Deteksi anomali berbasis aturan statistik transparan pada seri waktu satu sektor/subsektor.
    Mengembalikan list dict: {'tingkat': 'tinggi'|'sedang'|'info', 'tahun': str, 'judul': str, 'penjelasan': str}.
    """
    anomali: list[dict[str, str]] = []
    if seri_df.empty:
        return anomali

    s = seri_df.sort_values("tahun").reset_index(drop=True)
    tot_map = total_df.set_index("tahun")["yoy_adhk_pct"].to_dict() if not total_df.empty else {}

    # 1. Kontraksi / lonjakan tajam YoY ADHK
    for i, r in s.iterrows():
        thn = int(r["tahun"])
        yoy = r.get("yoy_adhk_pct", np.nan)
        yoy_makro = tot_map.get(thn, np.nan)
        ihi = r.get("ihi", np.nan)
        laju_ihi = r.get("laju_ihi_pct", np.nan)
        dp = r.get("delta_pangsa_pp", np.nan)

        if pd.notna(yoy):
            yoy_f = float(yoy)
            if yoy_f < 0:
                tingkat = "tinggi" if yoy_f <= -3.0 else "sedang"
                konteks = ""
                if pd.notna(yoy_makro) and float(yoy_makro) > 0:
                    konteks = f" Berlawanan arah dengan makro PDRB yang tumbuh {format_angka_id(yoy_makro, 2, True)}%."
                anomali.append(
                    {
                        "tingkat": tingkat,
                        "tahun": str(thn),
                        "judul": f"Kontraksi riil {format_angka_id(yoy_f, 2, True)}%",
                        "penjelasan": (
                            f"Pada {thn}, output riil (ADHK) {nama_entitas} terkontraksi "
                            f"{format_angka_id(abs(yoy_f), 2)}%.{konteks}"
                        ),
                    }
                )
            elif yoy_f >= 10.0:
                anomali.append(
                    {
                        "tingkat": "sedang",
                        "tahun": str(thn),
                        "judul": f"Lonjakan pertumbuhan riil {format_angka_id(yoy_f, 2, True)}%",
                        "penjelasan": (
                            f"Pertumbuhan ADHK {format_angka_id(yoy_f, 2, True)}% jauh di atas laju normal "
                            f"(>= 10%). Periksa apakah berasal dari efek basis rendah (low base), proyek baru, atau lonjakan permintaan khusus."
                        ),
                    }
                )

            # Ayunan tajam dibanding tahun sebelumnya
            if i > 0:
                prev_yoy = s.iloc[i - 1].get("yoy_adhk_pct", np.nan)
                if pd.notna(prev_yoy):
                    swing = yoy_f - float(prev_yoy)
                    if abs(swing) >= 6.0:
                        arah = "akselerasi" if swing > 0 else "perlambatan"
                        anomali.append(
                            {
                                "tingkat": "sedang",
                                "tahun": str(thn),
                                "judul": f"Ayunan tajam YoY ({arah} {format_angka_id(abs(swing), 2)} pp)",
                                "penjelasan": (
                                    f"Laju YoY bergeser dari {format_angka_id(prev_yoy, 2, True)}% ({thn - 1}) "
                                    f"ke {format_angka_id(yoy_f, 2, True)}% ({thn})."
                                ),
                            }
                        )

        # 2. Anomali Indeks Harga Implisit (IHI)
        if pd.notna(ihi) and float(ihi) < 100.0:
            if thn == int(s["tahun"].max()):
                anomali.append(
                    {
                        "tingkat": "info",
                        "tahun": str(thn),
                        "judul": f"IHI di bawah 100 ({format_angka_id(ihi, 2)}) — deflasi kumulatif",
                        "penjelasan": (
                            f"Tingkat harga implisit {nama_entitas} berada di bawah tahun dasar (100,00). "
                            "Sering terjadi secara struktural pada sektor telekomunikasi/teknologi (efisiensi tarif per unit data)."
                        ),
                    }
                )

        if pd.notna(laju_ihi):
            li = float(laju_ihi)
            if li < 0:
                anomali.append(
                    {
                        "tingkat": "sedang",
                        "tahun": str(thn),
                        "judul": f"Deflasi harga implisit {format_angka_id(li, 2, True)}%",
                        "penjelasan": (
                            f"Harga rata-rata (IHI) turun {format_angka_id(abs(li), 2)}% dibanding {thn - 1}; "
                            "pertumbuhan ADHB menjadi lebih lambat daripada pertumbuhan volume riil (ADHK)."
                        ),
                    }
                )
            elif li >= 5.0:
                anomali.append(
                    {
                        "tingkat": "sedang",
                        "tahun": str(thn),
                        "judul": f"Lonjakan inflasi implisit {format_angka_id(li, 2, True)}%",
                        "penjelasan": (
                            f"Kenaikan harga implisit >= 5% menandakan tekanan harga/tarif cukup kuat pada {thn} "
                            "(mis. tarif angkutan, komoditas, atau margin bunga)."
                        ),
                    }
                )

        # 3. Pergeseran pangsa signifikan
        if pd.notna(dp) and abs(float(dp)) >= 0.40:
            arah_p = "naik" if float(dp) > 0 else "turun"
            anomali.append(
                {
                    "tingkat": "info",
                    "tahun": str(thn),
                    "judul": f"Pergeseran pangsa PDRB {arah_p} {format_angka_id(abs(dp), 2)} pp",
                    "penjelasan": (
                        f"Peran {nama_entitas} terhadap total PDRB berubah dari tahun sebelumnya sebesar "
                        f"{format_angka_id(dp, 2, True)} poin persentase."
                    ),
                }
            )

    # 4. Outlier statistik (IQR sederhana jika >= 4 titik YoY)
    yoy_vals = s["yoy_adhk_pct"].dropna()
    if len(yoy_vals) >= 4:
        q1, q3 = float(yoy_vals.quantile(0.25)), float(yoy_vals.quantile(0.75))
        iqr = q3 - q1
        if iqr > 0:
            lo, hi = q1 - 1.5 * iqr, q3 + 1.5 * iqr
            for _, r in s.dropna(subset=["yoy_adhk_pct"]).iterrows():
                val = float(r["yoy_adhk_pct"])
                if val < lo or val > hi:
                    t_out = int(r["tahun"])
                    # Hindari duplikat pesan persis untuk tahun yg sama bila sudah diberi flag besar
                    if not any(a["tahun"] == str(t_out) and "Outlier statistik" in a["judul"] for a in anomali):
                        anomali.append(
                            {
                                "tingkat": "tinggi",
                                "tahun": str(t_out),
                                "judul": f"Outlier statistik YoY ({format_angka_id(val, 2, True)}%)",
                                "penjelasan": (
                                    f"Pertumbuhan {t_out} berada di luar rentang wajar historis entitas ini "
                                    f"[{format_angka_id(lo, 2)}% s.d. {format_angka_id(hi, 2)}%] berdasarkan metode IQR."
                                ),
                            }
                        )

    # 5. Flag bila berasal dari hasil kalkulasi/estimasi derivasi
    metode_list = set(str(m) for m in s.get("metode_hitung", pd.Series(dtype=str)).dropna() if "Hitung:" in str(m))
    if metode_list:
        anomali.append(
            {
                "tingkat": "info",
                "tahun": "Semua",
                "judul": "Nilai ADHB/ADHK diturunkan dari data mentah",
                "penjelasan": f"Angka dihitung otomatis memakai metode: {', '.join(sorted(metode_list))}.",
            }
        )

    # Urutkan tingkat tinggi -> sedang -> info
    rank = {"tinggi": 0, "sedang": 1, "info": 2}
    anomali.sort(key=lambda a: (rank.get(a["tingkat"], 3), a["tahun"]))
    return anomali


def deteksi_semua_anomali(
    sektor_df: pd.DataFrame,
    sub_df: pd.DataFrame,
    total_df: pd.DataFrame,
    tahun_fokus: int,
) -> pd.DataFrame:
    """Kumpulkan ringkasan anomali seluruh sektor (dan subsektor jika multi-subsektor) untuk tab Audit/Export."""
    rows: list[dict[str, str]] = []
    for kode in sektor_df["kode_sektor"].unique():
        s_sek = sektor_df[sektor_df["kode_sektor"] == kode]
        nama = str(s_sek.iloc[0]["nama_sektor"])
        for a in deteksi_anomali_seri(s_sek, total_df, kode_sektor=kode, nama_entitas=nama, level="sektor"):
            if a["tahun"] in (str(tahun_fokus), "Semua"):
                rows.append(
                    {
                        "Level": "Sektor",
                        "Kode": kode,
                        "Entitas": nama,
                        "Tahun": a["tahun"],
                        "Tingkat": a["tingkat"].upper(),
                        "Temuan": a["judul"],
                        "Penjelasan": a["penjelasan"],
                    }
                )
    return pd.DataFrame(rows)


def buat_penjelasan_lengkap(
    seri_df: pd.DataFrame,
    total_df: pd.DataFrame,
    *,
    kode_sektor: str,
    nama_entitas: str,
    tahun_fokus: int,
    satuan_input: str,
    satuan_tampilan: str,
    desimal: int,
    kode_sub: str = "",
    parent_sektor_df: pd.DataFrame | None = None,
    level: str = "sektor",
) -> dict[str, Any]:
    """
    Bangun paket penjelasan lengkap bergaya publikasi BPS:
    - perhitungan: langkah rumus memakai angka nyata tahun fokus + metodologi resmi BPS
    - fenomena: narasi otomatis tren, peranan, percepatan/perlambatan, CAGR, pendorong harga vs volume
    - anomali: daftar anomali otomatis berbasis data
    - metodologi: dict metadata KBLI 2009 dari katalog PDF BAB II
    """
    s = seri_df.sort_values("tahun").reset_index(drop=True)
    metodologi = ambil_info_metodologi(kode_sektor, kode_sub)
    anomali = deteksi_anomali_seri(s, total_df, kode_sektor=kode_sektor, nama_entitas=nama_entitas, level=level)

    row_now_df = s[s["tahun"] == tahun_fokus]
    if row_now_df.empty:
        return {
            "perhitungan": [],
            "fenomena": [],
            "faktor": [],
            "dampak": [],
            "solusi": [],
            "anomali": anomali,
            "metodologi": metodologi,
            "ringkasan_angka": {},
        }

    r_now = row_now_df.iloc[0]
    r_prev_df = s[s["tahun"] == tahun_fokus - 1]
    r_prev = r_prev_df.iloc[0] if not r_prev_df.empty else None
    t_now_df = total_df[total_df["tahun"] == tahun_fokus]
    t_prev_df = total_df[total_df["tahun"] == tahun_fokus - 1]
    t_now = t_now_df.iloc[0] if not t_now_df.empty else None
    t_prev = t_prev_df.iloc[0] if not t_prev_df.empty else None

    adhb_str = format_nilai_skala(r_now["adhb"], satuan_input, satuan_tampilan, desimal)
    adhk_str = format_nilai_skala(r_now["adhk"], satuan_input, satuan_tampilan, desimal)

    # --- 1. LANGKAH PERHITUNGAN NYATA ---
    perhitungan: list[str] = []
    if t_now is not None:
        tot_adhb_str = format_nilai_skala(t_now["total_adhb"], satuan_input, satuan_tampilan, desimal)
        perhitungan.append(
            f"**Pangsa ADHB ({tahun_fokus}):** `({adhb_str} / {tot_adhb_str}) × 100` = "
            f"**{format_angka_id(r_now.get('pangsa_adhb_pct'), 2)}%**"
        )
    if level == "subsektor" and pd.notna(r_now.get("pangsa_sektor_pct")) and parent_sektor_df is not None:
        ps_now = parent_sektor_df[parent_sektor_df["tahun"] == tahun_fokus]
        if not ps_now.empty:
            ps_str = format_nilai_skala(ps_now.iloc[0]["adhb"], satuan_input, satuan_tampilan, desimal)
            perhitungan.append(
                f"**Pangsa dalam Sektor {kode_sektor}:** `({adhb_str} / {ps_str}) × 100` = "
                f"**{format_angka_id(r_now.get('pangsa_sektor_pct'), 2)}%**"
            )
    perhitungan.append(
        f"**Indeks Harga Implisit (IHI):** `({adhb_str} / {adhk_str}) × 100` = "
        f"**{format_angka_id(r_now.get('ihi'), 2)}**"
    )
    if r_prev is not None:
        prev_adhk_str = format_nilai_skala(r_prev["adhk"], satuan_input, satuan_tampilan, desimal)
        prev_adhb_str = format_nilai_skala(r_prev["adhb"], satuan_input, satuan_tampilan, desimal)
        perhitungan.append(
            f"**Pertumbuhan Riil YoY ADHK:** `(({adhk_str} − {prev_adhk_str}) / {prev_adhk_str}) × 100` = "
            f"**{format_angka_id(r_now.get('yoy_adhk_pct'), 2, True)}%**"
        )
        perhitungan.append(
            f"**Pertumbuhan Nominal YoY ADHB:** `(({adhb_str} − {prev_adhb_str}) / {prev_adhb_str}) × 100` = "
            f"**{format_angka_id(r_now.get('yoy_adhb_pct'), 2, True)}%**"
        )
        perhitungan.append(
            f"**Inflasi Implisit (Laju IHI):** `(({format_angka_id(r_now.get('ihi'), 2)} − {format_angka_id(r_prev.get('ihi'), 2)}) / {format_angka_id(r_prev.get('ihi'), 2)}) × 100` = "
            f"**{format_angka_id(r_now.get('laju_ihi_pct'), 2, True)}%**"
        )
        if t_prev is not None:
            tp_str = format_nilai_skala(t_prev["total_adhk"], satuan_input, satuan_tampilan, desimal)
            perhitungan.append(
                f"**Sumber Pertumbuhan (SoG ke Total PDRB):** `(({adhk_str} − {prev_adhk_str}) / {tp_str}) × 100` = "
                f"**{format_angka_id(r_now.get('sumber_pertumbuhan_pp'), 2, True)} pp**"
            )
    else:
        perhitungan.append(f"Tahun {tahun_fokus - 1} belum tersedia sehingga metrik YoY, Laju IHI, dan SoG belum dapat dihitung.")

    # --- 2. NARASI FENOMENA OTOMATIS ---
    fenomena: list[str] = []
    pangsa_f = r_now.get("pangsa_adhb_pct", np.nan)
    if pd.notna(pangsa_f):
        pf = float(pangsa_f)
        if pf >= 20.0:
            peran_txt = "menjadi **tulang punggung utama** perekonomian"
        elif pf >= 5.0:
            peran_txt = "merupakan **salah satu penopang dominan** perekonomian"
        elif pf >= 1.0:
            peran_txt = "memberikan **kontribusi menengah** terhadap PDRB"
        else:
            peran_txt = "memiliki **peranan relatif kecil** (< 1%)"
        fenomena.append(
            f"Pada **{tahun_fokus}**, nilai ADHB {nama_entitas} mencapai **{adhb_str}** "
            f"(pangsa **{format_angka_id(pf, 2)}%**) dan {peran_txt}."
        )

    yoy_f = r_now.get("yoy_adhk_pct", np.nan)
    laju_ihi_f = r_now.get("laju_ihi_pct", np.nan)
    if pd.notna(yoy_f):
        arah_txt = "tumbuh positif" if float(yoy_f) > 0 else ("terkontraksi" if float(yoy_f) < 0 else "stagnan")
        banding_prev = ""
        if r_prev is not None and pd.notna(r_prev.get("yoy_adhk_pct")):
            diff_y = float(yoy_f) - float(r_prev["yoy_adhk_pct"])
            if diff_y > 0.05:
                banding_prev = f", **mengakselerasi** (+{format_angka_id(diff_y, 2)} pp dibanding {tahun_fokus - 1})"
            elif diff_y < -0.05:
                banding_prev = f", **melambat** ({format_angka_id(diff_y, 2)} pp dibanding {tahun_fokus - 1})"
            else:
                banding_prev = f", relatif **stabil** dibanding {tahun_fokus - 1}"
        fenomena.append(
            f"Secara riil (ADHK), {nama_entitas} **{arah_txt} sebesar {format_angka_id(yoy_f, 2, True)}%**{banding_prev}."
        )

        # Analisis pendorong harga vs volume
        if pd.notna(laju_ihi_f):
            if abs(float(laju_ihi_f)) > abs(float(yoy_f)) and float(laju_ihi_f) > 0:
                fenomena.append(
                    f"**Pendorong utama nominal = harga/inflasi:** inflasi implisit ({format_angka_id(laju_ihi_f, 2, True)}%) "
                    f"melampaui pertumbuhan volume riil ({format_angka_id(yoy_f, 2, True)}%)."
                )
            elif float(yoy_f) > 0 and float(laju_ihi_f) <= 0:
                fenomena.append(
                    f"**Ekspansi murni volume dengan penurunan harga:** volume riil tumbuh {format_angka_id(yoy_f, 2, True)}% "
                    f"sementara IHI mengalami deflasi {format_angka_id(laju_ihi_f, 2, True)}%."
                )
            elif float(yoy_f) > 0:
                fenomena.append(
                    f"**Pendorong utama nominal = volume riil:** pertumbuhan produksi ({format_angka_id(yoy_f, 2, True)}%) "
                    f"lebih besar daripada kenaikan harga implisit ({format_angka_id(laju_ihi_f, 2, True)}%)."
                )

    # Ringkasan historis multi-tahun
    yoy_hist = s.dropna(subset=["yoy_adhk_pct"])
    if len(yoy_hist) >= 2:
        avg_yoy = float(yoy_hist["yoy_adhk_pct"].mean())
        best = yoy_hist.loc[yoy_hist["yoy_adhk_pct"].idxmax()]
        worst = yoy_hist.loc[yoy_hist["yoy_adhk_pct"].idxmin()]
        cagr_adhk = _hitung_cagr(s, "adhk")
        cagr_txt = f" | CAGR ADHK: **{format_angka_id(cagr_adhk, 2, True)}%**/tahun" if pd.notna(cagr_adhk) else ""
        fenomena.append(
            f"Rata-rata pertumbuhan riil ({int(s['tahun'].min())}–{int(s['tahun'].max())}): "
            f"**{format_angka_id(avg_yoy, 2, True)}%**{cagr_txt}. "
            f"Puncak pada **{int(best['tahun'])}** ({format_angka_id(best['yoy_adhk_pct'], 2, True)}%), "
            f"terendah pada **{int(worst['tahun'])}** ({format_angka_id(worst['yoy_adhk_pct'], 2, True)}%)."
        )

    # Arah pangsa
    if len(s) >= 2 and s["pangsa_adhb_pct"].notna().sum() >= 2:
        p_awal = float(s.iloc[0]["pangsa_adhb_pct"])
        p_akhir = float(s.iloc[-1]["pangsa_adhb_pct"])
        delta_all = p_akhir - p_awal
        if abs(delta_all) >= 0.10:
            arah_s = "meningkat" if delta_all > 0 else "menurun"
            fenomena.append(
                f"Tren struktur jangka menengah: pangsa cenderung **{arah_s}** dari "
                f"{format_angka_id(p_awal, 2)}% ({int(s.iloc[0]['tahun'])}) menjadi "
                f"{format_angka_id(p_akhir, 2)}% ({int(s.iloc[-1]['tahun'])}) ({format_angka_id(delta_all, 2, True)} pp)."
            )

    # --- 3. FAKTOR PENYEBAB, DAMPAK / AKIBAT, & SOLUSI (BAHASA MUDAH DIPAHAMI) ---
    faktor: list[str] = []
    dampak: list[str] = []
    solusi: list[str] = []

    pf_val = float(pangsa_f) if pd.notna(pangsa_f) else 0.0
    yoy_val = float(yoy_f) if pd.notna(yoy_f) else None
    ihi_val = float(laju_ihi_f) if pd.notna(laju_ihi_f) else None

    # Faktor penyebab
    if yoy_val is not None:
        if yoy_val < 0:
            faktor.append(
                f"Output riil (ADHK) turun **{format_angka_id(abs(yoy_val), 2)}%**, menandakan volume produksi, penjualan, "
                "atau permintaan di kategori ini melemah dibanding tahun lalu."
            )
        elif yoy_val >= 7.0:
            faktor.append(
                f"Ekspansi volume produksi/jasa cukup kuat (**{format_angka_id(yoy_val, 2, True)}%**), "
                "didorong peningkatan kapasitas, belanja, atau permintaan pasar."
            )
        else:
            faktor.append(
                f"Pertumbuhan volume riil berjalan stabil di **{format_angka_id(yoy_val, 2, True)}%** "
                "seiring aktivitas ekonomi rutin."
            )
    if ihi_val is not None:
        if ihi_val >= 4.0:
            faktor.append(
                f"Kenaikan harga jual/tarif (inflasi implisit **{format_angka_id(ihi_val, 2, True)}%**) turut mendorong "
                "nilai ADHB naik jauh lebih cepat dibanding volume barang/jasanya."
            )
        elif ihi_val < 0:
            faktor.append(
                f"Harga rata-rata cenderung turun (**{format_angka_id(ihi_val, 2, True)}%**), misalnya karena efisiensi biaya, "
                "persaingan tarif, atau koreksi harga komoditas."
            )
    faktor.append(f"Penggerak khas sektor (acuan BPS): {metodologi['indikator']}.")

    # Dampak / akibat
    if pf_val >= 20.0:
        dampak.append(
            f"Karena pangsanya sangat besar (**{format_angka_id(pf_val, 2)}%** dari total PDRB), "
            "naik-turunnya sektor ini langsung menentukan arah ekonomi wilayah secara keseluruhan."
        )
    elif pf_val >= 5.0:
        dampak.append(
            f"Sebagai penopang utama (**{format_angka_id(pf_val, 2)}%**), kinerjanya berpengaruh nyata terhadap "
            "pendapatan daerah dan penyerapan tenaga kerja lokal."
        )
    else:
        dampak.append(
            f"Dengan pangsa **{format_angka_id(pf_val, 2)}%**, fluktuasinya belum langsung mengguncang total PDRB, "
            "tetapi tetap berdampak pada pelaku usaha dan tenaga kerja di subsektor terkait."
        )

    if yoy_val is not None and yoy_val < 0:
        dampak.append(
            "Kontraksi ini berisiko menurunkan omzet pelaku usaha, mengurangi serapan tenaga kerja, "
            "dan menahan laju pertumbuhan PDRB wilayah."
        )
    elif ihi_val is not None and ihi_val >= 4.0:
        dampak.append(
            "Kenaikan harga yang tinggi berpotensi menekan daya beli masyarakat atau menaikkan biaya input "
            "bagi sektor usaha lain yang bergantung padanya."
        )

    # Solusi / rekomendasi
    if yoy_val is not None and yoy_val < 0:
        solusi.append(
            "Audit kendala produksi/permintaan (bahan baku, distribusi, atau perizinan) dan berikan dukungan "
            "pembiayaan/promosi terarah untuk memulihkan volume usaha."
        )
    if ihi_val is not None and ihi_val >= 4.0:
        solusi.append(
            "Jaga kelancaran rantai pasok dan efisiensi logistik agar kenaikan harga/tarif terkendali "
            "dan pertumbuhan ke depan lebih banyak berasal dari volume riil (ADHK)."
        )
    if pf_val >= 30.0:
        solusi.append(
            "Tingkatkan nilai tambah (hilirisasi & inovasi produk) sekaligus dorong diversifikasi ke sektor pendukung "
            "agar ekonomi wilayah tidak terlalu rentan bila sektor utama ini melambat."
        )
    elif not solusi:
        solusi.append(
            "Pertahankan momentum pertumbuhan melalui peningkatan produktivitas, digitalisasi layanan, "
            "dan kemitraan rantai pasok dengan sektor unggulan wilayah."
        )

    return {
        "perhitungan": perhitungan,
        "fenomena": fenomena,
        "faktor": faktor,
        "dampak": dampak,
        "solusi": solusi,
        "anomali": anomali,
        "metodologi": metodologi,
        "ringkasan_angka": {
            "adhb": adhb_str,
            "adhk": adhk_str,
            "pangsa": format_angka_id(r_now.get("pangsa_adhb_pct"), 2) + "%",
            "yoy_adhk": format_angka_id(r_now.get("yoy_adhk_pct"), 2, True) + "%",
            "ihi": format_angka_id(r_now.get("ihi"), 2),
        },
    }


def buat_penjelasan_makro(
    total_df: pd.DataFrame,
    sektor_df: pd.DataFrame,
    makro_df: pd.DataFrame,
    *,
    tahun_fokus: int,
    satuan_input: str,
    satuan_tampilan: str,
    desimal: int,
    wilayah: str,
) -> dict[str, Any]:
    """
    Susun penjelasan makro yang mudah dipahami orang awam untuk halaman Kategori sektor & Ringkasan makro:
    - ringkasan: 1 kalimat kondisi ekonomi tahun fokus
    - faktor: kenapa ini terjadi & sektor pendorong utamanya
    - dampak: akibat nyata bagi perekonomian wilayah
    - solusi: langkah/rekomendasi kebijakan berbasis data
    """
    t_now_df = total_df[total_df["tahun"] == tahun_fokus]
    if t_now_df.empty:
        return {"ringkasan": "", "faktor": [], "dampak": [], "solusi": []}

    t_now = t_now_df.iloc[0]
    sek_now = sektor_df[sektor_df["tahun"] == tahun_fokus].copy()
    mak_now = makro_df[makro_df["tahun"] == tahun_fokus].copy()

    adhb_str = format_nilai_skala(t_now["total_adhb"], satuan_input, satuan_tampilan, desimal)
    adhk_str = format_nilai_skala(t_now["total_adhk"], satuan_input, satuan_tampilan, desimal)
    yoy_riil = t_now.get("yoy_adhk_pct", np.nan)
    yoy_nom = t_now.get("yoy_adhb_pct", np.nan)
    laju_ihi = t_now.get("laju_ihi_pct", np.nan)

    if pd.notna(yoy_riil):
        status_ek = "tumbuh positif" if float(yoy_riil) > 0 else ("terkontraksi (turun)" if float(yoy_riil) < 0 else "stagnan")
        ringkasan = (
            f"Pada **{tahun_fokus}**, total ekonomi **{wilayah}** mencapai **{adhb_str}** (ADHB) dan **{adhk_str}** (ADHK), "
            f"dengan pertumbuhan riil **{status_ek} {format_angka_id(yoy_riil, 2, True)}%** dan inflasi implisit "
            f"**{format_angka_id(laju_ihi, 2, True)}%**."
        )
    else:
        ringkasan = (
            f"Pada **{tahun_fokus}**, total ekonomi **{wilayah}** tercatat sebesar **{adhb_str}** (ADHB) "
            f"dan **{adhk_str}** (ADHK)."
        )

    faktor: list[str] = []
    dampak: list[str] = []
    solusi: list[str] = []

    # 1. Struktur sektor dominan & kelompok makro
    top_sek = None
    top_pangsa = 0.0
    if not sek_now.empty:
        sek_sort_p = sek_now.sort_values("pangsa_adhb_pct", ascending=False)
        top_sek = sek_sort_p.iloc[0]
        top_pangsa = float(top_sek["pangsa_adhb_pct"])
        top3 = sek_sort_p.head(3)
        top3_str = ", ".join(
            f"**{r['kode_sektor']} ({format_angka_id(r['pangsa_adhb_pct'], 1)}%)**" for _, r in top3.iterrows()
        )
        faktor.append(
            f"**Motor utama struktur ekonomi:** {top3_str} "
            f"(total 3 besar menyumbang **{format_angka_id(top3['pangsa_adhb_pct'].sum(), 1)}%** dari PDRB)."
        )

    if not mak_now.empty:
        mak_top = mak_now.sort_values("pangsa_adhb_pct", ascending=False).iloc[0]
        faktor.append(
            f"**Kelompok dominan:** sektor **{mak_top['kelompok_makro']}** memegang pangsa terbesar "
            f"(**{format_angka_id(mak_top['pangsa_adhb_pct'], 1)}%**)."
        )

    # 2. Pendorong pertumbuhan (SoG / YoY) & perbandingan volume vs harga
    kontraksi_df = pd.DataFrame()
    if not sek_now.empty and sek_now["yoy_adhk_pct"].notna().any():
        if sek_now["sumber_pertumbuhan_pp"].notna().any():
            top_sog = sek_now.sort_values("sumber_pertumbuhan_pp", ascending=False).iloc[0]
            faktor.append(
                f"**Penyumbang pertumbuhan terbesar:** Sektor **{top_sog['kode_sektor']} ({top_sog['nama_sektor']})** "
                f"dengan andil **{format_angka_id(top_sog['sumber_pertumbuhan_pp'], 2, True)} pp** "
                f"(YoY {format_angka_id(top_sog['yoy_adhk_pct'], 2, True)}%)."
            )
        kontraksi_df = sek_now[sek_now["yoy_adhk_pct"] < 0].sort_values("yoy_adhk_pct")
        if not kontraksi_df.empty:
            k_list = ", ".join(
                f"{r['kode_sektor']} ({format_angka_id(r['yoy_adhk_pct'], 1, True)}%)"
                for _, r in kontraksi_df.head(3).iterrows()
            )
            faktor.append(f"**Penahan laju ekonomi:** terdapat **{len(kontraksi_df)} sektor** yang terkontraksi, yaitu {k_list}.")

    if pd.notna(yoy_riil) and pd.notna(laju_ihi):
        if float(yoy_riil) > 0 and float(yoy_riil) >= float(laju_ihi):
            faktor.append(
                "Kenaikan nilai ekonomi (ADHB) lebih banyak didorong **pertambahan produksi riil (ADHK)** "
                "dibanding kenaikan harga — ini tanda pertumbuhan yang sehat."
            )
        elif float(laju_ihi) > max(float(yoy_riil), 0.0):
            faktor.append(
                f"Kenaikan ADHB ({format_angka_id(yoy_nom, 2, True)}%) lebih banyak dipicu **kenaikan harga (inflasi {format_angka_id(laju_ihi, 2, True)}%)** "
                "dibanding pertambahan volume barang/jasa."
            )

    # 3. Dampak / Akibat
    if top_sek is not None and top_pangsa >= 40.0:
        dampak.append(
            f"**Ketergantungan tinggi pada satu sektor:** Sektor **{top_sek['kode_sektor']} ({top_sek['nama_sektor']})** "
            f"menguasai **{format_angka_id(top_pangsa, 1)}%** ekonomi. Akibatnya, jika sektor ini terganggu, "
            "ekonomi wilayah akan langsung melambat tajam."
        )
    elif top_sek is not None:
        dampak.append(
            f"**Struktur cukup terdiversifikasi:** sektor terbesar ({top_sek['kode_sektor']}) berada di bawah 40% "
            f"(**{format_angka_id(top_pangsa, 1)}%**), sehingga ekonomi lebih tahan terhadap guncangan satu sektor."
        )

    if pd.notna(yoy_riil):
        if float(yoy_riil) >= 5.0:
            dampak.append(
                "Pertumbuhan riil yang kuat memperluas lapangan kerja, meningkatkan pendapatan masyarakat, "
                "dan memperkuat penerimaan daerah."
            )
        elif float(yoy_riil) > 0:
            dampak.append(
                "Ekonomi tetap bergerak maju, namun ruang penciptaan lapangan kerja baru dan peningkatan kesejahteraan "
                "masih bisa diakselerasi."
            )
        else:
            dampak.append(
                "Kontraksi ekonomi berisiko menekan pendapatan masyarakat, meningkatkan pengangguran, "
                "dan menurunkan daya beli lokal."
            )

    if pd.notna(laju_ihi) and float(laju_ihi) >= 4.0:
        dampak.append(
            f"Inflasi implisit sebesar **{format_angka_id(laju_ihi, 2, True)}%** berisiko menggerus daya beli masyarakat "
            "jika tidak diimbangi kenaikan upah dan produktivitas."
        )

    # 4. Solusi / Rekomendasi
    if top_sek is not None and top_pangsa >= 40.0:
        solusi.append(
            f"**Diversifikasi ekonomi & hilirisasi:** perkuat sektor pendukung (perdagangan, logistik, pertanian, jasa) "
            f"agar pertumbuhan tidak bergantung penuh pada Sektor {top_sek['kode_sektor']}."
        )
    if not kontraksi_df.empty:
        k_top = kontraksi_df.iloc[0]
        solusi.append(
            f"**Pemulihan sektor terkontraksi:** fokuskan evaluasi & insentif pada Sektor **{k_top['kode_sektor']} ({k_top['nama_sektor']})** "
            f"(turun {format_angka_id(abs(k_top['yoy_adhk_pct']), 2)}%) agar tidak terus membebani pertumbuhan wilayah."
        )
    if pd.notna(laju_ihi) and float(laju_ihi) >= 4.0:
        solusi.append(
            "**Kendalikan tekanan harga:** perbaiki kelancaran distribusi barang, logistik, dan pasokan bahan baku "
            "supaya inflasi mereda."
        )
    solusi.append(
        "**Dorong produktivitas sektor unggulan:** tingkatkan kualitas SDM, akses modal UMKM, dan infrastruktur penunjang "
        "agar pertumbuhan riil (ADHK) terjaga secara berkelanjutan."
    )

    return {
        "ringkasan": ringkasan,
        "faktor": faktor,
        "dampak": dampak,
        "solusi": solusi,
    }
