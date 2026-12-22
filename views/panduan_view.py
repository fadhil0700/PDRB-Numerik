"""
Tampilan Halaman Pusat Panduan & Literasi PDRB.

File ini mengatur:
- Kamus istilah ekonomi PDRB (9 istilah utama dengan arti mendalam, fungsi, dan contoh nyata, bisa dicari & difilter).
- Rumus matematika PDRB & derivasi BPS (8 kartu notasi LaTeX lengkap beserta keterangan simbol).
- Panduan cara baca & diagnosis cepat (studi kasus mini 30 detik, panduan membaca arah angka naik vs turun, matriks 4 kondisi ekonomi, cheat sheet ADHB vs ADHK).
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
        "arti": (
            "Total nilai tambah seluruh barang dan jasa yang benar-benar dihasilkan di dalam wilayah suatu kabupaten/kota "
            "atau provinsi selama satu tahun, terlepas dari siapa pemilik usahanya. Yang dihitung adalah nilai tambah bersih "
            "dari biaya bahan baku antara—bukan omzet kotor—agar tidak terjadi penghitungan ganda antar-usaha."
        ),
        "fungsi": (
            "Menjawab pertanyaan dasar: \"Seberapa besar ukuran kue ekonomi suatu daerah?\" sekaligus menjadi tolok ukur "
            "utama untuk membandingkan skala ekonomi antarwilayah dan memantau kemajuannya dari tahun ke tahun."
        ),
        "contoh": (
            "Jika pabrik tekstil membeli benang Rp 60 Miliar lalu menjual kain Rp 100 Miliar, nilai tambah yang masuk ke PDRB "
            "adalah Rp 40 Miliar. Jika seluruh 17 sektor di Purwakarta dijumlahkan menghasilkan Rp 80 Triliun, itulah total PDRB-nya."
        ),
    },
    {
        "istilah": "ADHB (Atas Dasar Harga Berlaku)",
        "kategori": "Nilai & Pertumbuhan",
        "badge_color": "blue",
        "arti": (
            "Nilai PDRB yang dihitung menggunakan harga pasar yang sedang berlaku pada tahun tersebut, sehingga angka ini "
            "masih mencampur dua hal sekaligus: perubahan jumlah barang/jasa yang diproduksi dan perubahan harganya (inflasi). "
            "Berbeda dengan ADHK yang mengunci harga di tahun dasar, ADHB menunjukkan nilai transaksi rupiah yang benar-benar "
            "berputar di masyarakat saat ini."
        ),
        "fungsi": (
            "Menjawab pertanyaan: \"Berapa nilai uang sebenarnya yang dihasilkan daerah tahun ini dan sektor mana yang porsinya "
            "paling besar?\" BPS memakai ADHB sebagai dasar baku menghitung struktur ekonomi dan Pangsa (%)."
        ),
        "contoh": (
            "Produksi beras tetap 1.000 ton, tetapi harga naik dari Rp 10.000/kg menjadi Rp 12.000/kg. "
            "Nilai ADHB naik dari Rp 10 Miliar menjadi Rp 12 Miliar (+20%), meskipun jumlah berasnya tidak bertambah."
        ),
    },
    {
        "istilah": "ADHK (Atas Dasar Harga Konstan)",
        "kategori": "Nilai & Pertumbuhan",
        "badge_color": "green",
        "arti": (
            "Nilai PDRB yang dihitung dengan mengunci harga semua barang dan jasa pada satu tahun dasar tetap (standar BPS saat ini: "
            "tahun 2010). Karena faktor kenaikan harga sudah disaring keluar, angka ADHK hanya berubah bila jumlah barang yang "
            "diproduksi atau layanan yang diberikan benar-benar bertambah atau berkurang."
        ),
        "fungsi": (
            "Menjawab pertanyaan: \"Apakah ekonomi benar-benar memproduksi lebih banyak barang dan jasa, bukan sekadar harga yang "
            "makin mahal?\" ADHK wajib dipakai untuk mengukur pertumbuhan ekonomi riil (YoY) dan kontribusi pertumbuhan (SoG)."
        ),
        "contoh": (
            "Pada kasus beras 1.000 ton tadi, karena harga dikunci di harga tahun 2010 (misal Rp 6.000/kg), "
            "ADHK tetap Rp 6 Miliar (tumbuh 0%). ADHK baru naik menjadi Rp 6,6 Miliar (+10%) jika panen nyata naik jadi 1.100 ton."
        ),
    },
    {
        "istilah": "YoY / Pertumbuhan Riil (%)",
        "kategori": "Nilai & Pertumbuhan",
        "badge_color": "green",
        "arti": (
            "Persentase perubahan volume produksi nyata suatu sektor atau seluruh daerah pada tahun ini dibandingkan dengan tahun "
            "sebelumnya (Year-on-Year). Perhitungannya selalu memakai ADHK—bukan ADHB—supaya lonjakan harga/inflasi tidak "
            "menipu seolah-olah ekonomi sedang tumbuh pesat padahal produksinya jalan di tempat."
        ),
        "fungsi": (
            "Menjawab pertanyaan: \"Seberapa cepat laju ekspansi atau penyusutan ekonomi tahun ini?\" "
            "Ini adalah angka utama yang biasa disebut publik dan media sebagai \"laju pertumbuhan ekonomi\"."
        ),
        "contoh": (
            "Jika ADHK tahun 2023 sebesar Rp 50,0 Triliun dan tahun 2024 menjadi Rp 52,6 Triliun, maka pertumbuhan riil YoY "
            "adalah (52,6 − 50,0) ÷ 50,0 × 100% = +5,20%."
        ),
    },
    {
        "istilah": "Pangsa / Distribusi (%)",
        "kategori": "Harga & Kontribusi",
        "badge_color": "violet",
        "arti": (
            "Persentase bagian suatu sektor atau subsektor terhadap keseluruhan kue PDRB ADHB suatu daerah pada tahun tertentu. "
            "Jika pangsa seluruh 17 sektor lapangan usaha dijumlahkan, hasilnya selalu tepat 100%, sehingga langsung terlihat "
            "tulang punggung ekonomi daerah tersebut."
        ),
        "fungsi": (
            "Menjawab pertanyaan: \"Dari sektor apa saja uang di daerah ini paling banyak berasal, dan apakah struktur ekonominya "
            "terlalu bergantung pada satu sektor saja?\""
        ),
        "contoh": (
            "Dari total PDRB ADHB Rp 80 Triliun, Industri Pengolahan menyumbang Rp 44 Triliun (pangsa 55%) dan Perdagangan "
            "Rp 12 Triliun (pangsa 15%). Artinya lebih dari separuh ekonomi daerah ditopang sektor industri."
        ),
    },
    {
        "istilah": "IHI & Inflasi Implisit (%)",
        "kategori": "Harga & Kontribusi",
        "badge_color": "orange",
        "arti": (
            "Indeks Harga Implisit (IHI = ADHB ÷ ADHK × 100) mengukur seberapa jauh tingkat harga rata-rata barang dan jasa di "
            "suatu sektor telah berubah dibanding tahun dasar 2010 (nilai 100). Persentase perubahan IHI dari tahun lalu ke tahun "
            "ini disebut Inflasi Implisit (%), yang mencerminkan tekanan harga di tingkat produsen/sektor—berbeda dari IHK yang "
            "hanya mengukur keranjang belanja rumah tangga."
        ),
        "fungsi": (
            "Menjawab pertanyaan: \"Kenaikan nilai rupiah (ADHB) sektor ini lebih banyak disebabkan oleh bertambahnya produksi "
            "atau oleh mahalnya harga jual?\""
        ),
        "contoh": (
            "Jika IHI Pertanian naik dari 150 pada 2023 menjadi 157,5 pada 2024, maka Inflasi Implisitnya +5,0%: "
            "rata-rata harga hasil pertanian naik 5% dalam setahun, dan kini sekitar 1,575 kali lipat harga tahun 2010."
        ),
    },
    {
        "istilah": "SoG (Sumber Pertumbuhan, pp)",
        "kategori": "Harga & Kontribusi",
        "badge_color": "blue",
        "arti": (
            "Source of Growth dalam satuan poin persentase (pp) yang membagi angka pertumbuhan YoY total daerah menjadi "
            "bagian-bagian kontribusi dari masing-masing sektor. Sektor kecil yang tumbuh 20% belum tentu menggerakkan ekonomi "
            "wilayah sebesar sektor raksasa yang tumbuh 5%, dan SoG langsung menangkap bobot ukuran sekaligus laju tumbuhnya."
        ),
        "fungsi": (
            "Menjawab pertanyaan: \"Dari total pertumbuhan ekonomi daerah tahun ini, sektor mana yang paling berjasa mendorongnya "
            "dan sektor mana yang justru mengeremnya?\""
        ),
        "contoh": (
            "Jika ekonomi daerah tumbuh +5,0% YoY, dan SoG Industri +3,2 pp, Perdagangan +1,1 pp, serta sektor lain +0,7 pp, "
            "maka 3,2 poin dari 5,0% pertumbuhan wilayah benar-benar disumbangkan oleh Industri."
        ),
    },
    {
        "istilah": "Kelompok Primer · Sekunder · Tersier",
        "kategori": "Struktur & Peringatan",
        "badge_color": "primary",
        "arti": (
            "Pengelompokan 17 sektor lapangan usaha KBLI 2009 menjadi tiga tahap besar rantai ekonomi agar struktur wilayah "
            "mudah dibaca sekilas. Primer mencakup ekstraksi alam (Pertanian & Tambang), Sekunder mengolah bahan mentah menjadi "
            "barang/infrastruktur (Industri, Listrik/Air & Konstruksi), dan Tersier melayani distribusi serta jasa (Perdagangan, "
            "Transportasi, Keuangan, Pendidikan, Kesehatan, hingga Pemerintahan)."
        ),
        "fungsi": (
            "Menjawab pertanyaan: \"Daerah ini tergolong ekonomi agraris/ekstraktif, kawasan industri/manufaktur, atau pusat "
            "perdagangan dan jasa—dan bagaimana arah transformasinya?\""
        ),
        "contoh": (
            "Wilayah dengan Primer 8%, Sekunder 60%, dan Tersier 32% jelas berkarakter kawasan industri manufaktur, "
            "berbeda dengan kabupaten agraris yang porsi Primernya di atas 40%."
        ),
    },
    {
        "istilah": "Anomali & Status Angka (* / **)",
        "kategori": "Struktur & Peringatan",
        "badge_color": "red",
        "arti": (
            "Anomali adalah penanda otomatis di aplikasi ketika sebuah sektor mengalami pergerakan tajam di luar pola biasanya "
            "(seperti kontraksi, lonjakan ≥10%, inflasi implisit ≥5%, atau outlier statistik). Sementara itu, tanda bintang "
            "(* atau **) pada label tahun adalah standar resmi BPS yang menandakan kelengkapan data: tanpa bintang berarti final, "
            "* berarti angka sementara, dan ** berarti angka sangat sementara yang masih bisa direvisi."
        ),
        "fungsi": (
            "Menjawab pertanyaan: \"Sektor mana yang butuh investigasi cepat karena bergerak tidak wajar, dan seberapa final "
            "angka tahun terbaru yang sedang dibaca?\""
        ),
        "contoh": (
            "Jika sektor Konstruksi pada 2024** melonjak +18,5% dan ditandai anomali, cek apakah ada proyek infrastruktur besar "
            "baru sekaligus ingat bahwa angka 2024** masih berstatus sangat sementara."
        ),
    },
]

ARAH_ANGKA_ITEMS: list[dict[str, str]] = [
    {
        "indikator": "PDRB (Total Nilai Tambah)",
        "kategori": "Nilai & Pertumbuhan",
        "badge_color": "primary",
        "naik": (
            "Skala ekonomi daerah membesar karena aktivitas produksi, perdagangan, dan jasa makin ramai. "
            "Implikasinya, kapasitas penciptaan pendapatan dan penyerapan tenaga kerja cenderung meningkat."
        ),
        "turun": (
            "Aktivitas ekonomi wilayah menyusut dibanding tahun sebelumnya, biasanya akibat guncangan permintaan, "
            "penurunan produksi utama, atau perlambatan usaha. Perlu dicek sektor mana yang paling terdampak."
        ),
    },
    {
        "indikator": "ADHB (Harga Berlaku)",
        "kategori": "Nilai & Pertumbuhan",
        "badge_color": "blue",
        "naik": (
            "Nilai transaksi rupiah bertambah, tetapi belum tentu volume produksinya ikut naik—bisa saja sebagian besar "
            "karena harga jual melonjak (inflasi). Selalu bandingkan dengan ADHK agar tidak salah menilai kinerja riil."
        ),
        "turun": (
            "Perputaran uang di sektor tersebut mengecil karena volume output turun, harga komoditas jatuh, atau keduanya. "
            "Waspadai penurunan omzet pelaku usaha dan potensi turunnya penerimaan pajak daerah."
        ),
    },
    {
        "indikator": "ADHK (Harga Konstan)",
        "kategori": "Nilai & Pertumbuhan",
        "badge_color": "green",
        "naik": (
            "Jumlah fisik barang dan jasa yang benar-benar diproduksi meningkat tanpa bias inflasi. "
            "Ini tanda paling sehat bahwa kapasitas produksi dan permintaan riil di lapangan benar-benar tumbuh."
        ),
        "turun": (
            "Produksi nyata berkurang (kontraksi riil), misalnya karena gagal panen, pabrik mengurangi shift, atau kunjungan "
            "konsumen anjlok. Risiko pemutusan kerja dan turunnya pendapatan riil masyarakat perlu diwaspadai."
        ),
    },
    {
        "indikator": "YoY / Pertumbuhan Riil (%)",
        "kategori": "Nilai & Pertumbuhan",
        "badge_color": "green",
        "naik": (
            "Jika positif dan makin tinggi (misal 4% → 6%), laju ekspansi ekonomi sedang berakselerasi. "
            "Implikasinya, momentum usaha menguat—namun tetap pantau IHI agar pertumbuhan tidak memicu panasnya harga."
        ),
        "turun": (
            "Jika tetap positif tapi lebih rendah (misal 6% → 3%), ekonomi masih tumbuh namun melambat. "
            "Jika menembus negatif (−), ekonomi mengalami kontraksi/resesi sektoral yang membutuhkan stimulus atau pembenahan pasokan."
        ),
    },
    {
        "indikator": "Pangsa / Distribusi (%)",
        "kategori": "Harga & Kontribusi",
        "badge_color": "violet",
        "naik": (
            "Peran sektor tersebut makin dominan dalam struktur ekonomi daerah, baik karena tumbuh lebih cepat dari rata-rata "
            "maupun karena harga komoditasnya naik lebih tinggi. Sektor ini makin menentukan nasib ekonomi wilayah."
        ),
        "turun": (
            "Kontribusi relatifnya mengecil—bukan selalu berarti sektornya rugi, bisa jadi sektor lain melaju jauh lebih kencang. "
            "Namun jika pangsa sektor unggulan terus tergerus disertai YoY rendah, daya saingnya patut dievaluasi."
        ),
    },
    {
        "indikator": "IHI & Inflasi Implisit (%)",
        "kategori": "Harga & Kontribusi",
        "badge_color": "orange",
        "naik": (
            "Rata-rata harga jual/tarif di sektor tersebut meningkat. Jika Inflasi IHI jauh melampaui YoY ADHK, artinya kenaikan "
            "nominal lebih banyak didorong mahalnya harga—waspadai tekanan biaya bahan baku dan beban daya beli konsumen."
        ),
        "turun": (
            "Jika Inflasi IHI melandai, tekanan harga mereda dan lebih sehat bagi konsumen. "
            "Namun jika negatif (−/deflasi), harga jual turun akibat kelebihan pasokan atau lesunya permintaan, yang bisa menekan margin produsen."
        ),
    },
    {
        "indikator": "SoG (Sumber Pertumbuhan, pp)",
        "kategori": "Harga & Kontribusi",
        "badge_color": "blue",
        "naik": (
            "Sektor tersebut menjadi mesin penggerak utama yang menyumbang porsi terbesar pertumbuhan ekonomi daerah tahun ini. "
            "Menjaga kelancaran usaha dan rantai pasok di sektor ini berdampak langsung ke pertumbuhan total wilayah."
        ),
        "turun": (
            "Jika mengecil mendekati nol, dorongan sektor melemah; jika negatif (−), sektor tersebut resmi menjadi penarik turun "
            "(drag) pertumbuhan wilayah sehingga memotong capaian sektor-sektor lain yang sedang tumbuh positif."
        ),
    },
    {
        "indikator": "Pergeseran Primer → Sekunder/Tersier",
        "kategori": "Struktur & Peringatan",
        "badge_color": "primary",
        "naik": (
            "Meningkatnya porsi Sekunder (industri/konstruksi) dan Tersier (perdagangan/jasa) menandai transformasi menuju ekonomi "
            "bernilai tambah lebih tinggi, urbanisasi, dan perluasan lapangan kerja non-pertanian."
        ),
        "turun": (
            "Jika porsi Sekunder/Tersier menyusut atau satu kelompok saja mendominasi ekstrem (>50–60%), ekonomi daerah menjadi "
            "kurang terdiversifikasi dan lebih rentan saat komoditas utama atau satu industri unggulan terkena guncangan."
        ),
    },
    {
        "indikator": "Anomali (Lonjakan / Penurunan Tajam)",
        "kategori": "Struktur & Peringatan",
        "badge_color": "red",
        "naik": (
            "Lonjakan tajam (misal YoY ≥10% atau Inflasi IHI ≥5%) tidak otomatis kabar baik—bisa karena proyek besar baru atau "
            "efek pemulihan dari basis rendah tahun lalu, tetapi bisa juga karena gejolak harga sesaat. Selalu cek konteks subsektornya."
        ),
        "turun": (
            "Penurunan tajam, kontraksi dalam, atau deflasi beruntun adalah sinyal peringatan dini adanya gangguan produksi, "
            "penutupan usaha, gagal panen, atau anjloknya permintaan yang memerlukan investigasi segera."
        ),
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
            r"\begin{aligned} \text{PDRB}_{i,t} &= \sum_{j=1}^{m_i} \text{NTB}_{i,j,t} \\ \text{PDRB}_{\text{Total},t} &= \sum_{i=1}^{17} \text{PDRB}_{i,t} \end{aligned}",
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
            r"\begin{aligned} \text{IHI}_{i,t} &= \frac{\text{ADHB}_{i,t}}{\text{ADHK}_{i,t}} \times 100 \\ \pi_{i,t} &= \frac{\text{IHI}_{i,t} - \text{IHI}_{i,t-1}}{\text{IHI}_{i,t-1}} \times 100\% \end{aligned}",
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
            r"\begin{aligned} \text{ADHB}_t &= Q_t \cdot P_t \cdot r_{\text{NTB}} \\ \text{ADHK}_t &= Q_t \cdot P_0 \cdot r_{\text{NTB}} \\ \text{ADHK}_t &= \text{ADHK}_0 \times \frac{I_{Q,t}}{100} \end{aligned}",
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
            r"\begin{aligned} \text{ADHK}_t &= \frac{\text{ADHB}_t}{\text{IHI}_t / 100} \\ \text{NTB}_t &= \text{Output}_t - \text{KA}_t \\ \text{NTB}_t &= \text{BP} + \text{SU} + \text{Penyusutan} + \text{Pajak Neto} \end{aligned}",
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
        "9 variabel inti yang tampil di seluruh halaman aplikasi, dijelaskan dengan arti mendalam, fungsi analisis, dan contoh angka nyata dalam bahasa sehari-hari."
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
            in (k["istilah"] + " " + k["arti"] + " " + k["fungsi"] + " " + k["contoh"]).lower()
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
                st.markdown(f"**Fungsi:** {item['fungsi']}")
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
    st.subheader("Panduan membaca arah angka: Jika naik vs Jika turun", anchor=False)
    st.caption(
        "Acuan cepat menafsirkan pergerakan naik (+) dan turun (−) pada setiap indikator utama PDRB beserta penyebab umum dan implikasinya."
    )

    kat_arah = st.segmented_control(
        "Filter kategori arah angka",
        options=["Semua", "Nilai & Pertumbuhan", "Harga & Kontribusi", "Struktur & Peringatan"],
        default="Semua",
        required=True,
        label_visibility="collapsed",
        key="arah_angka_filter_kat",
    )
    arah_view = [
        item
        for item in ARAH_ANGKA_ITEMS
        if kat_arah == "Semua" or item["kategori"] == kat_arah
    ]

    with st.grid(2, gap="small"):
        for item in arah_view:
            with st.container(border=True, height="stretch"):
                st.markdown(f"**{item['indikator']}**")
                st.markdown(f":{item['badge_color']}-badge[{item['kategori']}]")
                st.markdown(f":green-badge[Jika naik (+)] {item['naik']}")
                st.markdown(f":red-badge[Jika turun (−)] {item['turun']}")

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
