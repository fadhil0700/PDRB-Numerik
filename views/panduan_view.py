"""
Tampilan Halaman Panduan & Kamus Istilah PDRB.

File ini mengatur:
- Daftar istilah ekonomi PDRB (ADHB, ADHK, YoY, Pangsa, IHI, SoG, KBLI, dan Anomali).
- Filter kategori dan kolom pencarian istilah.
- Kartu ringkasan alur singkat penggunaan aplikasi.
"""

from __future__ import annotations

import streamlit as st

from ui.state import AppContext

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


def _render_alur_singkat() -> None:
    """Menampilkan kartu ringkasan 3 langkah singkat menggunakan aplikasi."""
    with st.container(border=True):
        st.markdown("**:material/route: Alur singkat menggunakan aplikasi**")
        s1, s2, s3 = st.columns(3)
        with s1:
            st.markdown("**1. Pilih atau unggah data**")
            st.caption(
                "Ganti dataset tersimpan di menu Kategori sektor / Ringkasan makro, "
                "atau unggah file CSV/Excel & tarik data luar di menu Input & data luar."
            )
        with s2:
            st.markdown("**2. Klik sektor untuk detail**")
            st.caption(
                "Klik kartu sektor mana saja untuk melihat rincian subsektor, grafik ADHB/ADHK, "
                "rumus perhitungan nyata, faktor, dampak, anomali, dan solusi."
            )
        with s3:
            st.markdown("**3. Bandingkan & export**")
            st.caption(
                "Bandingkan dua dataset secara visual berdampingan di menu Bandingkan data, "
                "lalu unduh laporan Excel lengkap di Export & validasi."
            )


def render_panduan(ctx: AppContext) -> None:
    """Merender halaman Panduan & kamus istilah PDRB."""
    _ = ctx

    with st.container(horizontal=True, vertical_alignment="bottom"):
        st.title("Panduan & kamus istilah PDRB", icon=":material/menu_book:", anchor=False)
        if st.button(
            "Mulai lihat Kategori sektor",
            type="primary",
            icon=":material/arrow_forward:",
            key="btn_guide_go_home",
        ):
            st.session_state["_redirect_nav"] = "Kategori sektor"
            st.rerun()

    st.caption(
        "Ringkasan istilah ekonomi yang digunakan di aplikasi ini dalam bahasa sehari-hari agar mudah dibaca siapa saja."
    )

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

    kata_kunci = cari_kamus.strip().lower()
    kamus_view = [
        k
        for k in KAMUS_ITEMS
        if (kat_kamus == "Semua" or k["kategori"] == kat_kamus)
        and (
            not kata_kunci
            or kata_kunci in (k["istilah"] + " " + k["arti"] + " " + k["naik"] + " " + k["turun"]).lower()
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
    _render_alur_singkat()
