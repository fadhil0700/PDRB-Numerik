"""
Tampilan Halaman Pusat Panduan & Literasi PDRB.

File ini mengatur:
- Kamus istilah ekonomi PDRB (9 istilah utama, bisa dicari & difilter).
- Rumus matematika PDRB & derivasi BPS (8 kartu notasi LaTeX lengkap beserta keterangan simbol).
- Panduan cara baca & diagnosis cepat (studi kasus mini 30 detik, matriks 4 kondisi ekonomi, cheat sheet ADHB vs ADHK).
- Metodologi penghitungan BPS (6 metode ADHB/ADHK, tahun dasar 2010, status angka * / **) serta alur penggunaan aplikasi.
"""

from __future__ import annotations

import pandas as pd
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

DIAGNOSIS_QUADRANT: list[dict[str, str]] = [
    {
        "judul": "Pertumbuhan sehat (ekspansi volume)",
        "badge": ":green-badge[YoY tinggi · Inflasi IHI terkendali]",
        "ciri": "Volume produksi barang dan jasa bertambah nyata, sementara kenaikan harga tetap wajar.",
        "makna": "Kondisi paling ideal: daya beli terjaga dan kapasitas produksi berjalan produktif.",
        "aksi": "Pertahankan iklim usaha, jaga kelancaran distribusi, dan dorong investasi produktif.",
    },
    {
        "judul": "Ekonomi panas (overheating)",
        "badge": ":orange-badge[YoY tinggi · Inflasi IHI tinggi]",
        "ciri": "Produksi tumbuh cepat, tetapi harga juga ikut melonjak tajam karena permintaan melampaui pasokan.",
        "makna": "Nilai rupiah terlihat besar, namun beban biaya hidup dan bahan baku ikut menanjak.",
        "aksi": "Cek hambatan pasokan/logistik dan jaga stabilitas harga agar pertumbuhan tidak tergerus inflasi.",
    },
    {
        "judul": "Stagflasi (waspada)",
        "badge": ":red-badge[YoY rendah/negatif · Inflasi IHI tinggi]",
        "ciri": "Produksi melambat atau menyusut, tetapi tingkat harga justru naik tinggi.",
        "makna": "Sinyal paling berisiko: masyarakat menghadapi harga mahal saat output ekonomi melemah.",
        "aksi": "Telusuri gangguan pasokan (gagal panen, biaya energi/input naik) dan siapkan intervensi rantai pasok.",
    },
    {
        "judul": "Lesu / deflasi permintaan",
        "badge": ":blue-badge[YoY rendah/negatif · Inflasi IHI rendah/negatif]",
        "ciri": "Produksi melambat atau turun disertai harga yang stagnan atau merosot.",
        "makna": "Menandakan lemahnya permintaan pasar, daya beli turun, atau kelebihan pasokan di sektor tersebut.",
        "aksi": "Dorong permintaan domestik, perluas akses pasar, dan evaluasi daya saing produk daerah.",
    },
]

ADHB_VS_ADHK_ROWS: list[dict[str, str]] = [
    {
        "Pertanyaan analisis": "Berapa nilai ekonomi daerah saat ini dalam rupiah berjalan?",
        "Gunakan": ":blue-badge[ADHB] — mencerminkan harga transaksi aktual tahun berjalan.",
    },
    {
        "Pertanyaan analisis": "Sektor mana yang paling besar porsinya (Pangsa / Distribusi %)?",
        "Gunakan": ":blue-badge[ADHB] — standar BPS untuk menghitung struktur & pangsa sektor (total = 100%).",
    },
    {
        "Pertanyaan analisis": "Berapa pertumbuhan ekonomi riil (YoY %) tanpa bias inflasi?",
        "Gunakan": ":green-badge[ADHK] — harga dikunci di tahun dasar 2010 sehingga hanya mengukur perubahan volume.",
    },
    {
        "Pertanyaan analisis": "Sektor mana yang paling mendorong laju pertumbuhan (SoG, pp)?",
        "Gunakan": ":green-badge[ADHK] — kontribusi poin persentase dihitung dari selisih volume riil tahunan.",
    },
    {
        "Pertanyaan analisis": "Apakah kenaikan nilai sektor didorong produksi atau kenaikan harga?",
        "Gunakan": ":blue-badge[ADHB] + :green-badge[ADHK] — bandingkan keduanya lewat Indeks Harga Implisit (IHI = ADHB ÷ ADHK × 100).",
    },
]

METODE_BPS_ROWS: list[dict[str, str]] = [
    {
        "Metode BPS": "**1. Pendekatan langsung**",
        "Cara kerja singkat": "Menghitung nilai produksi langsung dari data kuantitas dan harga pasar tahun berjalan.",
        "Kapan digunakan": "Untuk memperoleh **ADHB** saat data produksi & harga komoditas tersedia rinci (mis. pertanian utama, tambang, listrik).",
    },
    {
        "Metode BPS": "**2. Revaluasi (Q × P₀)**",
        "Cara kerja singkat": "Mengalikan volume produksi tahun berjalan (*Qₜ*) dengan harga tetap tahun dasar 2010 (*P₀*).",
        "Kapan digunakan": "Untuk memperoleh **ADHK** pada sektor berbasis komoditas fisik seperti Pertanian, Pertambangan, dan Energi.",
    },
    {
        "Metode BPS": "**3. Ekstrapolasi (indeks volume)**",
        "Cara kerja singkat": "Mengalikan nilai ADHK tahun sebelumnya dengan indeks pertumbuhan volume (IPI, jumlah penumpang, tenaga kerja, dll.).",
        "Kapan digunakan": "Untuk memperoleh **ADHK** ketika data harga rinci sulit diperoleh, tetapi indikator aktivitas/volume tersedia rutin.",
    },
    {
        "Metode BPS": "**4. Deflasi (ADHB ÷ IHI)**",
        "Cara kerja singkat": "Membagi nilai ADHB dengan indeks harga yang sesuai (IHK, IHPB, atau indeks harga produsen) untuk menyaring inflasi.",
        "Kapan digunakan": "Untuk memperoleh **ADHK** pada sektor dengan ragam produk/jasa sangat banyak (Perdagangan, Konstruksi, Jasa).",
    },
    {
        "Metode BPS": "**5. Reflasi (ADHK × IHI)**",
        "Cara kerja singkat": "Kebalikan deflasi: mengalikan nilai ADHK dengan indeks harga tahun berjalan untuk mengestimasi nilai nominal.",
        "Kapan digunakan": "Untuk memperoleh **ADHB** sementara saat data volume sudah tersedia, namun laporan nilai transaksi nominal belum lengkap.",
    },
    {
        "Metode BPS": "**6. Output − konsumsi antara & biaya**",
        "Cara kerja singkat": "Nilai tambah bruto dihitung dari nilai output dikurangi biaya bahan/jasa antara, atau dari total biaya produksi (upah + penyusutan + pajak neto).",
        "Kapan digunakan": "Standar pembentukan NTB semua sektor; pendekatan biaya khusus dipakai untuk jasa non-pasar seperti Administrasi Pemerintahan.",
    },
]

RUMUS_MATEMATIKA_ITEMS: list[dict[str, object]] = [
    {
        "judul": "1. Agregasi Berjenjang (Subsektor → Sektor → Total PDRB)",
        "badge": "Agregasi",
        "badge_color": "primary",
        "formulas": [
            r"\text{PDRB}_{i,t} = \sum_{j=1}^{m_i} \text{NTB}_{i,j,t}, \qquad \text{PDRB}_{\text{Total},t} = \sum_{i=1}^{17} \text{PDRB}_{i,t}",
        ],
        "keterangan": (
            r"$\text{NTB}_{i,j,t}$ = Nilai Tambah Bruto subsektor ke-$j$ pada sektor ke-$i$ tahun $t$; "
            r"$m_i$ = jumlah subsektor dalam sektor ke-$i$; "
            r"$\text{PDRB}_{\text{Total},t}$ = penjumlahan seluruh 17 sektor lapangan usaha KBLI 2009 pada tahun $t$."
        ),
    },
    {
        "judul": "2. Pangsa / Distribusi Sektor (%)",
        "badge": "Struktur",
        "badge_color": "violet",
        "formulas": [
            r"\text{Pangsa}_{i,t} = \frac{\text{ADHB}_{i,t}}{\text{PDRB ADHB}_t} \times 100\%",
        ],
        "keterangan": (
            r"$\text{ADHB}_{i,t}$ = PDRB Atas Dasar Harga Berlaku sektor ke-$i$ tahun $t$; "
            r"$\text{PDRB ADHB}_t$ = total PDRB ADHB seluruh sektor pada tahun $t$ (jumlah pangsa seluruh 17 sektor = 100%)."
        ),
    },
    {
        "judul": "3. Laju Pertumbuhan Riil YoY ADHK (%)",
        "badge": "Pertumbuhan",
        "badge_color": "green",
        "formulas": [
            r"g_{i,t} = \frac{\text{ADHK}_{i,t} - \text{ADHK}_{i,t-1}}{\text{ADHK}_{i,t-1}} \times 100\%",
        ],
        "keterangan": (
            r"$g_{i,t}$ = laju pertumbuhan ekonomi riil (Year-on-Year) sektor ke-$i$ pada tahun $t$; "
            r"$\text{ADHK}_{i,t}$ dan $\text{ADHK}_{i,t-1}$ = nilai PDRB Atas Dasar Harga Konstan (tahun dasar 2010) pada tahun $t$ dan tahun sebelumnya ($t-1$)."
        ),
    },
    {
        "judul": "4. Indeks Harga Implisit (IHI) & Inflasi Implisit (%)",
        "badge": "Harga",
        "badge_color": "orange",
        "formulas": [
            r"\text{IHI}_{i,t} = \frac{\text{ADHB}_{i,t}}{\text{ADHK}_{i,t}} \times 100, \qquad \pi_{i,t} = \frac{\text{IHI}_{i,t} - \text{IHI}_{i,t-1}}{\text{IHI}_{i,t-1}} \times 100\%",
        ],
        "keterangan": (
            r"$\text{IHI}_{i,t}$ = rasio tingkat harga rata-rata sektor ke-$i$ pada tahun $t$ terhadap tahun dasar (2010 = 100); "
            r"$\pi_{i,t}$ = inflasi implisit tahunan sektor ke-$i$ yang mengukur perubahan harga produsen/output."
        ),
    },
    {
        "judul": "5. Sumber Pertumbuhan (Source of Growth / SoG, pp)",
        "badge": "Kontribusi",
        "badge_color": "blue",
        "formulas": [
            r"\text{SoG}_{i,t} = \frac{\text{ADHK}_{i,t} - \text{ADHK}_{i,t-1}}{\text{PDRB ADHK}_{t-1}} \times 100",
        ],
        "keterangan": (
            r"$\text{SoG}_{i,t}$ = sumbangan sektor ke-$i$ terhadap pertumbuhan total wilayah dalam poin persentase (pp); "
            r"penjumlahan SoG seluruh 17 sektor sama dengan laju pertumbuhan YoY total PDRB ADHK wilayah."
        ),
    },
    {
        "judul": "6. Laju Pertumbuhan Majemuk Tahunan (CAGR, %)",
        "badge": "Tren",
        "badge_color": "green",
        "formulas": [
            r"\text{CAGR} = \left[ \left( \frac{\text{ADHK}_{t_n}}{\text{ADHK}_{t_0}} \right)^{\frac{1}{n}} - 1 \right] \times 100\%",
        ],
        "keterangan": (
            r"$\text{ADHK}_{t_0}$ = nilai ADHK tahun awal; $\text{ADHK}_{t_n}$ = nilai ADHK tahun akhir; "
            r"$n = t_n - t_0$ adalah jumlah selang tahun. Mengukur rata-rata pertumbuhan tahunan yang diratakan sepanjang periode."
        ),
    },
    {
        "judul": "7. Revaluasi & Ekstrapolasi (Derivasi Produksi BPS)",
        "badge": "Derivasi BPS",
        "badge_color": "primary",
        "formulas": [
            r"\text{ADHB}_t = Q_t \cdot P_t \cdot r_{\text{NTB}}, \qquad \text{ADHK}_t = Q_t \cdot P_0 \cdot r_{\text{NTB}}",
            r"\text{ADHK}_t = \text{ADHK}_0 \times \frac{I_{Q,t}}{100}",
        ],
        "keterangan": (
            r"$Q_t$ = kuantitas produksi tahun $t$; $P_t$ = harga tahun berjalan; $P_0$ = harga tahun dasar 2010; "
            r"$r_{\text{NTB}}$ = rasio Nilai Tambah Bruto terhadap output; $\text{ADHK}_0$ = nilai ADHK periode dasar; $I_{Q,t}$ = indeks volume/produksi tahun $t$ (ekstrapolasi)."
        ),
    },
    {
        "judul": "8. Deflasi, Reflasi, Output − KA & Pendekatan Biaya",
        "badge": "Derivasi BPS",
        "badge_color": "orange",
        "formulas": [
            r"\text{ADHK}_t = \frac{\text{ADHB}_t}{\text{IHI}_t / 100}, \qquad \text{NTB}_t = \text{Output}_t - \text{KA}_t",
            r"\text{NTB}_t = \text{BP} + \text{SU} + \text{Penyusutan} + \text{Pajak Neto}",
        ],
        "keterangan": (
            r"Deflasi menurunkan ADHB ke ADHK memakai $\text{IHI}_t$ (kebalikannya Reflasi: $\text{ADHB}_t = \text{ADHK}_t \times \text{IHI}_t / 100$); "
            r"$\text{KA}_t$ = Konsumsi Antara; $\text{BP}$ = Balas Jasa Pekerja (upah/gaji); $\text{SU}$ = Surplus Usaha; Pajak Neto = pajak atas produksi dikurangi subsidi."
        ),
    },
]


def _render_kamus_section() -> None:
    """Merender bagian Kamus istilah PDRB yang dapat dicari dan difilter."""
    st.subheader("Kamus istilah PDRB", anchor=False)
    st.caption(
        "9 variabel inti yang tampil di seluruh halaman aplikasi, dijelaskan dengan arti, makna saat naik/turun, dan contoh nyata."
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
            or kata_kunci
            in (k["istilah"] + " " + k["arti"] + " " + k["naik"] + " " + k["turun"] + " " + k["contoh"]).lower()
        )
    ]

    if not kamus_view:
        st.info("Istilah yang dicari tidak ditemukan. Coba kata kunci lain atau pilih kategori Semua.")
        return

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


def _render_tab_rumus_matematika() -> None:
    """Merender tab Rumus matematika dengan notasi LaTeX untuk seluruh indikator PDRB & derivasi BPS."""
    st.subheader("Rumus matematika PDRB & metodologi BPS", anchor=False)
    st.caption(
        "Notasi matematis baku yang digunakan dalam perhitungan aplikasi ini dan publikasi resmi BPS, lengkap dengan keterangan setiap simbol."
    )

    with st.grid(2, gap="small"):
        for item in RUMUS_MATEMATIKA_ITEMS:
            with st.container(border=True, height="stretch"):
                st.markdown(f"**{item['judul']}**")
                st.markdown(f":{item['badge_color']}-badge[{item['badge']}]")
                for formula in item["formulas"]:
                    st.latex(formula)
                st.space("stretch")
                st.caption(f"Keterangan: {item['keterangan']}")


def _render_cara_baca_section() -> None:
    """Merender bagian Cara baca & diagnosis cepat."""
    st.subheader("Studi kasus mini — baca 1 sektor dalam 30 detik", anchor=False)
    st.caption(
        "Contoh nyata cara membedakan kenaikan nilai rupiah (nominal) dengan kenaikan produksi barang (riil) pada satu sektor."
    )

    with st.container(border=True):
        st.markdown("**:material/agriculture: Contoh: Sektor Pertanian, Kehutanan, dan Perikanan**")
        left_col, right_col = st.columns([1.05, 1.35], gap="medium")

        with left_col:
            with st.grid(3, gap="small"):
                st.metric(
                    label="ADHB (nominal)",
                    value="+6,08%",
                    delta="Harga berlaku",
                    delta_color="off",
                    border=True,
                )
                st.metric(
                    label="ADHK (riil)",
                    value="+1,07%",
                    delta="Volume produksi",
                    delta_color="normal",
                    border=True,
                )
                st.metric(
                    label="Inflasi IHI",
                    value="+4,96%",
                    delta="Kenaikan harga",
                    delta_color="inverse",
                    border=True,
                )
            st.caption(
                "Catatan rumus cepat: (1 + 1,07%) × (1 + 4,96%) − 1 ≈ +6,08%. "
                "Artinya kenaikan ADHB hampir selalu merupakan gabungan pertumbuhan volume (ADHK) dan inflasi harga (IHI)."
            )

        with right_col:
            st.markdown(":orange-badge[Kesimpulan bahasa awam]")
            st.markdown(
                "> **\"Nilai rupiah sektor pertanian naik sekitar 6%, tetapi produksi barang/hasil panennya "
                "sebenarnya hanya naik sekitar 1%; sisanya hampir 5% terjadi karena harga komoditas yang naik.\"**"
            )
            st.markdown(
                "- **Jangan hanya melihat ADHB:** angka +6,08% terkesan tinggi, padahal output fisiknya tumbuh tipis (+1,07%).\n"
                "- **Cek sisi harga (IHI +4,96%):** jika kenaikan harga beras/pangan mendominasi, konsumen menanggung beban inflasi.\n"
                "- **Langkah lanjutan:** buka halaman detail sektor untuk mengecek subsektor mana yang melambat dan apakah biaya input ikut naik."
            )

    st.space("small")
    st.subheader("Matriks 4 kondisi ekonomi (diagnosis cepat)", anchor=False)
    st.caption(
        "Cocokkan arah pertumbuhan riil (YoY ADHK) dengan laju harga (Inflasi IHI) untuk membaca kondisi sektor secara instan."
    )

    with st.grid(2, gap="small"):
        for item in DIAGNOSIS_QUADRANT:
            with st.container(border=True, height="stretch"):
                st.markdown(f"**{item['judul']}**")
                st.markdown(item["badge"])
                st.markdown(f"- **Ciri utama:** {item['ciri']}")
                st.markdown(f"- **Artinya:** {item['makna']}")
                st.space("stretch")
                st.caption(f"Fokus tindak lanjut: {item['aksi']}")

    st.space("small")
    st.subheader("Kapan pakai ADHB vs ADHK?", anchor=False)
    st.caption("Ringkasan praktis memilih dasar harga yang tepat agar analisis laporan atau skripsi tidak keliru.")

    df_cheat = pd.DataFrame(ADHB_VS_ADHK_ROWS)
    st.table(
        df_cheat,
        border="horizontal",
        alt="Tabel ringkasan kapan menggunakan PDRB ADHB dibanding ADHK berdasarkan tujuan analisis ekonomi.",
    )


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


def _render_metodologi_section() -> None:
    """Merender bagian Metodologi BPS, tahun dasar, status angka, dan alur aplikasi."""
    st.subheader("6 metode penghitungan ADHB & ADHK BPS", anchor=False)
    st.caption(
        "BPS menyesuaikan metode penghitungan nilai tambah tiap sektor tergantung ketersediaan data produksi, harga, dan indikator aktivitas."
    )

    df_metode = pd.DataFrame(METODE_BPS_ROWS)
    st.table(
        df_metode,
        border="horizontal",
        alt="Tabel enam metode penghitungan PDRB ADHB dan ADHK menurut BPS beserta cara kerja singkat dan waktu penggunaannya.",
    )

    st.space("small")
    st.subheader("Tahun dasar (2010) & status angka publikasi BPS", anchor=False)

    with st.grid(2, gap="small"):
        with st.container(border=True, height="stretch"):
            st.markdown("**:material/calendar_month: Mengapa memakai tahun dasar 2010?**")
            st.markdown(":primary-badge[Tahun dasar 2010 = 100]")
            st.markdown(
                "Seluruh angka **ADHK** dihitung dengan mengunci harga barang dan jasa pada level tahun **2010**. "
                "Karena faktor harga dibuat tetap, naik-turunnya ADHK dari tahun ke tahun murni mencerminkan "
                "perubahan volume produksi nyata."
            )
            st.markdown(
                "- **IHI = 100 pada 2010:** jika IHI suatu sektor mencapai 160 pada tahun berjalan, berarti "
                "rata-rata tingkat harganya sekitar 1,6 kali lipat dibanding 2010.\n"
                "- **Konsistensi perbandingan:** memakai satu tahun dasar yang sama membuat pertumbuhan antarwilayah "
                "dan antartahun dapat dibandingkan secara adil."
            )

        with st.container(border=True, height="stretch"):
            st.markdown("**:material/verified: Arti tanda status angka BPS**")
            st.markdown(
                "Publikasi resmi PDRB BPS mencantumkan tanda bintang pada tahun-tahun terbaru untuk menunjukkan "
                "tingkat kelengkapan data sumber:"
            )
            st.markdown(
                "- :green-badge[Tetap] **Angka tetap (tanpa bintang):** seluruh data survei, laporan perusahaan, "
                "dan realisasi APBD/APBN sudah lengkap dan final.\n"
                "- :orange-badge[* Sementara] **Angka sementara (1 bintang):** revisi tahap awal; sebagian besar data "
                "sudah masuk tetapi masih dapat diperbarui pada rilis tahun berikutnya.\n"
                "- :red-badge[** Sangat sementara] **Angka sangat sementara (2 bintang):** rilis paling mutakhir berbasis "
                "indikator dini & estimasi; paling mungkin mengalami koreksi saat data final tersedia."
            )

    st.space("small")
    _render_alur_singkat()


def render_panduan(ctx: AppContext) -> None:
    """Merender halaman Pusat panduan & literasi PDRB."""
    _ = ctx

    with st.container(horizontal=True, vertical_alignment="bottom"):
        st.title("Pusat panduan & literasi PDRB", icon=":material/menu_book:", anchor=False)
        if st.button(
            "Mulai lihat Kategori sektor",
            type="primary",
            icon=":material/arrow_forward:",
            key="btn_guide_go_home",
        ):
            st.session_state["_redirect_nav"] = "Kategori sektor"
            st.rerun()

    st.caption(
        "Panduan praktis membaca angka PDRB, mendiagnosis kondisi sektor ekonomi, dan memahami metodologi resmi BPS dalam bahasa sehari-hari."
    )

    tab_panduan = st.segmented_control(
        "Bagian panduan PDRB",
        options=["Kamus istilah", "Rumus matematika", "Cara baca & diagnosis", "Metodologi BPS & alur app"],
        default="Kamus istilah",
        required=True,
        label_visibility="collapsed",
        key="panduan_section_nav",
    )

    st.space("small")

    if tab_panduan == "Kamus istilah":
        _render_kamus_section()
    elif tab_panduan == "Rumus matematika":
        _render_tab_rumus_matematika()
    elif tab_panduan == "Cara baca & diagnosis":
        _render_cara_baca_section()
    else:
        _render_metodologi_section()
