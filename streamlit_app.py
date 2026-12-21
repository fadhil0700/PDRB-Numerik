"""
Aplikasi Web Analisis & Kalkulator PDRB Berjenjang (Subsektor -> Sektor -> Makro).
Arsitektur:
- UI pertama menampilkan grid kartu kategori sektor yang dapat diklik (tanpa tumpang tindih).
- Setiap sektor memuat rincian subsektor beserta diagram sederhana dan penjelasan
  (perhitungan, fenomena, dan anomali) mengacu pada KBLI 2009 / publikasi BPS.
- Mendukung kalkulasi otomatis ADHB & ADHK bila data mentah belum memuatnya.
- Mendukung pengambilan data eksternal (World Bank, BPS WebAPI, URL publik).
- Riwayat analisis persisten berbasis SQLite agar hasil sebelumnya tidak hilang.
"""

from __future__ import annotations

import zipfile
from typing import Any

import numpy as np
import pandas as pd
import streamlit as st

from utils.adhb_adhk_engine import (
    METODE_OPTIONS,
    bangun_indeks_dari_inflasi,
    deteksi_rekomendasi_metode,
    hitung_kalkulator_mandiri,
    normalisasi_tahun_tabel_asumsi,
)
from utils.charts import (
    render_bar_horizontal,
    render_donut_pangsa,
    render_komparasi_riwayat,
    render_komparasi_sektor_grouped,
    render_tren_adhb_adhk,
    render_yoy_dan_ihi,
)
from utils.export_excel import HAS_OPENPYXL, buat_excel_laporan_lengkap
from utils.external_fetcher import (
    ambil_data_bps_var,
    ambil_data_world_bank,
    ambil_dari_url_publik,
    bangun_ihi_otomatis_id,
    cari_variabel_bps,
)
from utils.history_store import (
    daftar_riwayat,
    hapus_riwayat,
    init_db,
    muat_riwayat,
    simpan_riwayat,
    ubah_judul_riwayat,
)
from utils.kbli_catalog import (
    KELOMPOK_URUTAN,
    SEKTOR_BY_KODE,
    SUBSEKTORS_BY_SEKTOR,
)
from utils.narrative_engine import (
    buat_penjelasan_lengkap,
    buat_penjelasan_makro,
    deteksi_anomali_seri,
    deteksi_semua_anomali,
)
from utils.pdrb_engine import (
    SATUAN_KE_RUPIAH,
    SATUAN_OPSI_TAMPILAN,
    SATUAN_SINGKAT,
    analisis_otomatis_file,
    baca_file_ke_sheets,
    buat_data_simulasi_subsektor,
    buat_data_simulasi_tanpa_adhb_adhk,
    buat_template_csv,
    deteksi_kolom_tahun_lebar,
    deteksi_mapping_kolom,
    faktor_konversi,
    format_angka_id,
    format_nilai_skala,
    gabung_tabel_wide_adhb_adhk,
    hitung_metrik_berjenjang,
    proses_data_mentah,
    resolusi_satuan,
)

# ==============================================================================
# KONFIGURASI HALAMAN & INISIALISASI STATE
# ==============================================================================

st.set_page_config(
    page_title="Analisis PDRB Sektor & Subsektor",
    page_icon=":material/analytics:",
    layout="wide",
    initial_sidebar_state="expanded",
)

init_db()


@st.cache_data(show_spinner=False)
def _hitung_cache(clean_json: str) -> dict[str, Any]:
    df = pd.read_json(pd.io.common.StringIO(clean_json), orient="records")
    return hitung_metrik_berjenjang(df)


def _aktifkan_snapshot(
    *,
    judul: str,
    wilayah: str,
    sumber_tipe: str,
    sumber_detail: str,
    satuan_input: str,
    tahun_dasar: int,
    raw_df: pd.DataFrame,
    clean_df: pd.DataFrame,
    audit_df: pd.DataFrame,
    simpan_ke_db: bool = True,
    catatan: str = "",
    history_id: int | None = None,
) -> tuple[int | None, bool]:
    hasil = hitung_metrik_berjenjang(clean_df)
    baru_dibuat = False
    saved_id = history_id
    if simpan_ke_db:
        saved_id, baru_dibuat = simpan_riwayat(
            judul=judul,
            wilayah=wilayah,
            sumber_tipe=sumber_tipe,
            sumber_detail=sumber_detail,
            satuan_input=satuan_input,
            tahun_dasar=tahun_dasar,
            raw_df=raw_df,
            clean_df=clean_df,
            audit_df=audit_df,
            total_df=hasil["total_df"],
            catatan=catatan,
        )
    st.session_state["active_snapshot"] = {
        "history_id": saved_id,
        "judul": judul,
        "wilayah": wilayah,
        "sumber_tipe": sumber_tipe,
        "sumber_detail": sumber_detail,
        "satuan_input": satuan_input,
        "tahun_dasar": int(tahun_dasar),
        "raw_df": raw_df,
        "clean_df": clean_df,
        "audit_df": audit_df,
        "catatan": catatan,
    }
    st.session_state["selected_sektor"] = None
    st.session_state["selected_subsektor"] = None
    return saved_id, baru_dibuat


def _muat_snapshot_awal() -> None:
    """Muat riwayat terakhir dari SQLite, atau buat sandbox simulasi subsektor bila kosong."""
    hist = daftar_riwayat()
    if not hist.empty:
        latest_id = int(hist.iloc[0]["id"])
        rec = muat_riwayat(latest_id)
        if rec is not None and not rec["clean_df"].empty:
            m = rec["meta"]
            st.session_state["active_snapshot"] = {
                "history_id": int(m["id"]),
                "judul": m["judul"],
                "wilayah": m["wilayah"],
                "sumber_tipe": m["sumber_tipe"],
                "sumber_detail": m["sumber_detail"],
                "satuan_input": m["satuan_input"],
                "tahun_dasar": int(m["tahun_dasar"]),
                "raw_df": rec["raw_df"],
                "clean_df": rec["clean_df"],
                "audit_df": rec["audit_df"],
                "catatan": m.get("catatan", ""),
            }
            return

    # Fallback pertama kali: data uji simulasi multi-subsektor
    raw_sim = buat_data_simulasi_subsektor(sertakan_kotoran=True)
    map_sim = deteksi_mapping_kolom(list(raw_sim.columns))
    clean_sim, audit_sim = proses_data_mentah(
        raw_sim,
        map_sim,
        metode_hitung="direct",
        buang_baris_total=True,
        format_angka="Otomatis",
    )
    _aktifkan_snapshot(
        judul="Data uji simulasi multi-subsektor (2021–2025)",
        wilayah="Wilayah Simulasi (Data Uji)",
        sumber_tipe="simulasi_subsektor",
        sumber_detail="Data uji buatan 17 sektor & 35 subsektor untuk pengujian sistem",
        satuan_input="Juta Rp",
        tahun_dasar=2010,
        raw_df=raw_sim,
        clean_df=clean_sim,
        audit_df=audit_sim,
        simpan_ke_db=True,
        catatan="Snapshot bawaan awal. Unggah atau input data asli Anda kapan saja.",
    )


st.session_state.setdefault("selected_sektor", None)
st.session_state.setdefault("selected_subsektor", None)
st.session_state.setdefault("compare_sektor_kode", None)
st.session_state.setdefault("nav_menu", "Kategori sektor")
st.session_state.setdefault("bps_search_results", None)
st.session_state.setdefault("remote_sheets", None)
st.session_state.setdefault("remote_url_loaded", "")

if st.session_state.get("input_mode_seg") == "Input manual":
    st.session_state["input_mode_seg"] = "Unggah file CSV / Excel"

# Terapkan perpindahan halaman tertunda SEBELUM widget nav_menu dibuat
_pending_nav = st.session_state.pop("_redirect_nav", None)
if _pending_nav:
    st.session_state["nav_menu"] = _pending_nav

if "active_snapshot" not in st.session_state or st.session_state["active_snapshot"] is None:
    _muat_snapshot_awal()


def _selesai_proses_dan_buka_sektor(pesan: str) -> None:
    """Simpan notifikasi lintas-rerun dan arahkan otomatis ke Kategori sektor."""
    st.session_state["_flash_success"] = pesan
    st.session_state["_redirect_nav"] = "Kategori sektor"
    st.rerun()

snap: dict[str, Any] = st.session_state["active_snapshot"]
clean_json_key = snap["clean_df"].to_json(orient="records")
hasil_calc = _hitung_cache(clean_json_key)

sub_df: pd.DataFrame = hasil_calc["sub_df"]
sektor_df: pd.DataFrame = hasil_calc["sektor_df"]
makro_df: pd.DataFrame = hasil_calc["makro_df"]
total_df: pd.DataFrame = hasil_calc["total_df"]
audit_math: dict[str, Any] = hasil_calc["audit_math"]

# ==============================================================================
# SIDEBAR: NAVIGASI & PENGATURAN TAMPILAN GLOBAL
# ==============================================================================

NAV_OPTIONS: list[str] = [
    "Panduan & kamus",
    "Kategori sektor",
    "Bandingkan data",
    "Ringkasan makro",
    "Input & data luar",
    "Export & validasi",
]

NAV_LABELS: dict[str, str] = {
    "Panduan & kamus": ":material/menu_book: Panduan & kamus",
    "Kategori sektor": ":material/grid_view: Kategori sektor",
    "Bandingkan data": ":material/compare_arrows: Bandingkan data",
    "Ringkasan makro": ":material/monitoring: Ringkasan makro",
    "Input & data luar": ":material/upload_file: Input & data luar",
    "Export & validasi": ":material/download: Export & validasi",
}

if st.session_state.get("nav_menu") not in NAV_OPTIONS:
    st.session_state["nav_menu"] = "Kategori sektor"

with st.sidebar:
    st.markdown("### :material/analytics: Kalkulator PDRB")
    st.caption("Analisis berjenjang subsektor ke sektor")

    nav_menu = st.radio(
        "Navigasi utama",
        options=NAV_OPTIONS,
        format_func=lambda x: NAV_LABELS[x],
        key="nav_menu",
        label_visibility="collapsed",
    )

    st.space("small")
    st.markdown("**Pengaturan tampilan**")

    tahun_tersedia = sorted(total_df["tahun"].unique().tolist(), reverse=True) if not total_df.empty else [2025]
    tahun_fokus = int(
        st.selectbox(
            "Tahun fokus",
            options=tahun_tersedia,
            index=0,
            key="global_tahun_fokus",
        )
    )

    satuan_pilihan = st.selectbox(
        "Pembulatan satuan angka",
        options=SATUAN_OPSI_TAMPILAN,
        index=0,
        key="global_satuan_tampilan",
        help="Ubah skala tampilan nilai ADHB/ADHK ke Ribu, Juta, Miliar, Triliun, atau Otomatis.",
    )

    desimal = int(
        st.segmented_control(
            "Jumlah angka desimal",
            options=[0, 1, 2, 3],
            default=2,
            required=True,
            key="global_desimal",
        )
    )

# Resolusi satuan tampilan efektif
nilai_maks_global = float(total_df["total_adhb"].max()) if not total_df.empty else 0.0
satuan_tampilan = resolusi_satuan(satuan_pilihan, snap["satuan_input"], nilai_maks_global)
faktor_tampil = faktor_konversi(snap["satuan_input"], satuan_tampilan)
sat_short = SATUAN_SINGKAT.get(satuan_tampilan, satuan_tampilan)

# Tampilkan notifikasi sukses lintas-rerun bila ada
_flash_msg = st.session_state.pop("_flash_success", None)
if _flash_msg:
    st.success(_flash_msg, icon=":material/check_circle:")
    st.toast(_flash_msg, icon=":material/check_circle:")

# ==============================================================================
# HELPER RENDER PENJELASAN (PERHITUNGAN, FENOMENA, ANOMALI)
# ==============================================================================


def _render_dataset_switcher(key_prefix: str) -> None:
    """Tampilkan pemilih dataset aktif (khusus halaman Kategori sektor & Ringkasan makro)."""
    hist_all = daftar_riwayat()
    if hist_all.empty:
        return

    id_list = [int(x) for x in hist_all["id"].tolist()]
    label_hist = {
        int(r["id"]): f"#{int(r['id'])} · {r['judul']} ({r['rentang_tahun']})"
        for _, r in hist_all.iterrows()
    }
    cur_id = snap.get("history_id")
    cur_idx = id_list.index(int(cur_id)) if (cur_id in id_list) else 0

    with st.container(horizontal=True, vertical_alignment="bottom"):
        picked_id = int(
            st.selectbox(
                "Dataset yang ditampilkan",
                options=id_list,
                index=cur_idx,
                format_func=lambda i: label_hist[i],
                key=f"{key_prefix}_dataset_switcher",
            )
        )
        with st.popover("Kelola", icon=":material/tune:"):
            row_cur = hist_all[hist_all["id"] == picked_id].iloc[0]
            st.caption(
                f"Sumber: {row_cur['sumber_detail']} · Satuan asli: {row_cur['satuan_input']} · "
                f"Disimpan {row_cur['waktu_simpan']}"
            )
            j_edit = st.text_input("Ubah judul", value=str(row_cur["judul"]), key=f"{key_prefix}_pop_j_{picked_id}")
            c_edit = st.text_input("Catatan", value=str(row_cur["catatan"] or ""), key=f"{key_prefix}_pop_c_{picked_id}")
            with st.container(horizontal=True):
                if st.button("Simpan", icon=":material/save:", type="primary", key=f"{key_prefix}_pop_save_{picked_id}"):
                    ubah_judul_riwayat(picked_id, j_edit, c_edit)
                    if picked_id == snap.get("history_id"):
                        st.session_state["active_snapshot"]["judul"] = j_edit.strip() or snap["judul"]
                        st.session_state["active_snapshot"]["catatan"] = c_edit.strip()
                    st.toast("Judul dataset diperbarui.", icon=":material/check_circle:")
                    st.rerun()
                if len(id_list) > 1 and st.button("Hapus", icon=":material/delete:", key=f"{key_prefix}_pop_del_{picked_id}"):
                    hapus_riwayat(picked_id)
                    if picked_id == snap.get("history_id"):
                        st.session_state["active_snapshot"] = None
                    st.toast(f"Dataset #{picked_id} dihapus.", icon=":material/delete:")
                    st.rerun()

    if picked_id != cur_id:
        loaded_pick = muat_riwayat(picked_id)
        if loaded_pick is not None:
            m = loaded_pick["meta"]
            _aktifkan_snapshot(
                judul=m["judul"],
                wilayah=m["wilayah"],
                sumber_tipe=m["sumber_tipe"],
                sumber_detail=m["sumber_detail"],
                satuan_input=m["satuan_input"],
                tahun_dasar=int(m["tahun_dasar"]),
                raw_df=loaded_pick["raw_df"],
                clean_df=loaded_pick["clean_df"],
                audit_df=loaded_pick["audit_df"],
                simpan_ke_db=False,
                catatan=m.get("catatan", ""),
                history_id=picked_id,
            )
            st.rerun()


def _render_analisis_makro(key_prefix: str) -> None:
    """Tampilkan penjelasan mudah dipahami: Kenapa/Faktor, Dampak/Akibat, dan Solusi."""
    paket_m = buat_penjelasan_makro(
        total_df,
        sektor_df,
        makro_df,
        tahun_fokus=tahun_fokus,
        satuan_input=snap["satuan_input"],
        satuan_tampilan=satuan_tampilan,
        desimal=desimal,
        wilayah=snap["wilayah"],
    )
    if not paket_m["ringkasan"]:
        return

    with st.container(border=True):
        st.markdown(f"**:material/lightbulb: Penjelasan & rekomendasi ekonomi ({tahun_fokus})**")
        st.markdown(paket_m["ringkasan"])
        cm1, cm2, cm3 = st.columns(3)
        with cm1:
            st.markdown("**:material/search_insights: Faktor penyebab**")
            for item in paket_m["faktor"]:
                st.markdown(f"- {item}")
        with cm2:
            st.markdown("**:material/bolt: Dampak / akibat**")
            for item in paket_m["dampak"]:
                st.markdown(f"- {item}")
        with cm3:
            st.markdown("**:material/tips_and_updates: Solusi & rekomendasi**")
            for item in paket_m["solusi"]:
                st.markdown(f"- {item}")


def _render_blok_penjelasan(paket: dict[str, Any], *, judul_metode: str) -> None:
    """Tampilkan 3 pilar penjelasan bergaya publikasi BPS: Perhitungan, Fenomena, Anomali."""
    col_a, col_b = st.columns(2)

    with col_a:
        with st.container(border=True):
            st.markdown("**:material/calculate: Perhitungan & rumus nyata**")
            for item in paket["perhitungan"]:
                st.markdown(f"- {item}")

        with st.container(border=True):
            st.markdown(f"**:material/menu_book: Metodologi BPS ({judul_metode})**")
            m = paket["metodologi"]
            st.table(
                {
                    "Kode KBLI": m["kbli_codes"],
                    "Ruang lingkup": m["ruang_lingkup"],
                    "Pendekatan estimasi": m["pendekatan"],
                    "Metode ADHK": m["metode_adhk"],
                    "Indikator harga/volume": m["indikator"],
                    "Sumber data BPS": m["sumber_data"],
                    "Kata kunci klasifikasi": m["keywords"],
                },
                border="horizontal",
                alt=f"Metodologi dan ruang lingkup BPS untuk {judul_metode}",
            )

    with col_b:
        with st.container(border=True):
            st.markdown("**:material/trending_up: Fenomena & dinamika**")
            if paket["fenomena"]:
                for p in paket["fenomena"]:
                    st.markdown(f"- {p}")
            else:
                st.caption("Belum cukup data historis untuk menyusun narasi fenomena.")

        with st.container(border=True):
            st.markdown("**:material/warning: Deteksi anomali & catatan analitis**")
            if paket["anomali"]:
                for a in paket["anomali"]:
                    tingkat = a["tingkat"]
                    if tingkat == "tinggi":
                        badge_txt = f":red-badge[:material/error: Tinggi · {a['tahun']}]"
                    elif tingkat == "sedang":
                        badge_txt = f":orange-badge[:material/warning: Perhatian · {a['tahun']}]"
                    else:
                        badge_txt = f":blue-badge[:material/info: Info · {a['tahun']}]"
                    st.markdown(f"{badge_txt} **{a['judul']}**")
                    st.caption(a["penjelasan"])
            else:
                st.success(
                    "Tidak terdeteksi anomali ekstrem pada seri waktu entitas ini.",
                    icon=":material/check_circle:",
                )
            st.caption(f"Catatan domain BPS: {paket['metodologi']['tips_anomali']}")

    if paket.get("faktor") or paket.get("dampak") or paket.get("solusi"):
        with st.container(border=True):
            st.markdown("**:material/lightbulb: Faktor penyebab, dampak & solusi**")
            cf1, cf2, cf3 = st.columns(3)
            with cf1:
                st.markdown("**Kenapa terjadi (faktor)**")
                for item in paket.get("faktor", []):
                    st.markdown(f"- {item}")
            with cf2:
                st.markdown("**Dampak / akibat**")
                for item in paket.get("dampak", []):
                    st.markdown(f"- {item}")
            with cf3:
                st.markdown("**Solusi / rekomendasi**")
                for item in paket.get("solusi", []):
                    st.markdown(f"- {item}")


def _kelompok_badge(kelompok: str) -> str:
    if kelompok == "Primer":
        return ":green-badge[Primer]"
    if kelompok == "Sekunder":
        return ":blue-badge[Sekunder]"
    if kelompok == "Tersier / Jasa":
        return ":orange-badge[Tersier / Jasa]"
    return ":gray-badge[Lainnya]"


# ==============================================================================
# HALAMAN 0: PANDUAN & KAMUS ISTILAH (DI PALING AWAL MENU)
# ==============================================================================

if nav_menu == "Panduan & kamus":
    with st.container(horizontal=True, vertical_alignment="bottom"):
        st.title("Panduan & kamus istilah PDRB", icon=":material/menu_book:", anchor=False)
        if st.button("Mulai lihat Kategori sektor", type="primary", icon=":material/arrow_forward:", key="btn_guide_go_home"):
            st.session_state["_redirect_nav"] = "Kategori sektor"
            st.rerun()

    st.caption(
        "Ringkasan istilah ekonomi yang digunakan di aplikasi ini dalam bahasa sehari-hari agar mudah dibaca siapa saja."
    )

    KAMUS_ITEMS: list[dict[str, str]] = [
        {
            "istilah": "PDRB (Produk Domestik Regional Bruto)",
            "kategori": "Nilai & Pertumbuhan",
            "badge_color": "primary",
            "arti": "Total nilai tambah seluruh barang dan jasa yang dihasilkan oleh semua lapangan usaha di suatu kabupaten/kota atau provinsi dalam 1 tahun.",
            "naik": "Skala ekonomi wilayah makin besar; aktivitas produksi, perdagangan, dan jasa makin ramai.",
            "turun": "Aktivitas ekonomi wilayah mengecil dibanding periode sebelumnya.",
            "contoh": "Misal PDRB Purwakarta 2023 sebesar Rp 80 Triliun artinya seluruh usaha di Purwakarta menghasilkan nilai tambah Rp 80 Triliun selama 2023.",
        },
        {
            "istilah": "ADHB (Atas Dasar Harga Berlaku)",
            "kategori": "Nilai & Pertumbuhan",
            "badge_color": "blue",
            "arti": "Nilai PDRB yang dihitung memakai harga barang/jasa pada tahun berjalan. Angka ini masih mengandung pengaruh kenaikan harga (inflasi).",
            "naik": "Bisa karena produksi benar-benar bertambah, atau karena harga barang/jasa naik, atau keduanya.",
            "turun": "Nilai transaksi ekonomi menurun akibat produksi turun dan/atau harga jatuh.",
            "contoh": "Dipakai untuk melihat besaran ekonomi terkini dan menghitung Pangsa (%) tiap sektor.",
        },
        {
            "istilah": "ADHK (Atas Dasar Harga Konstan)",
            "kategori": "Nilai & Pertumbuhan",
            "badge_color": "green",
            "arti": "Nilai PDRB yang dihitung memakai harga tetap pada satu tahun dasar (umumnya 2010), sehingga pengaruh inflasi dihilangkan.",
            "naik": "Jumlah barang dan jasa yang benar-benar diproduksi (volume riil) bertambah — tanda ekonomi tumbuh sehat.",
            "turun": "Produksi nyata berkurang (ekonomi mengalami kontraksi).",
            "contoh": "ADHK selalu dipakai BPS sebagai dasar menghitung pertumbuhan ekonomi riil (YoY).",
        },
        {
            "istilah": "YoY / Pertumbuhan Riil (%)",
            "kategori": "Nilai & Pertumbuhan",
            "badge_color": "green",
            "arti": "Persentase perubahan nilai ADHK tahun ini dibanding tahun lalu (Year-on-Year).",
            "naik": "Ekonomi tumbuh positif (+). Makin tinggi angkanya, makin cepat laju ekspansi produksi.",
            "turun": "Jika melambat (mis. 5% → 3%) ekonomi tetap tumbuh tapi lebih pelan. Jika negatif (−), berarti ekonomi menyusut/kontraksi.",
            "contoh": "YoY +5,20% artinya produksi riil tahun ini 5,20% lebih besar dibanding tahun lalu.",
        },
        {
            "istilah": "Pangsa / Distribusi (%)",
            "kategori": "Harga & Kontribusi",
            "badge_color": "violet",
            "arti": "Persentase sumbangan suatu sektor atau subsektor terhadap total PDRB ADHB wilayah (jumlah seluruh sektor = 100%).",
            "naik": "Peran sektor tersebut makin dominan dalam struktur ekonomi wilayah.",
            "turun": "Peran sektor mengecil secara relatif (bisa karena sektor lain tumbuh jauh lebih cepat).",
            "contoh": "Jika Industri Pengolahan berpangsa 55%, artinya lebih dari separuh ekonomi daerah ditopang sektor industri.",
        },
        {
            "istilah": "IHI & Inflasi Implisit (%)",
            "kategori": "Harga & Kontribusi",
            "badge_color": "orange",
            "arti": "Indeks Harga Implisit (ADHB ÷ ADHK × 100) mengukur rata-rata tingkat harga barang/jasa di suatu sektor; perubahan tahunannya disebut Inflasi Implisit (%).",
            "naik": "Harga jual/tarif di sektor tersebut naik. Jika Inflasi IHI jauh lebih tinggi dari YoY ADHK, kenaikan nominal lebih banyak karena mahalnya harga.",
            "turun": "Jika Inflasi IHI negatif (−), terjadi deflasi (rata-rata harga barang/jasa turun).",
            "contoh": "IHI 150 berarti harga rata-rata saat ini 1,5 kali lipat dibanding tahun dasar (2010 = 100).",
        },
        {
            "istilah": "SoG (Sumber Pertumbuhan, pp)",
            "kategori": "Harga & Kontribusi",
            "badge_color": "blue",
            "arti": "Source of Growth dalam satuan poin persentase (pp): menunjukkan seberapa besar satu sektor menyumbang angka pertumbuhan YoY total wilayah.",
            "naik": "Sektor tersebut menjadi mesin penggerak utama pertumbuhan ekonomi tahun ini.",
            "turun": "Jika bernilai negatif (−), sektor tersebut menarik turun pertumbuhan ekonomi wilayah.",
            "contoh": "Jika YoY wilayah +5,0% dan SoG Industri +3,2 pp, maka 3,2 poin dari 5,0% pertumbuhan berasal dari Industri.",
        },
        {
            "istilah": "Kelompok Primer · Sekunder · Tersier",
            "kategori": "Struktur & Peringatan",
            "badge_color": "primary",
            "arti": "Pengelompokan 17 sektor KBLI 2009 menjadi 3 kelompok besar agar struktur ekonomi lebih mudah dibaca.",
            "naik": "Pergeseran dari Primer ke Sekunder/Tersier biasanya menandai industrialisasi dan tumbuhnya sektor jasa/perdagangan.",
            "turun": "Dominasi berlebihan pada satu kelompok (>50%) menandakan perlunya diversifikasi agar ekonomi tidak rentan guncangan.",
            "contoh": "Primer = Pertanian & Tambang · Sekunder = Industri, Energi & Konstruksi · Tersier = Perdagangan, Transportasi & Jasa.",
        },
        {
            "istilah": "Anomali & Status Angka (* / **)",
            "kategori": "Struktur & Peringatan",
            "badge_color": "red",
            "arti": "Penanda otomatis bila ada lonjakan/penurunan tajam di luar pola normal (kontraksi, lonjakan ≥10%, inflasi ≥5%, atau outlier statistik).",
            "naik": "Bukan selalu buruk — bisa karena proyek baru, pemulihan pascakrisis, atau lonjakan permintaan. Perlu dicek konteksnya.",
            "turun": "Kontraksi tajam atau deflasi beruntun menjadi sinyal dini perlunya evaluasi kendala produksi/pasar.",
            "contoh": "Tanda * berarti angka sementara dan ** berarti angka sangat sementara sesuai standar publikasi BPS.",
        },
    ]

    with st.container(horizontal=True, vertical_alignment="center"):
        kat_kamus = st.segmented_control(
            "Filter kategori kamus",
            options=["Semua", "Nilai & Pertumbuhan", "Harga & Kontribusi", "Struktur & Peringatan"],
            default="Semua",
            required=True,
            label_visibility="collapsed",
            key="kamus_filter_kat",
        )
        cari_kamus = st.text_input(
            "Cari istilah",
            placeholder="Cari istilah (mis. YoY, ADHK, IHI, inflasi)…",
            label_visibility="collapsed",
            key="kamus_search",
        )

    kamus_view = [
        k
        for k in KAMUS_ITEMS
        if (kat_kamus == "Semua" or k["kategori"] == kat_kamus)
        and (
            not cari_kamus.strip()
            or cari_kamus.strip().lower() in (k["istilah"] + " " + k["arti"] + " " + k["naik"] + " " + k["turun"]).lower()
        )
    ]

    if not kamus_view:
        st.info("Istilah yang dicari tidak ditemukan.")
    else:
        with st.grid(2, gap="small"):
            for item in kamus_view:
                with st.container(border=True, height="stretch"):
                    st.markdown(f"**{item['istilah']}**")
                    st.markdown(f":{item['badge_color']}-badge[{item['kategori']}]")
                    st.markdown(item["arti"])
                    st.markdown(
                        f"- **Jika naik (+):** {item['naik']}\n"
                        f"- **Jika turun (−):** {item['turun']}"
                    )
                    st.space("stretch")
                    st.caption(f"Contoh: {item['contoh']}")

    st.space("small")
    with st.container(border=True):
        st.markdown("**:material/route: Alur singkat menggunakan aplikasi**")
        s1, s2, s3 = st.columns(3)
        with s1:
            st.markdown("**1. Pilih atau unggah data**")
            st.caption("Ganti dataset tersimpan di menu Kategori sektor / Ringkasan makro, atau unggah file CSV/Excel & tarik data luar di menu Input & data luar.")
        with s2:
            st.markdown("**2. Klik sektor untuk detail**")
            st.caption("Klik kartu sektor mana saja untuk melihat rincian subsektor, grafik ADHB/ADHK, rumus perhitungan nyata, faktor, dampak, anomali, dan solusi.")
        with s3:
            st.markdown("**3. Bandingkan & export**")
            st.caption("Bandingkan dua dataset secara visual berdampingan di menu Bandingkan data, lalu unduh laporan Excel lengkap di Export & validasi.")


# ==============================================================================
# HALAMAN 1: KATEGORI SEKTOR (UI UTAMA — KLIK UNTUK DRILL-DOWN)
# ==============================================================================

elif nav_menu == "Kategori sektor":
    sel_sek: str | None = st.session_state.get("selected_sektor")
    sel_sub: str | None = st.session_state.get("selected_subsektor")

    # Pastikan pilihan masih valid terhadap dataset aktif
    kode_aktif_set = set(sektor_df["kode_sektor"].unique().tolist())
    if sel_sek not in kode_aktif_set:
        sel_sek = None
        sel_sub = None
        st.session_state["selected_sektor"] = None
        st.session_state["selected_subsektor"] = None

    # ------------------------------------------------------------------
    # LEVEL 2: DETAIL SUBSEKTOR (DI DALAM SEKTOR)
    # ------------------------------------------------------------------
    if sel_sek is not None and sel_sub is not None:
        seri_sub = sub_df[(sub_df["kode_sektor"] == sel_sek) & (sub_df["subsektor"] == sel_sub)].sort_values("tahun")
        seri_parent = sektor_df[sektor_df["kode_sektor"] == sel_sek].sort_values("tahun")
        nama_sek_induk = str(seri_parent.iloc[0]["nama_sektor"]) if not seri_parent.empty else sel_sek

        with st.container(horizontal=True, vertical_alignment="center"):
            if st.button("Kembali ke sektor", icon=":material/arrow_back:", key="btn_back_to_sek"):
                st.session_state["selected_subsektor"] = None
                st.rerun()
            if st.button("Semua sektor", icon=":material/grid_view:", type="tertiary", key="btn_back_all_from_sub"):
                st.session_state["selected_sektor"] = None
                st.session_state["selected_subsektor"] = None
                st.rerun()

        st.caption(f"Semua sektor  /  [{sel_sek}] {nama_sek_induk}  /  {sel_sub}")
        st.title(sel_sub, icon=":material/subdirectory_arrow_right:", anchor=False)

        if seri_sub.empty:
            st.warning("Data subsektor tidak ditemukan pada dataset aktif.")
            st.stop()

        kode_sub_val = str(seri_sub.iloc[0]["kode_sub"])
        sub_now_df = seri_sub[seri_sub["tahun"] == tahun_fokus]
        sub_now = sub_now_df.iloc[0] if not sub_now_df.empty else seri_sub.iloc[-1]
        thn_tampil_sub = int(sub_now["tahun"])

        st.markdown(
            f":primary-badge[Sektor {sel_sek}] :blue-badge[Sub {kode_sub_val}] "
            f":gray-badge[{sub_now['metode_hitung']}] :gray-badge[Status {thn_tampil_sub}: {sub_now['status_angka']}]"
        )

        # KPI Subsektor (4 kartu sejajar)
        spark_adhb = (seri_sub["adhb"] * faktor_tampil).round(desimal).tolist()
        spark_adhk = (seri_sub["adhk"] * faktor_tampil).round(desimal).tolist()
        with st.grid(4, gap="small"):
            yoy_b = sub_now.get("yoy_adhb_pct")
            st.metric(
                f"ADHB ({thn_tampil_sub})",
                format_nilai_skala(sub_now["adhb"], snap["satuan_input"], satuan_tampilan, desimal),
                delta=None if pd.isna(yoy_b) else f"{format_angka_id(yoy_b, 2, True)}% YoY",
                chart_data=spark_adhb if len(spark_adhb) >= 2 else None,
                border=True,
                height="stretch",
            )
            yoy_k = sub_now.get("yoy_adhk_pct")
            st.metric(
                f"ADHK TD {snap['tahun_dasar']} ({thn_tampil_sub})",
                format_nilai_skala(sub_now["adhk"], snap["satuan_input"], satuan_tampilan, desimal),
                delta=None if pd.isna(yoy_k) else f"{format_angka_id(yoy_k, 2, True)}% riil",
                chart_data=spark_adhk if len(spark_adhk) >= 2 else None,
                border=True,
                height="stretch",
            )
            st.metric(
                f"Pangsa dalam Sektor {sel_sek}",
                f"{format_angka_id(sub_now.get('pangsa_sektor_pct'), 2)}%",
                delta=f"{format_angka_id(sub_now.get('pangsa_adhb_pct'), 2)}% dr total PDRB",
                delta_color="off",
                border=True,
                height="stretch",
            )
            laju_i = sub_now.get("laju_ihi_pct")
            st.metric(
                "Indeks Harga Implisit (IHI)",
                format_angka_id(sub_now.get("ihi"), 2),
                delta=None if pd.isna(laju_i) else f"{format_angka_id(laju_i, 2, True)}% inflasi IHI",
                border=True,
                height="stretch",
            )

        # Diagram sederhana subsektor
        c1, c2 = st.columns(2)
        with c1:
            with st.container(border=True):
                st.markdown(f"**Tren ADHB vs ADHK ({satuan_tampilan})**")
                render_tren_adhb_adhk(
                    seri_sub,
                    satuan_input=snap["satuan_input"],
                    satuan_tampilan=satuan_tampilan,
                    desimal=desimal,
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
            total_df,
            kode_sektor=sel_sek,
            nama_entitas=sel_sub,
            tahun_fokus=thn_tampil_sub,
            satuan_input=snap["satuan_input"],
            satuan_tampilan=satuan_tampilan,
            desimal=desimal,
            kode_sub=kode_sub_val,
            parent_sektor_df=seri_parent,
            level="subsektor",
        )
        _render_blok_penjelasan(paket_sub, judul_metode=sel_sub)

        # Tabel data rapi subsektor
        with st.container(border=True):
            st.markdown(f"**Tabel data bersih & metrik subsektor ({satuan_tampilan})**")
            tbl_sub = seri_sub.sort_values("tahun", ascending=False).copy()
            tbl_sub["adhb_tampil"] = (tbl_sub["adhb"] * faktor_tampil).round(desimal)
            tbl_sub["adhk_tampil"] = (tbl_sub["adhk"] * faktor_tampil).round(desimal)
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
                alt=f"Tabel metrik tahunan subsektor {sel_sub} dalam satuan {satuan_tampilan}",
                column_config={
                    "tahun": st.column_config.NumberColumn("Tahun", format="%d"),
                    "adhb_tampil": st.column_config.NumberColumn(f"ADHB ({sat_short})", format=f"%.{desimal}f"),
                    "adhk_tampil": st.column_config.NumberColumn(f"ADHK ({sat_short})", format=f"%.{desimal}f"),
                    "pangsa_sektor_pct": st.column_config.NumberColumn("Pangsa Sektor (%)", format="%.2f%%"),
                    "pangsa_adhb_pct": st.column_config.NumberColumn("Pangsa PDRB (%)", format="%.2f%%"),
                    "yoy_adhk_pct": st.column_config.NumberColumn("YoY ADHK (%)", format="%.2f%%"),
                    "sog_sektor_pp": st.column_config.NumberColumn("Kontribusi Sektor (pp)", format="%.2f"),
                    "ihi": st.column_config.NumberColumn("IHI", format="%.2f"),
                    "laju_ihi_pct": st.column_config.NumberColumn("Inflasi IHI (%)", format="%.2f%%"),
                    "status_angka": st.column_config.TextColumn("Status"),
                },
            )

    # ------------------------------------------------------------------
    # LEVEL 1: DETAIL SEKTOR (GABUNGAN SEMUA SUBSEKTOR DI DALAMNYA)
    # ------------------------------------------------------------------
    elif sel_sek is not None:
        seri_sek = sektor_df[sektor_df["kode_sektor"] == sel_sek].sort_values("tahun")
        sek_meta = SEKTOR_BY_KODE.get(sel_sek)
        nama_sek = str(seri_sek.iloc[0]["nama_sektor"])
        kelompok_sek = str(seri_sek.iloc[0]["kelompok_makro"])
        icon_sek = sek_meta.icon if sek_meta else ":material/category:"

        if st.button("Kembali ke daftar sektor", icon=":material/arrow_back:", key="btn_back_all"):
            st.session_state["selected_sektor"] = None
            st.session_state["selected_subsektor"] = None
            st.rerun()

        st.caption(f"Semua sektor  /  Sektor {sel_sek}")
        st.title(f"[{sel_sek}] {nama_sek}", icon=icon_sek, anchor=False)

        sek_now_df = seri_sek[seri_sek["tahun"] == tahun_fokus]
        sek_now = sek_now_df.iloc[0] if not sek_now_df.empty else seri_sek.iloc[-1]
        thn_tampil_sek = int(sek_now["tahun"])

        sub_in_sek_all = sub_df[sub_df["kode_sektor"] == sel_sek].copy()
        sub_in_sek_now = sub_in_sek_all[sub_in_sek_all["tahun"] == thn_tampil_sek].sort_values("adhb", ascending=False)
        jml_sub_terdata = int(sub_in_sek_now["subsektor"].nunique())

        st.markdown(
            f"{_kelompok_badge(kelompok_sek)} :primary-badge[{jml_sub_terdata} subsektor tergabung] "
            f":gray-badge[Status {thn_tampil_sek}: {sek_now['status_angka']}]"
        )

        # KPI Sektor (4 kartu sejajar)
        spark_s_adhb = (seri_sek["adhb"] * faktor_tampil).round(desimal).tolist()
        spark_s_adhk = (seri_sek["adhk"] * faktor_tampil).round(desimal).tolist()
        with st.grid(4, gap="small"):
            yoy_b = sek_now.get("yoy_adhb_pct")
            st.metric(
                f"Total ADHB Sektor ({thn_tampil_sek})",
                format_nilai_skala(sek_now["adhb"], snap["satuan_input"], satuan_tampilan, desimal),
                delta=None if pd.isna(yoy_b) else f"{format_angka_id(yoy_b, 2, True)}% YoY nominal",
                chart_data=spark_s_adhb if len(spark_s_adhb) >= 2 else None,
                border=True,
                height="stretch",
            )
            yoy_k = sek_now.get("yoy_adhk_pct")
            st.metric(
                f"Total ADHK TD {snap['tahun_dasar']}",
                format_nilai_skala(sek_now["adhk"], snap["satuan_input"], satuan_tampilan, desimal),
                delta=None if pd.isna(yoy_k) else f"{format_angka_id(yoy_k, 2, True)}% YoY riil",
                chart_data=spark_s_adhk if len(spark_s_adhk) >= 2 else None,
                border=True,
                height="stretch",
            )
            sog_val = sek_now.get("sumber_pertumbuhan_pp")
            st.metric(
                "Pangsa terhadap PDRB",
                f"{format_angka_id(sek_now.get('pangsa_adhb_pct'), 2)}%",
                delta="—" if pd.isna(sog_val) else f"SoG {format_angka_id(sog_val, 2, True)} pp",
                delta_color="off",
                border=True,
                height="stretch",
            )
            laju_i = sek_now.get("laju_ihi_pct")
            st.metric(
                "Indeks Harga Implisit (IHI)",
                format_angka_id(sek_now.get("ihi"), 2),
                delta=None if pd.isna(laju_i) else f"{format_angka_id(laju_i, 2, True)}% inflasi IHI",
                border=True,
                height="stretch",
            )

        # Navigasi internal sektor tanpa tumpang tindih
        sub_view = st.segmented_control(
            "Tampilan detail sektor",
            options=["Subsektor & rincian", "Diagram sektor", "Penjelasan & anomali", "Tabel tahunan"],
            default="Subsektor & rincian",
            required=True,
            key=f"sek_view_{sel_sek}",
            label_visibility="collapsed",
        )

        if sub_view == "Subsektor & rincian":
            st.subheader(f"Daftar subsektor di dalam Sektor {sel_sek} ({thn_tampil_sek})", anchor=False)
            st.caption(
                "Setiap subsektor dihitung terlebih dahulu lalu digabungkan membentuk total sektor ini. "
                "Klik salah satu kartu subsektor untuk melihat diagram, perhitungan, fenomena, dan anomalinya."
            )

            with st.grid(3, gap="small"):
                for _, sr in sub_in_sek_now.iterrows():
                    sub_nm = str(sr["subsektor"])
                    sub_hist = sub_in_sek_all[sub_in_sek_all["subsektor"] == sub_nm]
                    sub_anom = deteksi_anomali_seri(
                        sub_hist, total_df, kode_sektor=sel_sek, nama_entitas=sub_nm, level="subsektor"
                    )
                    n_warn = sum(1 for a in sub_anom if a["tingkat"] in ("tinggi", "sedang"))
                    with st.container(border=True, height="stretch"):
                        hdr_badges = f":blue-badge[{sr['kode_sub']}]"
                        if n_warn > 0:
                            hdr_badges += f" :orange-badge[{n_warn} anomali]"
                        st.markdown(hdr_badges)
                        st.markdown(f"**{sub_nm}**")
                        st.markdown(
                            f"ADHB: **{format_nilai_skala(sr['adhb'], snap['satuan_input'], satuan_tampilan, desimal)}**  \n"
                            f"Pangsa sektor: **{format_angka_id(sr.get('pangsa_sektor_pct'), 2)}%** · "
                            f"YoY: **{format_angka_id(sr.get('yoy_adhk_pct'), 2, True)}%**"
                        )
                        st.space("stretch")
                        if st.button(
                            "Lihat detail subsektor",
                            icon=":material/arrow_forward:",
                            key=f"open_sub_{sel_sek}_{sub_nm}",
                            width="stretch",
                        ):
                            st.session_state["selected_subsektor"] = sub_nm
                            st.rerun()

            if jml_sub_terdata > 1:
                st.space("small")
                c_s1, c_s2 = st.columns(2)
                with c_s1:
                    with st.container(border=True):
                        st.markdown(f"**Komposisi ADHB subsektor ({satuan_tampilan})**")
                        comp_df = sub_in_sek_now.copy()
                        comp_df["adhb_skala"] = comp_df["adhb"] * faktor_tampil
                        render_bar_horizontal(
                            comp_df,
                            label_col="subsektor",
                            value_col="adhb_skala",
                            value_label=f"ADHB ({sat_short})",
                            alt_text=f"Perbandingan ADHB subsektor dalam Sektor {sel_sek} tahun {thn_tampil_sek}",
                            key=f"bar_sub_in_{sel_sek}",
                            desimal=desimal,
                        )
                with c_s2:
                    with st.container(border=True):
                        st.markdown(f"**Pangsa subsektor dalam Sektor {sel_sek} (%)**")
                        render_donut_pangsa(
                            sub_in_sek_now,
                            label_col="subsektor",
                            value_col="pangsa_sektor_pct",
                            alt_text=f"Struktur pangsa subsektor dalam Sektor {sel_sek} tahun {thn_tampil_sek}",
                            key=f"donut_sub_in_{sel_sek}",
                        )

            # Katalog referensi subsektor resmi KBLI 2009 (dari PDF BAB II)
            katalog_subs = SUBSEKTORS_BY_SEKTOR.get(sel_sek, [])
            if katalog_subs:
                with st.expander(
                    f"Referensi cakupan & kata kunci subsektor resmi KBLI 2009 untuk Sektor {sel_sek} ({len(katalog_subs)} subkategori)",
                    icon=":material/menu_book:",
                ):
                    ref_df = pd.DataFrame(
                        [
                            {
                                "Kode": ks.kode_sub,
                                "Subsektor": ks.nama,
                                "KBLI": ks.kbli_codes,
                                "Metode ADHK": ks.metode_adhk,
                                "Kata Kunci": ", ".join(ks.keywords[:6]),
                            }
                            for ks in katalog_subs
                        ]
                    )
                    st.dataframe(
                        ref_df,
                        hide_index=True,
                        alt=f"Referensi subsektor KBLI 2009 untuk Sektor {sel_sek}",
                    )

        elif sub_view == "Diagram sektor":
            c1, c2 = st.columns(2)
            with c1:
                with st.container(border=True):
                    st.markdown(f"**Tren ADHB vs ADHK Sektor {sel_sek} ({satuan_tampilan})**")
                    render_tren_adhb_adhk(
                        seri_sek,
                        satuan_input=snap["satuan_input"],
                        satuan_tampilan=satuan_tampilan,
                        desimal=desimal,
                        judul_entitas=nama_sek,
                        key=f"chart_sek_tren_{sel_sek}",
                    )
            with c2:
                with st.container(border=True):
                    st.markdown("**Laju pertumbuhan riil YoY & inflasi implisit (%)**")
                    render_yoy_dan_ihi(
                        seri_sek,
                        judul_entitas=nama_sek,
                        key=f"chart_sek_yoy_{sel_sek}",
                    )

        elif sub_view == "Penjelasan & anomali":
            paket_sek = buat_penjelasan_lengkap(
                seri_sek,
                total_df,
                kode_sektor=sel_sek,
                nama_entitas=nama_sek,
                tahun_fokus=thn_tampil_sek,
                satuan_input=snap["satuan_input"],
                satuan_tampilan=satuan_tampilan,
                desimal=desimal,
                level="sektor",
            )
            _render_blok_penjelasan(paket_sek, judul_metode=f"Sektor {sel_sek}")

        else:  # Tabel tahunan
            with st.container(border=True):
                st.markdown(f"**Ringkasan tahunan Sektor {sel_sek} ({satuan_tampilan})**")
                t_sek = seri_sek.sort_values("tahun", ascending=False).copy()
                t_sek["adhb_tampil"] = (t_sek["adhb"] * faktor_tampil).round(desimal)
                t_sek["adhk_tampil"] = (t_sek["adhk"] * faktor_tampil).round(desimal)
                st.dataframe(
                    t_sek[
                        [
                            "tahun",
                            "jml_subsektor",
                            "adhb_tampil",
                            "adhk_tampil",
                            "pangsa_adhb_pct",
                            "yoy_adhk_pct",
                            "sumber_pertumbuhan_pp",
                            "ihi",
                            "laju_ihi_pct",
                            "status_angka",
                        ]
                    ],
                    hide_index=True,
                    alt=f"Tabel metrik tahunan Sektor {sel_sek} dalam satuan {satuan_tampilan}",
                    column_config={
                        "tahun": st.column_config.NumberColumn("Tahun", format="%d"),
                        "jml_subsektor": st.column_config.NumberColumn("Subsektor", format="%d"),
                        "adhb_tampil": st.column_config.NumberColumn(f"ADHB ({sat_short})", format=f"%.{desimal}f"),
                        "adhk_tampil": st.column_config.NumberColumn(f"ADHK ({sat_short})", format=f"%.{desimal}f"),
                        "pangsa_adhb_pct": st.column_config.NumberColumn("Pangsa (%)", format="%.2f%%"),
                        "yoy_adhk_pct": st.column_config.NumberColumn("YoY ADHK (%)", format="%.2f%%"),
                        "sumber_pertumbuhan_pp": st.column_config.NumberColumn("SoG (pp)", format="%.2f"),
                        "ihi": st.column_config.NumberColumn("IHI", format="%.2f"),
                        "laju_ihi_pct": st.column_config.NumberColumn("Inflasi IHI (%)", format="%.2f%%"),
                        "status_angka": st.column_config.TextColumn("Status"),
                    },
                )

    # ------------------------------------------------------------------
    # LEVEL 0: BERANDA — PILIH DATASET & GRID KATEGORI SEKTOR
    # ------------------------------------------------------------------
    else:
        st.title("Kategori sektor PDRB", icon=":material/grid_view:", anchor=False)
        _render_dataset_switcher("home")
        st.caption(
            f"{snap['wilayah']} · Tahun fokus {tahun_fokus} · Satuan tampilan {satuan_tampilan} · "
            "Klik salah satu kategori sektor untuk membuka diagram, subsektor, perhitungan, fenomena, dan anomali."
        )

        # Toolbar filter sektor (rapi, satu baris)
        with st.container(horizontal=True, vertical_alignment="center"):
            kelompok_opts = ["Semua"] + [k for k in KELOMPOK_URUTAN if k in sektor_df["kelompok_makro"].unique()]
            filter_kelompok = st.segmented_control(
                "Filter kelompok ekonomi",
                options=kelompok_opts,
                default="Semua",
                required=True,
                label_visibility="collapsed",
                key="home_filter_kelompok",
            )
            cari_teks = st.text_input(
                "Cari sektor atau subsektor",
                placeholder="Cari kode, nama sektor, atau subsektor…",
                label_visibility="collapsed",
                key="home_search",
            )

        sek_view = sektor_df[sektor_df["tahun"] == tahun_fokus].copy()
        if filter_kelompok != "Semua":
            sek_view = sek_view[sek_view["kelompok_makro"] == filter_kelompok]
        if cari_teks.strip():
            q = cari_teks.strip().lower()
            sub_match_kodes = set(
                sub_df[sub_df["subsektor"].str.lower().str.contains(q, na=False)]["kode_sektor"].unique()
            )
            sek_view = sek_view[
                sek_view["kode_sektor"].str.lower().str.contains(q, na=False)
                | sek_view["nama_sektor"].str.lower().str.contains(q, na=False)
                | sek_view["kode_sektor"].isin(sub_match_kodes)
            ]

        if sek_view.empty:
            st.info("Tidak ada sektor yang cocok dengan filter pencarian.")
        else:
            with st.grid(3, gap="small"):
                for _, row_s in sek_view.iterrows():
                    kode = str(row_s["kode_sektor"])
                    meta = SEKTOR_BY_KODE.get(kode)
                    icon_txt = meta.icon if meta else ":material/category:"
                    nama_card = meta.nama_singkat if meta else str(row_s["nama_sektor"])

                    seri_s_all = sektor_df[sektor_df["kode_sektor"] == kode]
                    anom_s = deteksi_anomali_seri(
                        seri_s_all, total_df, kode_sektor=kode, nama_entitas=str(row_s["nama_sektor"]), level="sektor"
                    )
                    n_warn = sum(
                        1
                        for a in anom_s
                        if a["tingkat"] in ("tinggi", "sedang") and a["tahun"] == str(tahun_fokus)
                    )

                    with st.container(border=True, height="stretch"):
                        st.markdown(f"**{icon_txt} {kode}. {nama_card}**")
                        badge_line = _kelompok_badge(str(row_s["kelompok_makro"]))
                        if n_warn > 0:
                            badge_line += f" :orange-badge[{n_warn} anomali]"
                        st.markdown(badge_line)
                        st.markdown(
                            f"ADHB: **{format_nilai_skala(row_s['adhb'], snap['satuan_input'], satuan_tampilan, desimal)}**  \n"
                            f"ADHK: **{format_nilai_skala(row_s['adhk'], snap['satuan_input'], satuan_tampilan, desimal)}**  \n"
                            f"Pangsa: **{format_angka_id(row_s.get('pangsa_adhb_pct'), 2)}%** · "
                            f"YoY: **{format_angka_id(row_s.get('yoy_adhk_pct'), 2, True)}%**"
                        )
                        st.caption(f"{int(row_s['jml_subsektor'])} subsektor terdata")
                        st.space("stretch")
                        if st.button(
                            "Lihat detail",
                            icon=":material/arrow_forward:",
                            key=f"card_open_{kode}",
                            width="stretch",
                        ):
                            st.session_state["selected_sektor"] = kode
                            st.session_state["selected_subsektor"] = None
                            st.rerun()

        st.space("small")
        _render_analisis_makro("home")


# ==============================================================================
# HALAMAN 2: RINGKASAN MAKRO
# ==============================================================================

elif nav_menu == "Ringkasan makro":
    st.title("Ringkasan makro PDRB", icon=":material/monitoring:", anchor=False)
    _render_dataset_switcher("makro")
    st.caption(f"{snap['wilayah']} · Tahun fokus {tahun_fokus} · Satuan tampilan {satuan_tampilan}")

    c1, c2 = st.columns(2)
    with c1:
        with st.container(border=True):
            st.markdown(f"**Tren total ADHB vs ADHK ({satuan_tampilan})**")
            render_tren_adhb_adhk(
                total_df,
                satuan_input=snap["satuan_input"],
                satuan_tampilan=satuan_tampilan,
                desimal=desimal,
                judul_entitas=snap["wilayah"],
                key="makro_tren_total",
                adhb_col="total_adhb",
                adhk_col="total_adhk",
            )
    with c2:
        with st.container(border=True):
            st.markdown("**Pertumbuhan ekonomi riil vs inflasi implisit (%)**")
            render_yoy_dan_ihi(
                total_df,
                judul_entitas=snap["wilayah"],
                key="makro_yoy_ihi",
            )

    sek_t = sektor_df[sektor_df["tahun"] == tahun_fokus].copy()
    c3, c4 = st.columns([3, 2])
    with c3:
        with st.container(border=True):
            metrik_bar = st.segmented_control(
                "Metrik peringkat sektor",
                options=["Pangsa ADHB (%)", "YoY ADHK (%)", f"ADHB ({sat_short})", f"ADHK ({sat_short})"],
                default="Pangsa ADHB (%)",
                required=True,
                key="makro_bar_metric",
                label_visibility="collapsed",
            )
            sek_t["label_sek"] = sek_t["kode_sektor"] + " — " + sek_t["nama_sektor"]
            sek_t["adhb_skala"] = sek_t["adhb"] * faktor_tampil
            sek_t["adhk_skala"] = sek_t["adhk"] * faktor_tampil
            if metrik_bar == "Pangsa ADHB (%)":
                render_bar_horizontal(
                    sek_t,
                    label_col="label_sek",
                    value_col="pangsa_adhb_pct",
                    value_label="Pangsa (%)",
                    alt_text=f"Peringkat pangsa ADHB per sektor tahun {tahun_fokus}",
                    key="makro_bar_pangsa",
                    is_pct=True,
                )
            elif metrik_bar == "YoY ADHK (%)":
                render_bar_horizontal(
                    sek_t,
                    label_col="label_sek",
                    value_col="yoy_adhk_pct",
                    value_label="YoY ADHK (%)",
                    alt_text=f"Peringkat pertumbuhan riil YoY per sektor tahun {tahun_fokus}",
                    key="makro_bar_yoy",
                    is_pct=True,
                )
            elif metrik_bar == f"ADHB ({sat_short})":
                render_bar_horizontal(
                    sek_t,
                    label_col="label_sek",
                    value_col="adhb_skala",
                    value_label=f"ADHB ({sat_short})",
                    alt_text=f"Peringkat nilai ADHB per sektor tahun {tahun_fokus}",
                    key="makro_bar_adhb",
                    desimal=desimal,
                )
            else:
                render_bar_horizontal(
                    sek_t,
                    label_col="label_sek",
                    value_col="adhk_skala",
                    value_label=f"ADHK ({sat_short})",
                    alt_text=f"Peringkat nilai ADHK per sektor tahun {tahun_fokus}",
                    key="makro_bar_adhk",
                    desimal=desimal,
                )
    with c4:
        with st.container(border=True):
            st.markdown(f"**Struktur kelompok ekonomi ({tahun_fokus})**")
            mak_t = makro_df[makro_df["tahun"] == tahun_fokus]
            render_donut_pangsa(
                mak_t,
                label_col="kelompok_makro",
                value_col="pangsa_adhb_pct",
                alt_text=f"Struktur pangsa kelompok Primer, Sekunder, dan Tersier tahun {tahun_fokus}",
                key="makro_donut_kelompok",
            )

    _render_analisis_makro("makro")

    with st.container(border=True):
        st.markdown(f"**Tabel ringkasan makro tahunan ({satuan_tampilan})**")
        t_show = total_df.sort_values("tahun", ascending=False).copy()
        t_show["adhb_t"] = (t_show["total_adhb"] * faktor_tampil).round(desimal)
        t_show["adhk_t"] = (t_show["total_adhk"] * faktor_tampil).round(desimal)
        cols_makro = ["tahun", "adhb_t", "adhk_t", "yoy_adhb_pct", "yoy_adhk_pct", "ihi", "laju_ihi_pct", "status_angka"]
        if audit_math["has_penduduk"]:
            t_show["kapita_t"] = (t_show["pdrb_per_kapita_adhb"] * faktor_tampil).round(desimal)
            cols_makro.insert(-1, "penduduk")
            cols_makro.insert(-1, "kapita_t")
        st.dataframe(
            t_show[cols_makro],
            hide_index=True,
            alt=f"Tabel ringkasan makro PDRB tahunan {snap['wilayah']}",
            column_config={
                "tahun": st.column_config.NumberColumn("Tahun", format="%d"),
                "adhb_t": st.column_config.NumberColumn(f"ADHB ({sat_short})", format=f"%.{desimal}f"),
                "adhk_t": st.column_config.NumberColumn(f"ADHK ({sat_short})", format=f"%.{desimal}f"),
                "yoy_adhb_pct": st.column_config.NumberColumn("YoY ADHB (%)", format="%.2f%%"),
                "yoy_adhk_pct": st.column_config.NumberColumn("YoY ADHK (%)", format="%.2f%%"),
                "ihi": st.column_config.NumberColumn("IHI", format="%.2f"),
                "laju_ihi_pct": st.column_config.NumberColumn("Inflasi IHI (%)", format="%.2f%%"),
                "penduduk": st.column_config.NumberColumn("Penduduk", format="%,.0f"),
                "kapita_t": st.column_config.NumberColumn(f"PDRB/Kapita ({sat_short})", format=f"%.{desimal}f"),
                "status_angka": st.column_config.TextColumn("Status"),
            },
        )


# ==============================================================================
# HALAMAN 3: INPUT DATA, AMBIL DATA LUAR & KALKULATOR ADHB/ADHK
# ==============================================================================

elif nav_menu == "Input & data luar":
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

    # ------------------------------------------------------------------
    # SUB-FLOW A: UNGGAH FILE CSV / EXCEL (ANALISIS OTOMATIS -> 1 KLIK MASUK)
    # ------------------------------------------------------------------
    if mode_input == "Unggah file CSV / Excel":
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
                calc_auto: dict[str, Any] = hasil_pra["hasil_calc"]

                with st.container(border=True):
                    st.markdown("**:material/fact_check: Hasil analisis otomatis pra-impor**")
                    st.caption(
                        "Sistem sudah memeriksa struktur file, membersihkan angka/baris total, memetakan subsektor ke sektor, "
                        "dan menghitung ADHB/ADHK secara otomatis."
                    )
                    with st.grid(4, gap="small"):
                        st.metric("Format terdeteksi", hasil_pra["format_tabel"].split("(")[0].strip(), border=True, height="stretch")
                        st.metric("Periode & baris valid", f"{hasil_pra['rentang_tahun']}", delta=f"{len(c_auto):,} baris bersih ({len(a_auto)} disaring)", delta_color="off", border=True, height="stretch")
                        st.metric("Cakupan kategori", f"{c_auto['kode_sektor'].nunique()} sektor", delta=f"{c_auto['subsektor'].nunique()} subsektor", delta_color="off", border=True, height="stretch")
                        st.metric("Metode ADHB/ADHK", hasil_pra["metode_label"].split("(")[0].strip(), delta=f"Satuan: {hasil_pra['satuan_auto']}", delta_color="off", border=True, height="stretch")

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
                        sid, _ = _aktifkan_snapshot(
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
                        _selesai_proses_dan_buka_sektor(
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
                        st.number_input("Asumsi inflasi rata-rata per tahun (%)", min_value=-10.0, max_value=50.0, value=3.0, step=0.25, key="up_inf_flat")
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
                        sid, _ = _aktifkan_snapshot(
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
                        _selesai_proses_dan_buka_sektor(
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
                sid, _ = _aktifkan_snapshot(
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
                _selesai_proses_dan_buka_sektor(
                    f"Contoh data tanpa ADHB/ADHK berhasil dihitung otomatis & masuk ke sistem (ID #{sid})."
                )

    # ------------------------------------------------------------------
    # SUB-FLOW B: AMBIL DATA OTOMATIS DARI LUAR (API RESMI / URL PUBLIK)
    # ------------------------------------------------------------------
    elif mode_input == "Cari data dari luar":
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
                        sid, _ = _aktifkan_snapshot(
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
                        _selesai_proses_dan_buka_sektor(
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
                        st.error(f"Pencarian BPS WebAPI gagal: {err}")

            res_bps = st.session_state.get("bps_search_results")
            if isinstance(res_bps, pd.DataFrame) and not res_bps.empty:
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
                                sid, _ = _aktifkan_snapshot(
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
                                _selesai_proses_dan_buka_sektor(
                                    f"Data BPS '{judul_bps}' ({len(c_df):,} baris bersih) berhasil dianalisis & masuk ke sistem (ID #{sid})."
                                )
                        except Exception as err:
                            st.error(f"Gagal menarik variabel BPS: {err}")

        else:  # URL Publik CSV / Excel
            st.caption("Tempel tautan langsung ke file CSV atau Excel (.xlsx) publik (mis. portal Satu Data atau GitHub Raw).")
            with st.container(horizontal=True, vertical_alignment="bottom"):
                url_in = st.text_input("Tautan URL CSV / Excel", placeholder="https://contoh.go.id/data_pdrb.csv", key="ext_url_in")
                if st.button("Unduh pratinjau", icon=":material/cloud_download:", key="btn_url_fetch"):
                    with st.spinner("Mengunduh berkas dari URL…"):
                        try:
                            sh_dict, clean_u = ambil_dari_url_publik(url_in)
                            st.session_state["remote_sheets"] = sh_dict
                            st.session_state["remote_url_loaded"] = clean_u
                        except Exception as err:
                            st.error(f"Gagal mengunduh URL: {err}")

            rem_sheets = st.session_state.get("remote_sheets")
            if isinstance(rem_sheets, dict) and rem_sheets:
                sh_rem = list(rem_sheets.keys())[0]
                rem_df = rem_sheets[sh_rem]
                if len(deteksi_kolom_tahun_lebar(list(rem_df.columns))) >= 2:
                    rem_df = gabung_tabel_wide_adhb_adhk(rem_df, None)
                st.dataframe(rem_df.head(20), hide_index=True, alt="Pratinjau data yang diunduh dari URL publik")
                rem_map = deteksi_mapping_kolom(list(rem_df.columns))
                rem_metode = deteksi_rekomendasi_metode(rem_map)
                if st.button("Analisis data URL & masukkan ke sistem", type="primary", icon=":material/save:", key="btn_url_save"):
                    idx_rem: dict[int, float] = {}
                    if rem_metode in ("deflasi_dari_adhb", "reflasi_dari_adhk") and rem_map.get("indeks_harga") is None and rem_map.get("tahun"):
                        thn_r = sorted(pd.to_numeric(rem_df[rem_map["tahun"]], errors="coerce").dropna().astype(int).unique().tolist())
                        idx_rem = bangun_ihi_otomatis_id(thn_r, 2010)
                    c_df, a_df = proses_data_mentah(rem_df, rem_map, metode_hitung=rem_metode, indeks_harga_map=idx_rem)
                    if c_df.empty:
                        st.error("Data URL tidak menghasilkan baris valid. Periksa format kolom atau gunakan tab Unggah File.")
                    else:
                        sid, _ = _aktifkan_snapshot(
                            judul="Import URL Publik",
                            wilayah="Data Eksternal (URL)",
                            sumber_tipe="eksternal_url",
                            sumber_detail=st.session_state.get("remote_url_loaded", ""),
                            satuan_input="Juta Rp",
                            tahun_dasar=2010,
                            raw_df=rem_df,
                            clean_df=c_df,
                            audit_df=a_df,
                        )
                        _selesai_proses_dan_buka_sektor(
                            f"Data dari URL berhasil dianalisis & masuk ke sistem (ID #{sid})."
                        )

    # ------------------------------------------------------------------
    # SUB-FLOW D: KALKULATOR MANDIRI ADHB & ADHK (INTERAKTIF)
    # ------------------------------------------------------------------
    else:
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
                params_k["volume"] = float(ck1.number_input("Volume produksi tahun berjalan (Q_t)", min_value=0.0, value=100_000.0, step=1000.0))
                params_k["harga_berlaku"] = float(ck1.number_input("Harga per unit tahun berjalan (P_t)", min_value=0.0, value=6_500.0, step=100.0))
                params_k["harga_dasar"] = float(ck2.number_input("Harga per unit tahun dasar (P_0)", min_value=0.0, value=4_200.0, step=100.0))
                params_k["rasio_ntb"] = float(ck2.slider("Rasio Nilai Tambah Bruto (NTB)", min_value=0.05, max_value=1.0, value=0.70, step=0.01))
            elif kalk_metode == "ekstrapolasi":
                params_k["adhk_basis"] = float(ck1.number_input("Nilai ADHK tahun dasar (ADHK_0)", min_value=0.0, value=5_000_000.0, step=100_000.0))
                params_k["indeks_produksi"] = float(ck1.number_input("Indeks produksi tahun berjalan (TD=100)", min_value=0.0, value=124.5, step=0.5))
                params_k["indeks_harga"] = float(ck2.number_input("Indeks harga / IHI tahun berjalan (TD=100)", min_value=1.0, value=155.0, step=0.5))
            elif kalk_metode == "deflasi":
                params_k["adhb"] = float(ck1.number_input("Nilai nominal / ADHB tahun berjalan", min_value=0.0, value=8_500_000.0, step=100_000.0))
                params_k["indeks_harga"] = float(ck2.number_input("Indeks harga deflator (IHK/IHP/IHPB, TD=100)", min_value=1.0, value=152.0, step=0.5))
            elif kalk_metode == "ntb":
                params_k["output_adhb"] = float(ck1.number_input("Output berlaku (ADHB)", min_value=0.0, value=12_000_000.0, step=100_000.0))
                params_k["konsumsi_antara_adhb"] = float(ck1.number_input("Konsumsi / biaya antara berlaku", min_value=0.0, value=4_500_000.0, step=100_000.0))
                params_k["indeks_harga"] = float(ck2.number_input("Indeks harga deflator (TD=100)", min_value=1.0, value=150.0, step=0.5))
                params_k["pakai_ka_konstan"] = 0.0
            else:
                params_k["belanja_pegawai"] = float(ck1.number_input("Belanja pegawai / upah & gaji", min_value=0.0, value=650_000.0, step=10_000.0))
                params_k["surplus_usaha"] = float(ck1.number_input("Surplus usaha / laba", min_value=0.0, value=180_000.0, step=10_000.0))
                params_k["penyusutan"] = float(ck2.number_input("Penyusutan", min_value=0.0, value=75_000.0, step=5_000.0))
                params_k["pajak_neto"] = float(ck2.number_input("Pajak tak langsung neto", min_value=0.0, value=25_000.0, step=5_000.0))
                params_k["indeks_harga"] = float(ck2.number_input("Indeks harga deflator (TD=100)", min_value=1.0, value=160.0, step=0.5))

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


# ==============================================================================
# HALAMAN 4: BANDINGKAN DATA (VISUAL BERDAMPINGAN MIRIP MENU UTAMA)
# ==============================================================================

elif nav_menu == "Bandingkan data":
    st.title("Bandingkan dua dataset secara visual", icon=":material/compare_arrows:", anchor=False)
    st.caption(
        "Pilih dua dataset (atau dua tahun berbeda dari dataset yang sama) untuk membandingkan makro, "
        "grafik, serta kartu kategori sektor secara berdampingan."
    )

    hist_df = daftar_riwayat()
    if hist_df.empty:
        st.info("Belum ada dataset tersimpan untuk dibandingkan.")
    else:
        id_opts = [int(x) for x in hist_df["id"].tolist()]
        lbl_map = {int(r["id"]): f"#{int(r['id'])} · {r['judul']} ({r['rentang_tahun']})" for _, r in hist_df.iterrows()}

        # Pemilih Data A vs Data B
        col_pa, col_pb = st.columns(2)
        with col_pa:
            with st.container(border=True):
                st.markdown(":primary-badge[Data A]")
                id_a = int(st.selectbox("Pilih Dataset A", options=id_opts, index=0, format_func=lambda i: lbl_map[i], key="vis_cmp_a"))
        with col_pb:
            with st.container(border=True):
                st.markdown(":blue-badge[Data B]")
                def_b_idx = 1 if len(id_opts) > 1 else 0
                id_b = int(st.selectbox("Pilih Dataset B", options=id_opts, index=def_b_idx, format_func=lambda i: lbl_map[i], key="vis_cmp_b"))

        rec_a = muat_riwayat(id_a)
        rec_b = muat_riwayat(id_b)
        if rec_a is None or rec_b is None:
            st.error("Gagal memuat salah satu dataset yang dipilih.")
            st.stop()

        calc_a = _hitung_cache(rec_a["clean_df"].to_json(orient="records"))
        calc_b = _hitung_cache(rec_b["clean_df"].to_json(orient="records"))
        meta_a, meta_b = rec_a["meta"], rec_b["meta"]
        tot_a, tot_b = calc_a["total_df"], calc_b["total_df"]
        sek_a_all, sek_b_all = calc_a["sektor_df"], calc_b["sektor_df"]
        sub_a_all, sub_b_all = calc_a["sub_df"], calc_b["sub_df"]

        thn_a_opts = sorted(tot_a["tahun"].unique().tolist(), reverse=True)
        thn_b_opts = sorted(tot_b["tahun"].unique().tolist(), reverse=True)
        ct_a, ct_b = st.columns(2)
        thn_a = int(ct_a.selectbox("Tahun fokus Data A", options=thn_a_opts, index=0, key=f"cmp_thn_a_{id_a}"))
        def_tb_idx = 1 if (id_a == id_b and len(thn_b_opts) > 1) else 0
        thn_b = int(ct_b.selectbox("Tahun fokus Data B", options=thn_b_opts, index=def_tb_idx, key=f"cmp_thn_b_{id_b}"))

        lbl_short_a = f"A: {meta_a['wilayah'][:18]} ({thn_a})"
        lbl_short_b = f"B: {meta_b['wilayah'][:18]} ({thn_b})"
        if lbl_short_a == lbl_short_b:
            lbl_short_a = f"Data A #{id_a} ({thn_a})"
            lbl_short_b = f"Data B #{id_b} ({thn_b})"

        row_ta = tot_a[tot_a["tahun"] == thn_a].iloc[0]
        row_tb = tot_b[tot_b["tahun"] == thn_b].iloc[0]

        # Cek apakah pengguna sedang masuk ke drill-down perbandingan 1 sektor
        cmp_sek_sel: str | None = st.session_state.get("compare_sektor_kode")
        if cmp_sek_sel is not None:
            if st.button("Kembali ke perbandingan semua sektor", icon=":material/arrow_back:", key="btn_cmp_back"):
                st.session_state["compare_sektor_kode"] = None
                st.rerun()

            sek_meta_c = SEKTOR_BY_KODE.get(cmp_sek_sel)
            nama_c = sek_meta_c.nama if sek_meta_c else f"Sektor {cmp_sek_sel}"
            st.subheader(f"Perbandingan detail: [{cmp_sek_sel}] {nama_c}", anchor=False)

            sa_hist = sek_a_all[sek_a_all["kode_sektor"] == cmp_sek_sel].sort_values("tahun")
            sb_hist = sek_b_all[sek_b_all["kode_sektor"] == cmp_sek_sel].sort_values("tahun")

            cd1, cd2 = st.columns(2)
            with cd1:
                with st.container(border=True):
                    st.markdown(f":primary-badge[Data A] **{meta_a['judul']} ({thn_a})**")
                    if sa_hist.empty:
                        st.caption("Sektor ini tidak tersedia pada Data A.")
                    else:
                        render_tren_adhb_adhk(
                            sa_hist,
                            satuan_input=meta_a["satuan_input"],
                            satuan_tampilan=satuan_tampilan,
                            desimal=desimal,
                            judul_entitas=f"{nama_c} (Data A)",
                            key=f"cmp_det_a_{id_a}_{cmp_sek_sel}",
                            height=270,
                        )
                        subs_a = sub_a_all[(sub_a_all["kode_sektor"] == cmp_sek_sel) & (sub_a_all["tahun"] == thn_a)]
                        if not subs_a.empty:
                            st.caption(f"Subsektor pada Data A ({thn_a}):")
                            st.dataframe(
                                subs_a[["subsektor", "pangsa_sektor_pct", "yoy_adhk_pct"]],
                                hide_index=True,
                                alt=f"Daftar subsektor Data A pada Sektor {cmp_sek_sel}",
                                column_config={
                                    "subsektor": st.column_config.TextColumn("Subsektor"),
                                    "pangsa_sektor_pct": st.column_config.NumberColumn("Pangsa (%)", format="%.2f%%"),
                                    "yoy_adhk_pct": st.column_config.NumberColumn("YoY (%)", format="%.2f%%"),
                                },
                            )
            with cd2:
                with st.container(border=True):
                    st.markdown(f":blue-badge[Data B] **{meta_b['judul']} ({thn_b})**")
                    if sb_hist.empty:
                        st.caption("Sektor ini tidak tersedia pada Data B.")
                    else:
                        render_tren_adhb_adhk(
                            sb_hist,
                            satuan_input=meta_b["satuan_input"],
                            satuan_tampilan=satuan_tampilan,
                            desimal=desimal,
                            judul_entitas=f"{nama_c} (Data B)",
                            key=f"cmp_det_b_{id_b}_{cmp_sek_sel}",
                            height=270,
                        )
                        subs_b = sub_b_all[(sub_b_all["kode_sektor"] == cmp_sek_sel) & (sub_b_all["tahun"] == thn_b)]
                        if not subs_b.empty:
                            st.caption(f"Subsektor pada Data B ({thn_b}):")
                            st.dataframe(
                                subs_b[["subsektor", "pangsa_sektor_pct", "yoy_adhk_pct"]],
                                hide_index=True,
                                alt=f"Daftar subsektor Data B pada Sektor {cmp_sek_sel}",
                                column_config={
                                    "subsektor": st.column_config.TextColumn("Subsektor"),
                                    "pangsa_sektor_pct": st.column_config.NumberColumn("Pangsa (%)", format="%.2f%%"),
                                    "yoy_adhk_pct": st.column_config.NumberColumn("YoY (%)", format="%.2f%%"),
                                },
                            )
        else:
            # Ringkasan makro berdampingan A vs B
            cm_a, cm_b = st.columns(2)
            with cm_a:
                with st.container(border=True):
                    st.markdown(f":primary-badge[Data A] **{meta_a['wilayah']} ({thn_a})**")
                    st.markdown(
                        f"ADHB: **{format_nilai_skala(row_ta['total_adhb'], meta_a['satuan_input'], satuan_tampilan, desimal)}** · "
                        f"ADHK: **{format_nilai_skala(row_ta['total_adhk'], meta_a['satuan_input'], satuan_tampilan, desimal)}**  \n"
                        f"Pertumbuhan Riil YoY: **{format_angka_id(row_ta.get('yoy_adhk_pct'), 2, True)}%** · "
                        f"IHI: **{format_angka_id(row_ta.get('ihi'), 2)}**"
                    )
            with cm_b:
                with st.container(border=True):
                    st.markdown(f":blue-badge[Data B] **{meta_b['wilayah']} ({thn_b})**")
                    st.markdown(
                        f"ADHB: **{format_nilai_skala(row_tb['total_adhb'], meta_b['satuan_input'], satuan_tampilan, desimal)}** · "
                        f"ADHK: **{format_nilai_skala(row_tb['total_adhk'], meta_b['satuan_input'], satuan_tampilan, desimal)}**  \n"
                        f"Pertumbuhan Riil YoY: **{format_angka_id(row_tb.get('yoy_adhk_pct'), 2, True)}%** · "
                        f"IHI: **{format_angka_id(row_tb.get('ihi'), 2)}**"
                    )

            # Grafik perbandingan sektor berdampingan
            sek_a_t = sek_a_all[sek_a_all["tahun"] == thn_a].copy()
            sek_b_t = sek_b_all[sek_b_all["tahun"] == thn_b].copy()
            with st.container(border=True):
                with st.container(horizontal=True, vertical_alignment="center"):
                    st.markdown("**Grafik perbandingan sektor (Data A vs Data B)**")
                    cmp_metric = st.segmented_control(
                        "Metrik grafik perbandingan",
                        options=["ADHB", "Pangsa (%)", "YoY ADHK (%)"],
                        default="ADHB",
                        required=True,
                        key="cmp_chart_metric",
                        label_visibility="collapsed",
                    )
                m_key = {"ADHB": "adhb", "Pangsa (%)": "pangsa_adhb_pct", "YoY ADHK (%)": "yoy_adhk_pct"}[cmp_metric]
                render_komparasi_sektor_grouped(
                    sek_a_t,
                    sek_b_t,
                    label_a=lbl_short_a,
                    label_b=lbl_short_b,
                    satuan_input_a=meta_a["satuan_input"],
                    satuan_input_b=meta_b["satuan_input"],
                    satuan_tampilan=satuan_tampilan,
                    desimal=desimal,
                    metrik=m_key,
                    key=f"vis_cmp_bar_{id_a}_{thn_a}_{id_b}_{thn_b}_{m_key}",
                )

            # Grid kartu perbandingan sektor (mirip menu utama!)
            st.subheader("Perbandingan kartu kategori sektor", anchor=False)
            with st.container(horizontal=True, vertical_alignment="center"):
                cmp_kel = st.segmented_control(
                    "Filter kelompok perbandingan",
                    options=["Semua", "Primer", "Sekunder", "Tersier / Jasa"],
                    default="Semua",
                    required=True,
                    key="cmp_filter_kel",
                    label_visibility="collapsed",
                )
                cmp_q = st.text_input(
                    "Cari sektor perbandingan",
                    placeholder="Cari kode atau nama sektor…",
                    label_visibility="collapsed",
                    key="cmp_search",
                )

            gab_sek = sek_a_t[["kode_sektor", "nama_sektor", "kelompok_makro", "adhb", "pangsa_adhb_pct", "yoy_adhk_pct"]].merge(
                sek_b_t[["kode_sektor", "nama_sektor", "kelompok_makro", "adhb", "pangsa_adhb_pct", "yoy_adhk_pct"]],
                on="kode_sektor",
                how="outer",
                suffixes=("_a", "_b"),
            )
            gab_sek["nama_tampil"] = gab_sek["nama_sektor_a"].fillna(gab_sek["nama_sektor_b"])
            gab_sek["kelompok"] = gab_sek["kelompok_makro_a"].fillna(gab_sek["kelompok_makro_b"]).fillna("Belum Terpetakan")

            if cmp_kel != "Semua":
                gab_sek = gab_sek[gab_sek["kelompok"] == cmp_kel]
            if cmp_q.strip():
                q_low = cmp_q.strip().lower()
                gab_sek = gab_sek[
                    gab_sek["kode_sektor"].str.lower().str.contains(q_low, na=False)
                    | gab_sek["nama_tampil"].str.lower().str.contains(q_low, na=False)
                ]

            fa_c = faktor_konversi(meta_a["satuan_input"], satuan_tampilan)
            fb_c = faktor_konversi(meta_b["satuan_input"], satuan_tampilan)

            with st.grid(3, gap="small"):
                for _, gr in gab_sek.iterrows():
                    kode = str(gr["kode_sektor"])
                    meta_s = SEKTOR_BY_KODE.get(kode)
                    icon_s = meta_s.icon if meta_s else ":material/category:"
                    nama_s = meta_s.nama_singkat if meta_s else str(gr["nama_tampil"])

                    va = float(gr["adhb_a"]) * fa_c if pd.notna(gr["adhb_a"]) else np.nan
                    vb = float(gr["adhb_b"]) * fb_c if pd.notna(gr["adhb_b"]) else np.nan
                    diff_pct = ((vb - va) / va * 100.0) if (pd.notna(va) and pd.notna(vb) and va != 0) else np.nan
                    diff_badge = (
                        f" :green-badge[{format_angka_id(diff_pct, 1, True)}%]"
                        if (pd.notna(diff_pct) and diff_pct >= 0)
                        else (f" :red-badge[{format_angka_id(diff_pct, 1, True)}%]" if pd.notna(diff_pct) else "")
                    )

                    with st.container(border=True, height="stretch"):
                        st.markdown(f"**{icon_s} {kode}. {nama_s}**")
                        st.markdown(f"{_kelompok_badge(str(gr['kelompok']))}{diff_badge}")
                        ca_c, cb_c = st.columns(2)
                        with ca_c:
                            st.caption("Data A")
                            st.markdown(
                                f"**{format_nilai_skala(gr['adhb_a'], meta_a['satuan_input'], satuan_tampilan, desimal)}**  \n"
                                f"{format_angka_id(gr['pangsa_adhb_pct_a'], 1)}% · YoY {format_angka_id(gr['yoy_adhk_pct_a'], 1, True)}%"
                            )
                        with cb_c:
                            st.caption("Data B")
                            st.markdown(
                                f"**{format_nilai_skala(gr['adhb_b'], meta_b['satuan_input'], satuan_tampilan, desimal)}**  \n"
                                f"{format_angka_id(gr['pangsa_adhb_pct_b'], 1)}% · YoY {format_angka_id(gr['yoy_adhk_pct_b'], 1, True)}%"
                            )
                        st.space("stretch")
                        if st.button(
                            "Bandingkan detail",
                            icon=":material/compare_arrows:",
                            key=f"cmp_open_sek_{kode}",
                            width="stretch",
                        ):
                            st.session_state["compare_sektor_kode"] = kode
                            st.rerun()


# ==============================================================================
# HALAMAN 5: EXPORT & VALIDASI PIPELINE 3 LAYER
# ==============================================================================

else:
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
