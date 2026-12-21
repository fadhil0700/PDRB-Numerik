"""
Katalog referensi 17 Sektor (Kategori) & 62 Subsektor (Subkategori) PDRB
berdasarkan KBLI 2009 / SNA 2008 serta metodologi penghitungan resmi BPS
(disusun dari struktur BAB II Publikasi PDRB Menurut Lapangan Usaha BPS).
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class SubsektorMeta:
    kode_sub: str
    kode_sektor: str
    nama: str
    kbli_codes: str
    keywords: tuple[str, ...]
    ruang_lingkup: str
    pendekatan: str
    metode_adhk: str
    indikator: str
    sumber_data: str
    tips_anomali: str


@dataclass(frozen=True)
class SektorMeta:
    kode: str
    nama: str
    nama_singkat: str
    kelompok: str
    icon: str
    keywords: tuple[str, ...]
    ruang_lingkup: str
    pendekatan: str
    metode_adhk: str
    sumber_data: str


SEKTOR_MASTER: tuple[SektorMeta, ...] = (
    SektorMeta(
        kode="A",
        nama="Pertanian, Kehutanan, dan Perikanan",
        nama_singkat="Pertanian & Perikanan",
        kelompok="Primer",
        icon=":material/agriculture:",
        keywords=("pertanian", "kehutanan", "perikanan", "perkebunan", "peternakan", "tanaman pangan", "hortikultura"),
        ruang_lingkup="Segala pengusahaan hayati dari alam (barang biologis/hidup), termasuk produksi subsisten, tanaman semusim/tahunan, peternakan, kehutanan, perikanan, serta CBR/WIP (SNA 2008).",
        pendekatan="Pendekatan produksi (output utama + ikutan + CBR/WIP + pelengkap dikurangi konsumsi antara).",
        metode_adhk="Revaluasi (produksi tahun berjalan × harga tahun dasar).",
        sumber_data="Statistik Pertanian/Hortikultura/Kehutanan/Perikanan BPS, Dinas Pangan & Pertanian, Dinas Perikanan & Peternakan, Perum Perhutani, SOUT.",
    ),
    SektorMeta(
        kode="B",
        nama="Pertambangan dan Penggalian",
        nama_singkat="Pertambangan & Penggalian",
        kelompok="Primer",
        icon=":material/diamond:",
        keywords=("pertambangan", "penggalian", "tambang", "migas", "batubara", "bijih logam"),
        ruang_lingkup="Pengambilan mineral dan bahan galian alam: migas & panas bumi, batubara & lignit, bijih logam, serta penggalian batuan/pasir/tanah liat/kapur/marmer.",
        pendekatan="Pendekatan produksi (kuantum × harga produsen/ICP/HBA dikurangi konsumsi antara).",
        metode_adhk="Revaluasi untuk migas/batubara; deflasi IHP untuk bijih logam.",
        sumber_data="Ditjen Migas & Minerba ESDM, Statistik Pertambangan BPS, Statistik PLN, Survei Khusus DNP, Dinas Pendapatan Daerah.",
    ),
    SektorMeta(
        kode="C",
        nama="Industri Pengolahan",
        nama_singkat="Industri Pengolahan",
        kelompok="Sekunder",
        icon=":material/factory:",
        keywords=("industri pengolahan", "manufaktur", "pabrik", "pengolahan"),
        ruang_lingkup="Perubahan kimia atau fisik bahan/komponen menjadi produk baru, termasuk maklon dan pengolahan barang dari pihak lain atas dasar kontrak (KBLI 10–33).",
        pendekatan="Pendekatan produksi (output berlaku dikurangi konsumsi antara; acuan rasio NTB SUT 2010).",
        metode_adhk="Revaluasi untuk pengilangan migas; ekstrapolasi indeks produksi IBS/IMK untuk industri non-migas.",
        sumber_data="Direktorat Statistik Industri BPS (IBS & IMK), Direktorat Statistik Harga BPS, Ditjen Migas ESDM, Survei Khusus DNP.",
    ),
    SektorMeta(
        kode="D",
        nama="Pengadaan Listrik dan Gas",
        nama_singkat="Listrik & Gas",
        kelompok="Sekunder",
        icon=":material/bolt:",
        keywords=("listrik", "ketenagalistrikan", "pengadaan gas", "uap panas", "produksi es"),
        ruang_lingkup="Pembangkitan, transmisi, dan distribusi listrik (PLN & non-PLN), gas alam/buatan melalui jaringan pipa, uap/air panas, udara dingin, serta produksi es.",
        pendekatan="Pendekatan produksi (kuantum × harga dasar/produsen × rasio NTB).",
        metode_adhk="Revaluasi (kuantum tahun berjalan × harga tahun dasar × rasio NTB).",
        sumber_data="PT PLN (Persero), non-PLN, PT PGN (Persero), Statistik Pertambangan & Energi BPS.",
    ),
    SektorMeta(
        kode="E",
        nama="Pengadaan Air, Pengelolaan Sampah, Limbah dan Daur Ulang",
        nama_singkat="Air, Sampah & Limbah",
        kelompok="Sekunder",
        icon=":material/water_drop:",
        keywords=("pengadaan air", "air bersih", "sampah", "limbah", "daur ulang", "remediasi"),
        ruang_lingkup="Pengumpulan, penjernihan, dan distribusi air bersih via pipa (non-irigasi pertanian), serta pengelolaan sampah, limbah padat/cair, dan daur ulang.",
        pendekatan="Produksi untuk pengadaan air; pendapatan (termasuk APBN/APBD) untuk pengelolaan sampah/limbah.",
        metode_adhk="Revaluasi untuk air bersih (estimasi harga memakai IHK air/bahan bakar jika tertunda).",
        sumber_data="Subdit Statistik Pertambangan & Energi BPS, Survei Tahunan Air Bersih, APBN/APBD Kemenkeu, IBS BPS.",
    ),
    SektorMeta(
        kode="F",
        nama="Konstruksi",
        nama_singkat="Konstruksi",
        kelompok="Sekunder",
        icon=":material/construction:",
        keywords=("konstruksi", "bangunan", "infrastruktur", "kontraktor", "jalan tol", "gedung"),
        ruang_lingkup="Konstruksi gedung tempat tinggal/non-tinggal, bangunan sipil (jalan, jembatan, bendungan, irigasi), instalasi khusus, pengerukan, dan sewa alat dengan operator.",
        pendekatan="Ekstrapolasi indeks konstruksi untuk output berlaku; commodity flow bahan bangunan (semen, kayu, galian) untuk biaya antara.",
        metode_adhk="Deflasi output berlaku menggunakan IHPB konstruksi, dikali rasio NTB tahun dasar.",
        sumber_data="Subdit Neraca Barang & Konstruksi BPS, IHPB BPS, Ditjen Migas (aspal), Asosiasi Semen Indonesia (ASI), impor bahan bangunan.",
    ),
    SektorMeta(
        kode="G",
        nama="Perdagangan Besar dan Eceran; Reparasi Mobil dan Sepeda Motor",
        nama_singkat="Perdagangan & Reparasi",
        kelompok="Tersier / Jasa",
        icon=":material/storefront:",
        keywords=("perdagangan", "reparasi mobil", "reparasi sepeda motor", "eceran", "grosir"),
        ruang_lingkup="Penjualan barang tanpa perubahan teknis (grosir/eceran) termasuk penyortiran & pengepakan, serta perdagangan dan reparasi mobil/sepeda motor. Output berupa marjin perdagangan.",
        pendekatan="Commodity flow (rasio marjin × [output domestik + impor] × rasio NTB) untuk perdagangan; produksi (jumlah kendaraan) untuk reparasi.",
        metode_adhk="Commodity flow konstan untuk perdagangan; deflasi IHK umum untuk reparasi kendaraan.",
        sumber_data="Subdit Neraca Barang & Jasa BPS, Statistik Transportasi, data impor, IHK umum BPS, survei DNP.",
    ),
    SektorMeta(
        kode="H",
        nama="Transportasi dan Pergudangan",
        nama_singkat="Transportasi & Logistik",
        kelompok="Tersier / Jasa",
        icon=":material/local_shipping:",
        keywords=("transportasi", "pergudangan", "angkutan", "logistik", "kurir", "ekspedisi"),
        ruang_lingkup="Angkutan rel, darat, laut, sungai/danau/penyeberangan, udara, pergudangan, tol, terminal, pelabuhan, bongkar muat, pos, dan kurir.",
        pendekatan="Pendekatan produksi (indikator penumpang/barang/armada × tarif rata-rata × rasio NTB; laporan keuangan BUMN/Tbk).",
        metode_adhk="Ekstrapolasi indeks penumpang/barang/armada; deflasi IHK penunjang transport untuk pergudangan/pos/kurir.",
        sumber_data="PT KAI, Info Lantas POLRI, Pelindo, PELNI, ASDP, Angkasa Pura, Garuda, Jasa Marga, Kemenhub, IHK BPS.",
    ),
    SektorMeta(
        kode="I",
        nama="Penyediaan Akomodasi dan Makan Minum",
        nama_singkat="Akomodasi & Kuliner",
        kelompok="Tersier / Jasa",
        icon=":material/hotel:",
        keywords=("akomodasi", "makan minum", "hotel", "restoran", "kuliner", "penginapan"),
        ruang_lingkup="Penginapan jangka pendek (hotel berbintang/non-bintang, motel, losmen, kos/asrama) dan penyediaan makanan/minuman untuk konsumsi segera (restoran, kafe, take-away).",
        pendekatan="Produksi (malam kamar × tarif untuk akomodasi; penduduk × pengeluaran makan di luar rumah untuk makan minum).",
        metode_adhk="Revaluasi untuk akomodasi; deflasi IHK makanan jadi/minuman/rokok untuk makan minum.",
        sumber_data="Subdit Statistik Pariwisata (Survei Hotel Tahunan), Proyeksi Penduduk, Susenas, IHK BPS.",
    ),
    SektorMeta(
        kode="J",
        nama="Informasi dan Komunikasi",
        nama_singkat="Informasi & Komunikasi",
        kelompok="Tersier / Jasa",
        icon=":material/wifi:",
        keywords=("informasi", "komunikasi", "infokom", "telekomunikasi", "penyiaran", "pemrograman"),
        ruang_lingkup="Penerbitan cetak/digital/software, produksi film/video/musik, penyiaran radio/TV, telekomunikasi seluler & jaringan data, pemrograman & konsultasi TI.",
        pendekatan="Pendekatan produksi (survei IBS & laporan keuangan perusahaan go public telekomunikasi/media).",
        metode_adhk="Deflasi menggunakan IHP percetakan/penerbitan dan IHK jasa komunikasi/umum.",
        sumber_data="IBS & Subdit TI BPS, Kemenparekraf, laporan keuangan emiten telekomunikasi (Telkom, Telkomsel, Indosat, XL, Smartfren), IHK/IHP BPS.",
    ),
    SektorMeta(
        kode="K",
        nama="Jasa Keuangan dan Asuransi",
        nama_singkat="Keuangan & Asuransi",
        kelompok="Tersier / Jasa",
        icon=":material/account_balance:",
        keywords=("keuangan", "asuransi", "perbankan", "bank", "dana pensiun", "pegadaian"),
        ruang_lingkup="Perantara keuangan (bank sentral, bank umum/syariah, BPR, KSP, BMT dengan metode FISIM), asuransi & dana pensiun, pegadaian/leasing/modal ventura, serta penunjang pasar modal.",
        pendekatan="Produksi (jasa eksplisit + FISIM untuk bank; underwriting + investasi untuk asuransi); pengeluaran untuk Bank Indonesia.",
        metode_adhk="Deflasi menggunakan IHK umum dan/atau indeks implisit PDRB tanpa jasa perantara keuangan.",
        sumber_data="Bank Indonesia, OJK, PT Pegadaian, PT BEI, PT KPEI, PT KSEI, Subdit Statistik Keuangan & Harga Konsumen BPS.",
    ),
    SektorMeta(
        kode="L",
        nama="Real Estat",
        nama_singkat="Real Estat",
        kelompok="Tersier / Jasa",
        icon=":material/apartment:",
        keywords=("real estat", "real estate", "properti", "sewa rumah", "persewaan bangunan"),
        ruang_lingkup="Persewaan, agen/perantara jual-beli, serta pemeliharaan bangunan tempat tinggal (termasuk imputasi sewa rumah) dan non-tempat tinggal.",
        pendekatan="Produksi (pengeluaran sewa/kapita × penduduk untuk hunian; luas bangunan × tarif sewa/m² untuk non-hunian).",
        metode_adhk="Ekstrapolasi menggunakan indeks luas bangunan.",
        sumber_data="Susenas, Sensus Penduduk (imputasi sewa), riset asosiasi properti, SKSPJ BPS.",
    ),
    SektorMeta(
        kode="M,N",
        nama="Jasa Perusahaan",
        nama_singkat="Jasa Perusahaan",
        kelompok="Tersier / Jasa",
        icon=":material/business_center:",
        keywords=("jasa perusahaan", "konsultan", "profesional", "hukum", "akuntansi", "periklanan", "tenaga kerja"),
        ruang_lingkup="Gabungan Kategori M (hukum, akuntansi, arsitek/teknik, litbang, periklanan) dan Kategori N (sewa tanpa operator, penyaluran tenaga kerja, travel, keamanan, kebersihan gedung).",
        pendekatan="Pendekatan produksi (jumlah tenaga kerja × rata-rata output per tenaga kerja × rasio NTB).",
        metode_adhk="Revaluasi (dan deflasi IHK umum sebagai indikator penunjang).",
        sumber_data="Direktorat Statistik Kependudukan & Ketenagakerjaan BPS, Subdit Statistik Harga Konsumen BPS.",
    ),
    SektorMeta(
        kode="O",
        nama="Administrasi Pemerintahan, Pertahanan dan Jaminan Sosial Wajib",
        nama_singkat="Adm. Pemerintahan",
        kelompok="Tersier / Jasa",
        icon=":material/gavel:",
        keywords=("administrasi pemerintahan", "pemerintahan", "pertahanan", "jaminan sosial", "pns", "asn"),
        ruang_lingkup="Aktivitas pemerintahan umum, legislatif, perpajakan, pertahanan/keamanan, imigrasi, hubungan luar negeri, dan jaminan sosial wajib (tidak termasuk pengajaran/RS pemerintah).",
        pendekatan="Pendekatan biaya/pengeluaran (belanja pegawai + penyusutan).",
        metode_adhk="Ekstrapolasi menggunakan indeks tertimbang jumlah PNS menurut golongan kepangkatan.",
        sumber_data="Realisasi APBN (Kemenkeu), Realisasi APBD (Biro Keuangan Daerah), Statistik Keuangan Pemda (K1–K3), BKN.",
    ),
    SektorMeta(
        kode="P",
        nama="Jasa Pendidikan",
        nama_singkat="Jasa Pendidikan",
        kelompok="Tersier / Jasa",
        icon=":material/school:",
        keywords=("pendidikan", "sekolah", "kampus", "universitas", "paud", "pengajaran"),
        ruang_lingkup="Pendidikan negeri dan swasta semua jenjang (PAUD, dasar, menengah, tinggi, pelatihan/kursus, penunjang pendidikan).",
        pendekatan="Pengeluaran untuk pendidikan pemerintah; produksi untuk pendidikan swasta.",
        metode_adhk="Deflasi untuk pemerintah; revaluasi untuk swasta.",
        sumber_data="Realisasi APBN/APBD, Kemendikbud, Kemenag, Survei Khusus DNP/DNPeng, IHK BPS.",
    ),
    SektorMeta(
        kode="Q",
        nama="Jasa Kesehatan dan Kegiatan Sosial",
        nama_singkat="Kesehatan & Sosial",
        kelompok="Tersier / Jasa",
        icon=":material/local_hospital:",
        keywords=("kesehatan", "kegiatan sosial", "rumah sakit", "klinik", "dokter", "medis", "puskesmas"),
        ruang_lingkup="Rumah sakit, klinik, praktik dokter, paramedis, evakuasi medis, kesehatan tradisional, kesehatan hewan, dan panti/kegiatan sosial.",
        pendekatan="Pengeluaran untuk layanan pemerintah; produksi untuk layanan swasta.",
        metode_adhk="Deflasi untuk pemerintah; revaluasi untuk swasta.",
        sumber_data="Realisasi APBN/APBD, Kemenkes, Susenas, Survei Khusus DNP/DNPeng, IHK BPS.",
    ),
    SektorMeta(
        kode="R,S,T,U",
        nama="Jasa Lainnya",
        nama_singkat="Jasa Lainnya",
        kelompok="Tersier / Jasa",
        icon=":material/theater_comedy:",
        keywords=("jasa lainnya", "hiburan", "rekreasi", "kesenian", "pekerja domestik", "badan internasional"),
        ruang_lingkup="Gabungan 4 kategori: R (kesenian, hiburan, rekreasi), S (keanggotaan organisasi, reparasi barang pribadi, jasa perorangan), T (pekerja domestik & produksi rumah tangga sendiri), U (badan internasional).",
        pendekatan="Produksi (pajak tontonan/tenaga kerja) untuk R & S; pengeluaran per kapita/SKTIR untuk T; pendekatan biaya untuk U.",
        metode_adhk="Deflasi (IHK rekreasi/olahraga untuk R; IHK umum untuk S, T, U) dan ekstrapolasi indeks produksi.",
        sumber_data="Kemenparekraf, Sensus Ekonomi, Susenas, SKTIR, PEK Air Bersih, laporan keuangan badan internasional, IHK BPS.",
    ),
)

SUBSEKTOR_MASTER: tuple[SubsektorMeta, ...] = (
    # --- A: PERTANIAN, KEHUTANAN, DAN PERIKANAN ---
    SubsektorMeta(
        "2.1.1.1", "A", "Tanaman Pangan", "KBLI 011",
        ("tanaman pangan", "padi", "palawija", "jagung", "kedelai", "kedele", "ubi kayu", "ubi jalar", "kacang tanah", "kacang hijau", "serelia", "gkg", "talas", "sorgum"),
        "Komoditas bahan pangan semusim: padi (GKG), jagung pipilan kering, kedelai, kacang tanah/hijau, ubi jalar/kayu, talas, dan serelia lainnya.",
        "Produksi (output utama + ikutan + WIP + pelengkap − konsumsi antara).",
        "Revaluasi (produksi berjalan × harga tahun dasar 2010).",
        "Produksi padi/palawija, harga produsen, IHP tanaman pangan, indeks biaya produksi petani.",
        "Seksi Statistik Pertanian & Keuangan BPS Provinsi, Sensus Pertanian, SOUT.",
        "Sensitif cuaca (El Niño/La Niña), musim panen raya/paceklik, dan konversi lahan sawah tadah hujan.",
    ),
    SubsektorMeta(
        "2.1.1.2", "A", "Tanaman Hortikultura", "KBLI 011–012",
        ("hortikultura", "sayuran", "buah-buahan", "buah", "biofarmaka", "tanaman hias", "cabai", "bawang"),
        "Hortikultura semusim dan tahunan: sayuran, buah-buahan, tanaman biofarmaka/obat, dan tanaman hias.",
        "Produksi (output utama + ikutan + WIP/CBR − konsumsi antara).",
        "Revaluasi (kuantum × harga dasar).",
        "Produksi hortikultura, harga produsen perdesaan, IHP hortikultura.",
        "Subdit Statistik Hortikultura, Subdit Harga Perdesaan & Produsen BPS, Sensus Pertanian.",
        "Volatilitas harga musiman tinggi (cabai, bawang) sering memicu lonjakan IHI dibanding pertumbuhan riil.",
    ),
    SubsektorMeta(
        "2.1.1.3", "A", "Tanaman Perkebunan", "KBLI 011–012",
        ("perkebunan", "kelapa sawit", "sawit", "karet", "kopi", "teh", "kakao", "tebu", "tembakau", "cengkeh", "pala", "lada", "kelapa", "jambu mete"),
        "Perkebunan rakyat maupun perusahaan (semusim & tahunan): tebu, tembakau, kelapa, sawit, karet, kopi, teh, kakao, rempah, dsb.",
        "Produksi (output + CBR tanaman belum menghasilkan − konsumsi antara).",
        "Revaluasi (kuantum × harga tahun dasar).",
        "Produksi komoditas perkebunan, harga produsen, IHP perkebunan.",
        "Dinas Pangan dan Pertanian, BPS Provinsi, Subdit Harga Produsen & Perdesaan, Sensus Pertanian.",
        "Dipengaruhi siklus harga komoditas global dan umur produktif tanaman (CBR).",
    ),
    SubsektorMeta(
        "2.1.1.4", "A", "Peternakan", "KBLI 014",
        ("peternakan", "ternak", "sapi", "kerbau", "kambing", "domba", "ayam", "unggas", "itik", "telur", "susu segar", "broiler"),
        "Pembibitan, budidaya, pemotongan ternak & unggas serta hasil berulang (telur, susu segar), baik rakyat maupun perusahaan.",
        "Produksi (output utama + ikutan + CBR − konsumsi antara).",
        "Revaluasi (kuantum ternak/telur/susu × harga tahun dasar).",
        "Populasi & produksi daging/telur/susu, harga produsen, IHP peternakan.",
        "Dinas Perikanan dan Peternakan, BPS Provinsi, Survei Perusahaan Peternakan, Sensus Pertanian.",
        "Rentan wabah ternak (PMK, flu burung), lonjakan harga pakan, dan lonjakan musiman hari raya.",
    ),
    SubsektorMeta(
        "2.1.1.5", "A", "Jasa Pertanian dan Perburuan", "KBLI 016–017",
        ("jasa pertanian", "perburuan", "satwa liar", "penangkaran", "sewa alat pertanian"),
        "Jasa penunjang pertanian atas dasar balas jasa/kontrak, sewa alat/hewan beserta operator, perburuan, dan penangkaran satwa liar.",
        "Imputasi proporsi pengeluaran jasa terhadap output pertanian; devisa untuk satwa liar.",
        "Revaluasi/proporsi terhadap output pertanian konstan.",
        "Output pertanian, rasio biaya jasa pertanian, nilai penjualan/devisa satwa liar.",
        "Subdit Neraca Barang BPS, Sensus Pertanian, SOUT, Ditjen KSDAE KLHK.",
        "Umumnya bergerak searah total output pertanian; lonjakan tajam menandakan revisi rasio imputasi.",
    ),
    SubsektorMeta(
        "2.1.2", "A", "Kehutanan dan Penebangan Kayu", "KBLI 02",
        ("kehutanan", "penebangan kayu", "kayu gelondongan", "kayu bulat", "rotan", "bambu", "getah", "reboisasi", "hutan"),
        "Penebangan kayu (rimba/budidaya), pengambilan kayu bakar, rotan, bambu, daun, getah, akar, serta jasa kehutanan & reboisasi kontrak.",
        "Pendekatan produksi (kuantum hasil hutan × harga produsen − konsumsi antara).",
        "Revaluasi (kuantum × harga dasar).",
        "Produksi kayu bulat & hasil hutan bukan kayu, IHP kehutanan.",
        "Perum Perhutani, Dinas Pangan & Pertanian, Subdit Statistik Kehutanan BPS, Sensus Pertanian.",
        "Perhatikan perubahan kuota tebang, kebijakan konservasi hutan, atau jeda pelaporan Perhutani.",
    ),
    SubsektorMeta(
        "2.1.3", "A", "Perikanan", "KBLI 03",
        ("perikanan", "ikan", "tangkap", "budidaya ikan", "tambak", "karamba", "jaring apung", "kolam", "rumput laut", "udang", "crustacea", "mollusca"),
        "Penangkapan, pembenihan, dan budidaya ikan serta biota air (air tawar, payau, laut), termasuk tambak, karamba/jaring apung, dan jasa perikanan.",
        "Pendekatan produksi (output tangkap/budidaya − konsumsi antara).",
        "Revaluasi (kuantum × harga dasar).",
        "Produksi perikanan, harga produsen ikan, IHP & indeks biaya produksi perikanan.",
        "Dinas Perikanan dan Peternakan, Subdit Statistik Perikanan BPS, Survei Perusahaan Perikanan.",
        "Dipengaruhi musim angin/cuaca, kualitas air waduk/karamba, dan harga pakan ikan.",
    ),

    # --- B: PERTAMBANGAN DAN PENGGALIAN ---
    SubsektorMeta(
        "2.2.1", "B", "Pertambangan Minyak, Gas dan Panas Bumi", "KBLI 06",
        ("minyak bumi", "gas alam", "panas bumi", "migas", "geothermal", "crude petroleum", "eksplorasi migas"),
        "Produksi minyak bumi mentah, gas alam, cairan hidrokarbon, serta operasi/pengembangan lokasi tambang migas dan panas bumi.",
        "Produksi (kuantum × ICP / harga gas / harga uap panas bumi − konsumsi antara).",
        "Revaluasi (kuantum × harga dasar 2010).",
        "Produksi migas & uap panas bumi, ICP, IHP gas dan panas bumi.",
        "Ditjen Migas ESDM, Statistik PLN, BEI/laporan keuangan perusahaan, Statistik Pertambangan Migas BPS.",
        "Sangat sensitif terhadap harga minyak dunia (ICP) yang membuat ADHB dan ADHK bergerak berbeda arah.",
    ),
    SubsektorMeta(
        "2.2.2", "B", "Pertambangan Batubara dan Lignit", "KBLI 05",
        ("pertambangan batubara", "batubara", "lignit", "coal", "antrasit", "bituminous"),
        "Penambangan & pengeboran batubara/lignit (terbuka maupun bawah tanah), pencucian, penyaringan, dan pemadatan.",
        "Produksi (kuantum × HBA − konsumsi antara).",
        "Revaluasi (kuantum × harga tahun dasar 2010).",
        "Produksi batubara/lignit, Harga Batubara Acuan (HBA).",
        "Ditjen Minerba ESDM, Statistik Pertambangan Non-Migas BPS, Dinas Pendapatan Daerah.",
        "Lonjakan HBA memicu inflasi implisit (IHI) ekstrem saat volume riil stagnan.",
    ),
    SubsektorMeta(
        "2.2.3", "B", "Pertambangan Bijih Logam", "KBLI 07",
        ("bijih logam", "pasir besi", "bijih besi", "tembaga", "nikel", "bauksit", "timah", "emas", "perak", "mangan", "mineral logam"),
        "Pertambangan & pengolahan awal bijih besi dan non-besi (tembaga, nikel, timah, aluminium, emas, perak, platina, dsb.).",
        "Pendekatan produksi.",
        "Deflasi menggunakan IHP tembaga dan emas.",
        "Produksi bijih logam, IHP tembaga & emas.",
        "Ditjen Minerba ESDM, Statistik Pertambangan Non-Migas BPS.",
        "Sensitif terhadap kebijakan hilirisasi/larangan ekspor bijih dan harga logam dunia.",
    ),
    SubsektorMeta(
        "2.2.4", "B", "Pertambangan dan Penggalian Lainnya", "KBLI 08",
        ("penggalian lainnya", "penggalian", "batu gunung", "batu kali", "batu kapur", "kerikil", "marmer", "pasir", "silika", "kwarsa", "kaolin", "tanah liat", "garam galian"),
        "Penggalian batuan, pasir, tanah liat, batu kapur, koral, kerikil, marmer, silika, kwarsa, kaolin, dan garam hasil penggalian.",
        "Pendekatan produksi (kuantum bahan galian × harga).",
        "Revaluasi/ekstrapolasi survei bahan galian.",
        "Produksi bahan galian tahunan/triwulanan.",
        "Statistik Penggalian tahunan BPS, Survei Khusus Direktorat Neraca Produksi (DNP).",
        "Umumnya berkorelasi dengan aktivitas proyek konstruksi & infrastruktur wilayah.",
    ),

    # --- C: INDUSTRI PENGOLAHAN ---
    SubsektorMeta(
        "2.3.1", "C", "Industri Pengolahan Batubara dan Pengilangan Migas", "KBLI 19",
        ("pengolahan batubara", "pengilangan migas", "pengilangan minyak", "kilang", "bbm", "lng", "gasoline", "kokas", "propane", "butane"),
        "Pengubahan minyak bumi, gas, dan batubara menjadi BBM, LNG, kokas, butane, propane, minyak tanah, ter, dll. (KBLI 19).",
        "Produksi (kuantum × harga migas/LNG − konsumsi antara).",
        "Revaluasi untuk pengilangan migas; ekstrapolasi indeks produksi untuk batubara.",
        "Produksi kilang migas, harga LNG ekspor, IHP industri batubara.",
        "Ditjen Migas ESDM, Direktorat Statistik Industri/Distribusi/Harga BPS, Neraca Pengeluaran BPS.",
        "Dipengaruhi jadwal pemeliharaan kilang (turnaround) dan fluktuasi kurs serta harga minyak dunia.",
    ),
    SubsektorMeta(
        "2.3.2", "C", "Industri Makanan dan Minuman", "KBLI 10, 11",
        ("industri makanan", "industri minuman", "makanan dan minuman", "mamin", "pengolahan makanan", "pangan olahan", "air mineral", "roti", "tepung", "mie"),
        "Pengolahan produk pertanian/perkebunan/perikanan menjadi makanan, produk setengah jadi, dan minuman (non-jus segar/teh/kopi tertentu). KBLI 10 & 11.",
        "Produksi (output konstan × indeks harga − konsumsi antara; SUT 2010).",
        "Ekstrapolasi indeks produksi IBS & IMK.",
        "Indeks produksi IBS & IMK makanan/minuman, IHP makanan/minuman.",
        "Direktorat Statistik Industri & Harga BPS, Survei Tahunan IBS/IMK, DNP.",
        "Tahan terhadap krisis dibanding industri berat, cenderung tumbuh stabil seiring populasi dan daya beli.",
    ),
    SubsektorMeta(
        "2.3.3", "C", "Industri Pengolahan Tembakau", "KBLI 12",
        ("pengolahan tembakau", "industri tembakau", "rokok", "cerutu", "tembakau pipa", "snuff", "kretek"),
        "Pengolahan tembakau menjadi rokok kretek/putih, cerutu, snuff, serta pemotongan/pengeringan tembakau olahan (bukan penanaman). KBLI 12.",
        "Produksi (ekstrapolasi indeks produksi × indeks harga − konsumsi antara).",
        "Ekstrapolasi indeks produksi IBS/IMK.",
        "Indeks produksi & IHP industri tembakau.",
        "BPS (IBS, IMK, Harga Produsen).",
        "Sensitif terhadap kenaikan tarif cukai hasil tembakau (CHT) yang mendorong harga/IHI naik.",
    ),
    SubsektorMeta(
        "2.3.4", "C", "Industri Tekstil dan Pakaian Jadi", "KBLI 13, 14",
        ("tekstil", "pakaian jadi", "garmen", "garment", "pemintalan", "penenunan", "batik", "rajutan", "benang", "kain"),
        "Pemintalan, penenunan, tekstil non-pakaian (sprei, karpet), penjahitan pakaian jadi, aksesoris, batik, rajutan. KBLI 13 & 14.",
        "Produksi (ekstrapolasi indeks produksi × indeks harga − konsumsi antara).",
        "Ekstrapolasi indeks produksi IBS/IMK.",
        "Indeks produksi IBS/IMK tekstil & garmen, IHP.",
        "BPS (IBS, IMK, Statistik Harga).",
        "Sangat terpengaruh permintaan ekspor AS/Eropa dan persaingan produk tekstil impor.",
    ),
    SubsektorMeta(
        "2.3.5", "C", "Industri Kulit, Barang dari Kulit, dan Alas Kaki", "KBLI 15",
        ("industri kulit", "alas kaki", "sepatu", "sandal", "tas kulit", "koper", "penyamakan kulit"),
        "Penyamakan & pengolahan kulit serta kulit imitasi menjadi alas kaki, koper, tas tangan, dan perlengkapan kulit. KBLI 15.",
        "Produksi (ekstrapolasi indeks produksi × indeks harga − konsumsi antara).",
        "Ekstrapolasi indeks produksi IBS/IMK.",
        "Indeks produksi IBS/IMK & IHP alas kaki/kulit.",
        "BPS (IBS, IMK, Statistik Harga).",
        "Fluktuasi tajam dapat berasal dari relokasi pabrik atau perubahan order ekspor alas kaki.",
    ),
    SubsektorMeta(
        "2.3.6", "C", "Industri Kayu, Barang dari Kayu dan Gabus, dan Anyaman", "KBLI 16",
        ("industri kayu", "barang dari kayu", "gabus", "anyaman", "kayu lapis", "plywood", "penggergajian", "kerajinan bambu"),
        "Penggergajian kayu, kayu lapis, komponen bangunan dari kayu, kerajinan kayu/rotan/bambu (tidak termasuk furnitur). KBLI 16.",
        "Produksi (ekstrapolasi indeks produksi × indeks harga − konsumsi antara).",
        "Ekstrapolasi indeks produksi IBS/IMK.",
        "Indeks produksi & IHP industri kayu.",
        "BPS (IBS, IMK, Statistik Harga).",
        "Terkait pasokan bahan baku kayu log serta permintaan ekspor plywood dan konstruksi.",
    ),
    SubsektorMeta(
        "2.3.7", "C", "Industri Kertas dan Barang dari Kertas, Percetakan, dan Reproduksi Media Rekam", "KBLI 17, 18",
        ("industri kertas", "kertas", "pulp", "bubur kayu", "percetakan", "reproduksi media", "kemasan kertas", "karton"),
        "Pembuatan pulp, kertas lembaran, barang kertas/karton, percetakan, dan reproduksi media rekaman. KBLI 17 & 18.",
        "Produksi (ekstrapolasi indeks produksi × indeks harga − konsumsi antara).",
        "Ekstrapolasi indeks produksi IBS/IMK.",
        "Indeks produksi & IHP kertas/percetakan.",
        "BPS (IBS, IMK, Statistik Harga).",
        "Lonjakan dapat dipicu kebutuhan kemasan e-commerce atau agenda cetak massal (mis. tahun pemilu).",
    ),
    SubsektorMeta(
        "2.3.8", "C", "Industri Kimia, Farmasi, dan Obat Tradisional", "KBLI 20, 21",
        ("industri kimia", "kimia", "farmasi", "obat tradisional", "jamu", "pupuk", "petrokimia", "kosmetik"),
        "Kimia dasar/produk antara/akhir dari bahan organik & anorganik, produk farmasi, obat jadi, diagnostik, dan jamu. KBLI 20 & 21.",
        "Produksi (ekstrapolasi indeks produksi × indeks harga − konsumsi antara).",
        "Ekstrapolasi indeks produksi IBS/IMK.",
        "Indeks produksi & IHP kimia/farmasi.",
        "BPS (IBS, IMK, Statistik Harga).",
        "Farmasi cenderung melonjak saat krisis kesehatan; kimia dasar mengikuti harga bahan baku energi.",
    ),
    SubsektorMeta(
        "2.3.9", "C", "Industri Karet, Barang dari Karet, dan Plastik", "KBLI 22",
        ("industri karet", "karet", "plastik", "ban karet", "ban", "daur ulang plastik", "kemasan plastik"),
        "Pembuatan barang karet alam/sintetis (termasuk ban kendaraan) dan produk plastik (kecuali alas kaki karet). KBLI 22.",
        "Produksi (ekstrapolasi indeks produksi × indeks harga − konsumsi antara).",
        "Ekstrapolasi indeks produksi IBS/IMK.",
        "Indeks produksi & IHP karet/plastik.",
        "BPS (IBS, IMK, Statistik Harga).",
        "Kuat keterkaitannya dengan industri otomotif (ban) dan biaya resin petrokimia.",
    ),
    SubsektorMeta(
        "2.3.10", "C", "Industri Barang Galian Bukan Logam", "KBLI 23",
        ("barang galian bukan logam", "keramik", "semen", "gelas", "kaca", "plester", "bata", "beton", "marmer olahan"),
        "Pengolahan mineral bukan logam menjadi gelas/kaca, keramik, tanah liat bakar, semen, plester, dan potongan batu. KBLI 23.",
        "Produksi (ekstrapolasi indeks produksi × indeks harga − konsumsi antara).",
        "Ekstrapolasi indeks produksi IBS/IMK.",
        "Indeks produksi & IHP semen/keramik/gelas.",
        "BPS (IBS, IMK, Statistik Harga).",
        "Bergerak mengikuti siklus pembangunan infrastruktur dan properti.",
    ),
    SubsektorMeta(
        "2.3.11", "C", "Industri Logam Dasar", "KBLI 24",
        ("logam dasar", "besi dan baja", "baja dasar", "peleburan", "pipa baja", "metalurgi", "aluminium dasar", "smelter"),
        "Peleburan dan penyulingan logam besi/non-besi (besi, baja dasar, penggilingan pipa, logam mulia dasar). KBLI 24.",
        "Produksi (ekstrapolasi indeks produksi × indeks harga − konsumsi antara).",
        "Ekstrapolasi indeks produksi IBS/IMK.",
        "Indeks produksi & IHP logam dasar.",
        "BPS (IBS, IMK, Statistik Harga).",
        "Sangat dipengaruhi harga baja/logam global dan kapasitas smelter baru.",
    ),
    SubsektorMeta(
        "2.3.12", "C", "Industri Barang Logam, Komputer, Barang Elektronik, Optik, dan Peralatan Listrik", "KBLI 25, 26, 27",
        ("barang logam", "komputer", "elektronik", "optik", "peralatan listrik", "semikonduktor", "kabel", "baterai"),
        "Produk logam statis/struktur, komponen komputer, elektronik, komunikasi, optik, dan peralatan pembangkit/distribusi listrik. KBLI 25–27.",
        "Produksi (ekstrapolasi indeks produksi × indeks harga − konsumsi antara).",
        "Ekstrapolasi indeks produksi IBS/IMK.",
        "Indeks produksi & IHP barang logam/elektronik.",
        "BPS (IBS, IMK, Statistik Harga).",
        "Cermati deflasi harga produk elektronik dibanding lonjakan volume perakitan.",
    ),
    SubsektorMeta(
        "2.3.13", "C", "Industri Mesin dan Perlengkapan", "KBLI 28",
        ("industri mesin", "mesin dan perlengkapan", "mesin industri", "peralatan mekanik", "turbin", "kompresor"),
        "Pembuatan mesin & peralatan mekanik mandiri untuk industri, sipil, pertanian, maupun rumah tangga. KBLI 28.",
        "Produksi (ekstrapolasi indeks produksi × indeks harga − konsumsi antara).",
        "Ekstrapolasi indeks produksi IBS/IMK.",
        "Indeks produksi & IHP mesin dan perlengkapan.",
        "BPS (IBS, IMK, Statistik Harga).",
        "Sensitif terhadap siklus investasi modal (PMTB) pabrik baru dan impor mesin.",
    ),
    SubsektorMeta(
        "2.3.14", "C", "Industri Alat Angkutan", "KBLI 29, 30",
        ("alat angkutan", "otomotif", "kendaraan bermotor", "mobil", "sepeda motor", "kapal", "kereta api", "pesawat", "suku cadang kendaraan"),
        "Industri kendaraan bermotor (mobil, truk, motor), kapal, lokomotif/gerbong, pesawat, serta suku cadang & aksesoris. KBLI 29 & 30.",
        "Produksi (ekstrapolasi indeks produksi × indeks harga − konsumsi antara).",
        "Ekstrapolasi indeks produksi IBS/IMK.",
        "Indeks produksi kendaraan/suku cadang & IHP alat angkutan.",
        "BPS (IBS, IMK, Statistik Harga).",
        "Motor utama kawasan industri otomotif; penurunan tajam biasanya sejalan perlambatan kredit/ekspor.",
    ),
    SubsektorMeta(
        "2.3.15", "C", "Industri Furnitur", "KBLI 31",
        ("furnitur", "mebel", "mebeler", "perabot"),
        "Pembuatan mebel/perabot dari berbagai bahan kecuali batu, semen, dan keramik. KBLI 31.",
        "Produksi (ekstrapolasi indeks produksi × indeks harga − konsumsi antara).",
        "Ekstrapolasi indeks produksi IBS/IMK.",
        "Indeks produksi & IHP furnitur.",
        "BPS (IBS, IMK, Statistik Harga).",
        "Dipengaruhi permintaan hunian baru dan tren ekspor mebel kayu/rotan.",
    ),
    SubsektorMeta(
        "2.3.16", "C", "Industri Pengolahan Lainnya, Jasa Reparasi, dan Pemasangan Mesin", "KBLI 32, 33",
        ("pengolahan lainnya", "reparasi mesin", "pemasangan mesin", "mainan", "alat musik", "perhiasan", "alat olahraga"),
        "Barang olahan residual (perhiasan, mainan, alat olahraga) serta jasa reparasi/pemasangan mesin & peralatan industri. KBLI 32 & 33.",
        "Produksi (ekstrapolasi indeks produksi × indeks harga − konsumsi antara).",
        "Ekstrapolasi indeks produksi IBS/IMK.",
        "Indeks produksi & IHP pengolahan lainnya.",
        "BPS (IBS, IMK, Statistik Harga).",
        "Karena bersifat residual, perubahan cakupan survei kecil bisa terlihat besar secara persen.",
    ),

    # --- D: PENGADAAN LISTRIK DAN GAS ---
    SubsektorMeta(
        "2.4.1", "D", "Ketenagalistrikan", "KBLI 351",
        ("ketenagalistrikan", "listrik", "pln", "non-pln", "pembangkit listrik", "transmisi listrik"),
        "Pembangkitan, transmisi, dan distribusi tenaga listrik (PLN maupun non-PLN/swasta) termasuk listrik hilang/dipakai sendiri.",
        "Produksi (kuantum listrik × harga produsen/dasar × rasio NTB; perbedaan subsidi PDB vs PDRB).",
        "Revaluasi (kWh terjual/dibangkitkan × harga tahun dasar × rasio NTB).",
        "kWh listrik terjual & dibangkitkan, tarif/subsidi listrik.",
        "PT PLN (Persero), non-PLN, Statistik Energi BPS.",
        "Perhatikan penyesuaian tarif listrik atau perubahan subsidi yang menggeser ADHB tanpa mengubah kWh.",
    ),
    SubsektorMeta(
        "2.4.2", "D", "Pengadaan Gas dan Produksi Es", "KBLI 352–353",
        ("pengadaan gas", "gas kota", "pgn", "produksi es", "uap panas", "pendingin udara"),
        "Pembuatan/distribusi gas alam & buatan via pipa, uap/air panas, udara dingin, serta produksi es untuk makanan maupun non-makanan.",
        "Produksi (kuantum gas/es × harga × rasio NTB).",
        "Revaluasi (kuantum × harga dasar 2010 × rasio NTB).",
        "Volume & harga gas kota PT PGN (jeda 1 triwulan diestimasi).",
        "PT PGN (Persero), laporan keuangan triwulanan.",
        "Jeda pelaporan harga gas 1 triwulan bisa menyebabkan revisi angka sementara (*) ke tetap.",
    ),

    # --- E: PENGADAAN AIR, SAMPAH, LIMBAH & DAUR ULANG ---
    SubsektorMeta(
        "2.5.1", "E", "Pengadaan Air Bersih", "KBLI 36",
        ("pengadaan air", "air bersih", "pdam", "air minum pipa", "penjernihan air"),
        "Pengumpulan, penjernihan, dan distribusi air bersih via pipa untuk rumah tangga dan industri (non-irigasi pertanian).",
        "Produksi (volume air × tarif/unit × rasio NTB).",
        "Revaluasi (volume air × harga dasar 2010 × rasio NTB).",
        "Volume air bersih tersalur, IHK bahan bakar/penerangan/air bersih.",
        "Subdit Statistik Pertambangan & Energi BPS, Survei Tahunan Air Bersih.",
        "Bisa melonjak saat perluasan jaringan PDAM atau krisis sanitasi (mis. pandemi 2020).",
    ),
    SubsektorMeta(
        "2.5.2", "E", "Pengelolaan Sampah, Limbah dan Daur Ulang", "KBLI 37–39",
        ("pengelolaan sampah", "sampah", "limbah", "daur ulang", "remediasi", "pengolahan limbah"),
        "Pengumpulan, pembuangan, pembersihan sampah/limbah padat & cair, daur ulang, dan remediasi lingkungan oleh pemerintah/swasta.",
        "Pendekatan pendapatan (termasuk APBN/APBD untuk pemerintah).",
        "Deflasi/ekstrapolasi indikator biaya & upah.",
        "Realisasi anggaran kebersihan APBN/APBD, data IBS/swasta.",
        "APBN/APBD Kemenkeu, Subdit IBS BPS.",
        "Perubahan pos anggaran kebersihan daerah dapat menciptakan lonjakan sesaat.",
    ),

    # --- F: KONSTRUKSI ---
    SubsektorMeta(
        "2.6.1", "F", "Konstruksi Gedung", "KBLI 41",
        ("konstruksi gedung", "bangunan gedung", "rumah tinggal", "gedung perkantoran", "pabrik baru"),
        "Pembangunan, perbaikan, dan perubahan gedung tempat tinggal maupun non-tempat tinggal.",
        "Ekstrapolasi indeks konstruksi + commodity flow bahan bangunan.",
        "Deflasi memakai IHPB konstruksi.",
        "Indeks konstruksi, IHPB bahan bangunan, konsumsi semen/kayu.",
        "Subdit Statistik Konstruksi, Neraca Barang, Harga Perdagangan Besar BPS, ASI.",
        "Kenaikan harga material (besi, semen) menaikkan IHI lebih cepat daripada volume proyek.",
    ),
    SubsektorMeta(
        "2.6.2", "F", "Konstruksi Bangunan Sipil", "KBLI 42",
        ("bangunan sipil", "jalan", "tol", "jembatan", "bendungan", "waduk", "irigasi", "drainase", "pelabuhan", "bandara", "rel kereta"),
        "Infrastruktur sipil: jalan, tol, jembatan, bendungan, waduk, jaringan irigasi, sanitasi, rel, pelabuhan, dan jaringan listrik/telekomunikasi.",
        "Ekstrapolasi indeks konstruksi + commodity flow (aspal, semen, galian).",
        "Deflasi memakai IHPB konstruksi.",
        "Produksi aspal, semen, impor bahan bangunan, IHPB konstruksi.",
        "Ditjen Migas (SPI/aspal), ASI, BPS (Ekspor-Impor, Konstruksi, IHPB).",
        "Sangat dipengaruhi siklus proyek strategis nasional/APBD; tahun selesai proyek besar sering terlihat melambat.",
    ),
    SubsektorMeta(
        "2.6.3", "F", "Konstruksi Khusus", "KBLI 43",
        ("konstruksi khusus", "instalasi listrik", "instalasi gas", "pengerukan", "finishing bangunan", "sewa alat konstruksi"),
        "Instalasi listrik/air/gas/AC, pengerukan, penyiapan lahan/pembongkaran, finishing interior/eksterior, dan sewa alat konstruksi dengan operator.",
        "Ekstrapolasi indeks konstruksi + commodity flow.",
        "Deflasi memakai IHPB konstruksi.",
        "Indeks konstruksi dan IHPB bahan bangunan.",
        "Subdit Statistik Konstruksi & IHPB BPS.",
        "Sering mengikuti jeda (lag) setelah pekerjaan struktur utama gedung/sipil selesai.",
    ),

    # --- G: PERDAGANGAN BESAR & ECERAN; REPARASI ---
    SubsektorMeta(
        "2.7.1", "G", "Perdagangan Mobil, Sepeda Motor dan Reparasinya", "KBLI 45",
        ("perdagangan mobil", "perdagangan sepeda motor", "reparasi mobil", "reparasi motor", "bengkel", "suku cadang", "dealer kendaraan"),
        "Perdagangan besar/eceran kendaraan bermotor baru/bekas, suku cadang, aksesoris, komisi, serta perawatan & reparasi mobil/motor.",
        "Commodity flow untuk perdagangan; produksi (jumlah kendaraan) untuk reparasi.",
        "Deflasi menggunakan IHK umum (untuk reparasi).",
        "Jumlah kendaraan, rasio marjin, IHK umum.",
        "Subdit Neraca Barang & Jasa, Statistik Transportasi, IHK BPS.",
        "Pola belanja barang tahan lama (mobil/motor) sangat sensitif terhadap suku bunga kredit.",
    ),
    SubsektorMeta(
        "2.7.2", "G", "Perdagangan Besar dan Eceran, Bukan Mobil dan Sepeda Motor", "KBLI 46, 47",
        ("perdagangan besar", "perdagangan eceran", "grosir", "eceran", "ritel", "retail", "toko", "minimarket", "perdagangan komisi"),
        "Tahap distribusi akhir grosir maupun eceran selain kendaraan bermotor, termasuk penyortiran, pengepakan, dan agen komisi. Output = marjin perdagangan.",
        "Commodity flow (rasio marjin × [output domestik + impor] × rasio NTB).",
        "Commodity flow atas dasar harga konstan.",
        "Output domestik penghasil barang, impor barang, rasio marjin perdagangan.",
        "Subdit Neraca Barang & Jasa, Statistik Impor, Survei DNP BPS.",
        "Output tidak sama dengan omzet jual — melainkan marjin (jual − beli − ongkos angkut).",
    ),

    # --- H: TRANSPORTASI DAN PERGUDANGAN ---
    SubsektorMeta(
        "2.8.1", "H", "Angkutan Rel", "KBLI 491–492",
        ("angkutan rel", "kereta api", "kai", "gerbong", "penumpang kereta", "kargo kereta"),
        "Angkutan penumpang/barang via jalan rel antarkota/dalam kota serta layanan makan/tidur di kereta (PT KAI).",
        "Produksi (laporan keuangan PT KAI; indikator km-penumpang & km-ton barang).",
        "Ekstrapolasi indeks jumlah penumpang dan barang.",
        "Jumlah penumpang/barang, IHK jasa angkutan jalan rel.",
        "PT KAI, Subdit Statistik Harga Konsumen BPS.",
        "Lonjakan dapat muncul dari pengoperasian rute baru atau pemulihan mobilitas massal.",
    ),
    SubsektorMeta(
        "2.8.2", "H", "Angkutan Darat", "KBLI 494, 493",
        ("angkutan darat", "bus", "angkot", "taksi", "truk", "angkutan barang darat", "angkutan pipa", "sewa kendaraan"),
        "Angkutan penumpang/barang jalan raya (bermotor/tidak), charter/sewa kendaraan, serta angkutan pipa migas/kimia/air.",
        "Produksi (jumlah armada wajib uji × rata-rata output × rasio NTB).",
        "Ekstrapolasi indeks jumlah kendaraan.",
        "Jumlah kendaraan wajib uji (taksi, angkot, bus, truk), IHK angkutan jalan.",
        "Info Lantas POLRI, Perum PPD/DAMRI, emiten angkutan darat BEI, IHK BPS.",
        "Kenaikan tarif BBM sering memicu lonjakan inflasi implisit (IHI) angkutan darat.",
    ),
    SubsektorMeta(
        "2.8.3", "H", "Angkutan Laut", "KBLI 501",
        ("angkutan laut", "kapal laut", "pelayaran", "pelindo", "pelni", "muat barang laut"),
        "Angkutan penumpang dan barang via kapal laut (kecuali pelayaran internal perusahaan non-transportasi).",
        "Produksi (indikator penumpang & barang × harga rata-rata × rasio NTB).",
        "Ekstrapolasi indeks penumpang & muat barang.",
        "Penumpang naik & barang diangkut, IHK angkutan laut.",
        "PT Pelindo, PT PELNI, PT Djakarta Lloyd, emiten BEI, IHK BPS.",
        "Dipengaruhi arus ekspor-impor kontainer dan tarif freight pelayaran.",
    ),
    SubsektorMeta(
        "2.8.4", "H", "Angkutan Sungai, Danau, dan Penyeberangan", "KBLI 502",
        ("angkutan sungai", "angkutan danau", "penyeberangan", "ferry", "asdp", "kapal sungai"),
        "Angkutan penumpang, barang, dan kendaraan melalui sungai, danau, dan kapal ferry penyeberangan.",
        "Produksi (penumpang, barang, kendaraan × rata-rata output × rasio NTB).",
        "Ekstrapolasi indeks tertimbang penumpang, barang, dan kendaraan.",
        "Data penumpang/barang/kendaraan ASDP, IHK penyeberangan.",
        "Statistik Perhubungan Kemenhub, PT ASDP Indonesia Ferry, IHK BPS.",
        "Musiman tinggi pada arus mudik/libur panjang.",
    ),
    SubsektorMeta(
        "2.8.5", "H", "Angkutan Udara", "KBLI 51",
        ("angkutan udara", "pesawat udara", "penerbangan", "maskapai", "kargo udara", "bandar udara"),
        "Angkutan penumpang dan barang domestik/internasional menggunakan pesawat udara.",
        "Produksi (km-penumpang & ton-km barang × harga rata-rata × rasio NTB).",
        "Ekstrapolasi indeks penumpang & barang udara.",
        "Penumpang & kargo bandara, laporan maskapai, IHK angkutan udara.",
        "PT Angkasa Pura I & II, maskapai nasional, IHK BPS.",
        "Volatilitas tinggi akibat harga tiket/avtur dan pembatasan perjalanan.",
    ),
    SubsektorMeta(
        "2.8.6", "H", "Pergudangan dan Jasa Penunjang Angkutan, Pos dan Kurir", "KBLI 52, 53",
        ("pergudangan", "penunjang angkutan", "pos", "kurir", "ekspedisi", "freight forwarding", "bongkar muat", "parkir", "terminal", "tol"),
        "Jasa bandara/pelabuhan/terminal/parkir, bongkar muat, keagenan, ekspedisi, jalan tol, pergudangan, pos, dan kurir.",
        "Produksi (pendapatan/biaya laporan rugi-laba BUMN & Tbk).",
        "Deflasi menggunakan IHK sarana penunjang transportasi.",
        "Laporan BUMN/BEI, IHK penunjang transpor.",
        "Angkasa Pura, Pelindo, Jasa Marga, BGR, KBN, emiten logistik, IHK BPS.",
        "Pertumbuhan pesat logistik/kurir sering didorong penetrasi e-commerce dan jalan tol baru.",
    ),

    # --- I: AKOMODASI DAN MAKAN MINUM ---
    SubsektorMeta(
        "2.9.1", "I", "Penyediaan Akomodasi", "KBLI 55",
        ("penyediaan akomodasi", "hotel", "penginapan", "motel", "losmen", "asrama", "kost", "kamar hotel"),
        "Penginapan jangka pendek (hotel berbintang/non-bintang, motel, losmen) dan asrama/kos pelajar atau pekerja.",
        "Produksi (malam kamar terjual × rata-rata tarif × rasio NTB).",
        "Revaluasi (malam kamar terjual × tarif tahun dasar 2010).",
        "Tingkat penghunian/malam kamar terjual, tarif Survei Hotel Tahunan.",
        "Subdit Statistik Pariwisata BPS (Survei Hotel Tahunan).",
        "Sangat sensitif pada wisata akhir pekan, event daerah, dan pembatasan perjalanan.",
    ),
    SubsektorMeta(
        "2.9.2", "I", "Penyediaan Makan dan Minum", "KBLI 56",
        ("makan dan minum", "makan minum", "restoran", "kafe", "warung makan", "kuliner", "katering", "take away"),
        "Layanan makan dan minum siap saji konsumsi segera (restoran, self-service, take-away, kafe, warung).",
        "Produksi (penduduk pertengahan tahun × pengeluaran/kapita makan di luar rumah × rasio NTB).",
        "Deflasi memakai IHK kelompok makanan jadi, minuman, dan rokok.",
        "Proyeksi penduduk, Susenas konsumsi luar rumah, IHK makanan jadi.",
        "Proyeksi Penduduk SP2010/SP2020, Susenas, Indikator Ekonomi BPS.",
        "Pertumbuhan sangat dipengaruhi daya beli masyarakat dan tren gaya hidup kuliner.",
    ),

    # --- J: INFORMASI DAN KOMUNIKASI ---
    SubsektorMeta(
        "2.10.1", "J", "Penerbitan", "KBLI 58",
        ("penerbitan", "buku", "surat kabar", "majalah", "tabloid", "piranti lunak", "software publishing"),
        "Penerbitan cetak, elektronik, atau audio (buku, koran, jurnal, peta, piranti lunak/software).",
        "Produksi (IBS & laporan keuangan emiten).",
        "Deflasi memakai IHP percetakan & penerbitan.",
        "IHP percetakan dan penerbitan, pendapatan penerbit.",
        "Subdit IBS & TI BPS, Statistik Harga Produsen BPS.",
        "Pergeseran media cetak ke digital dapat menyebabkan divergensi subkomponen.",
    ),
    SubsektorMeta(
        "2.10.2", "J", "Produksi Gambar Bergerak, Video, Rekaman Suara dan Penerbitan Musik", "KBLI 59",
        ("gambar bergerak", "film", "video", "rekaman suara", "musik", "editing film", "bioskop"),
        "Pembuatan/distribusi film, video, editing/dubbing, pemutaran bioskop, perekaman master suara, dan penerbitan musik.",
        "Produksi.",
        "Deflasi memakai IHK umum/jasa komunikasi.",
        "Data produksi/pendapatan industri kreatif, IHK.",
        "Kemenparekraf (Perfilman/Ekraf), IBS BPS.",
        "Rilis film blockbuster atau pembatasan bioskop dapat memicu ayunan tahunan tajam.",
    ),
    SubsektorMeta(
        "2.10.3", "J", "Penyiaran dan Pemrograman (Radio dan Televisi)", "KBLI 60",
        ("penyiaran", "radio", "televisi", "tv", "pemrograman siaran"),
        "Pembuatan konten siaran dan penyiaran radio, televisi, serta penyiaran data terintegrasi.",
        "Produksi (laporan keuangan emiten media).",
        "Deflasi memakai IHK umum/komunikasi.",
        "Pendapatan iklan/siaran emiten TV & radio, IHK.",
        "Emiten media go public, Subdit TI BPS.",
        "Pergeseran belanja iklan dari TV ke platform digital memperlambat laju segmen ini.",
    ),
    SubsektorMeta(
        "2.10.4", "J", "Telekomunikasi", "KBLI 61",
        ("telekomunikasi", "seluler", "internet", "paket data", "jaringan data", "telkom", "telkomsel", "indosat", "xl"),
        "Penyediaan layanan dan transmisi suara, data, teks, bunyi, dan video (kabel/nirkabel/seluler/satelit).",
        "Produksi (laporan keuangan perusahaan telekomunikasi Tbk).",
        "Deflasi memakai IHK jasa komunikasi.",
        "Pendapatan operator telekomunikasi, IHK jasa komunikasi.",
        "PT Telkom, Telkomsel, Indosat, XL Axiata, Smartfren, Subdit Harga Konsumen BPS.",
        "Sering mencatat IHI < 100 atau laju IHI negatif karena tarif per GB internet cenderung turun sementara trafik meledak.",
    ),
    SubsektorMeta(
        "2.10.5", "J", "Pemrograman, Konsultasi Komputer dan Teknologi Informasi", "KBLI 62, 63",
        ("pemrograman", "konsultasi komputer", "teknologi informasi", "coding", "data center", "pengolahan data", "jasa ti"),
        "Penulisan/modifikasi/pengujian piranti lunak, integrasi sistem, manajemen fasilitas komputer, dan jasa pengolahan data.",
        "Produksi (pendapatan survei & emiten TI).",
        "Deflasi memakai IHK umum/jasa komunikasi.",
        "Pendapatan jasa TI, IHK.",
        "Subdit Statistik Komunikasi & TI BPS, emiten TI.",
        "Akselerasi digitalisasi (mis. kerja jarak jauh 2020) menghasilkan lonjakan pertumbuhan sangat tinggi.",
    ),

    # --- K: JASA KEUANGAN DAN ASURANSI ---
    SubsektorMeta(
        "2.11.1", "K", "Jasa Perantara Keuangan", "KBLI 641",
        ("perantara keuangan", "bank", "perbankan", "bpr", "koperasi simpan pinjam", "ksp", "bmt", "giro", "deposito", "kredit"),
        "Penghimpunan dana & penyaluran kredit oleh Bank Sentral, bank umum/syariah, BPR, KSP, dan BMT (menggunakan metode FISIM SNA 2008).",
        "Produksi (fee eksplisit + FISIM) untuk bank komersial; pengeluaran biaya untuk Bank Indonesia.",
        "Deflasi memakai IHK umum & IHI PDRB tanpa jasa perantara keuangan.",
        "Laporan keuangan perbankan BI, IHK umum.",
        "Bank Indonesia, Subdit Statistik Keuangan & Harga Konsumen BPS.",
        "Perubahan margin suku bunga (FISIM) dapat membuat ADHB melonjak atau terkontraksi tajam.",
    ),
    SubsektorMeta(
        "2.11.2", "K", "Asuransi dan Dana Pensiun", "KBLI 65",
        ("asuransi", "reasuransi", "dana pensiun", "dapen", "premi", "underwriting"),
        "Asuransi jiwa/non-jiwa, reasuransi (konvensional/syariah), Dana Pensiun Pemberi Kerja, dan DPLK.",
        "Produksi (hasil underwriting + investasi + pendapatan lain × rasio NTB).",
        "Deflasi memakai IHK umum.",
        "Laporan keuangan asuransi & dapen, IHK umum.",
        "OJK, Subdit Statistik Keuangan & Harga Konsumen BPS.",
        "Hasil investasi yang fluktuatif akibat pasar modal dapat menimbulkan anomali YoY.",
    ),
    SubsektorMeta(
        "2.11.3", "K", "Jasa Keuangan Lainnya", "KBLI 649, 642",
        ("jasa keuangan lainnya", "pegadaian", "leasing", "pembiayaan konsumen", "multifinance", "modal ventura", "anjak piutang", "kartu kredit"),
        "Sewa guna usaha dengan hak opsi, pegadaian, pembiayaan konsumen, kartu kredit, anjak piutang, dan modal ventura.",
        "Produksi (laporan keuangan lembaga pembiayaan/pegadaian/modal ventura × rasio NTB).",
        "Deflasi memakai IHK umum.",
        "Laporan keuangan lembaga pembiayaan/PT Pegadaian, IHK umum.",
        "OJK, PT Pegadaian, BPS.",
        "Sangat sensitif terhadap tren gadai masyarakat & restrukturisasi kredit.",
    ),
    SubsektorMeta(
        "2.11.4", "K", "Jasa Penunjang Keuangan", "KBLI 66",
        ("penunjang keuangan", "bursa efek", "manajer investasi", "kliring", "kpei", "ksei", "wali amanat", "money changer", "broker asuransi"),
        "Administrasi bursa efek, manajer investasi, kliring/penjaminan, kustodian, wali amanat, money changer, dan broker asuransi.",
        "Produksi (laporan keuangan BEI/KPEI/KSEI/perusahaan efek × rasio NTB).",
        "Deflasi memakai IHK umum.",
        "Laporan keuangan PT BEI, KPEI, KSEI, IHK umum.",
        "PT BEI, KPEI, KSEI, OJK, BPS.",
        "Cenderung berfluktuasi mengikuti volume transaksi pasar modal dan kurs valas.",
    ),

    # --- L: REAL ESTAT ---
    SubsektorMeta(
        "2.12.1", "L", "Persewaan Bangunan Tempat Tinggal", "KBLI 681",
        ("tempat tinggal", "sewa rumah", "kontrak rumah", "imputasi sewa", "hunian", "pemeliharaan rumah"),
        "Pengeluaran sewa rumah, kontrak, sewa beli rumah dinas, perkiraan/imputasi sewa rumah milik sendiri, dan pemeliharaan hunian.",
        "Produksi (pengeluaran sewa/kapita × jumlah penduduk pertengahan tahun × rasio NTB).",
        "Ekstrapolasi indeks luas bangunan.",
        "Imputasi sewa Susenas, penduduk pertengahan tahun, indeks luas bangunan.",
        "Susenas, Sensus Penduduk, SKSPJ BPS.",
        "Cenderung stabil; perubahan tajam menandakan lonjakan pembangunan perumahan baru.",
    ),
    SubsektorMeta(
        "2.12.2", "L", "Persewaan Bangunan Bukan Tempat Tinggal dan Jasa Real Estat", "KBLI 682",
        ("bukan tempat tinggal", "real estat komersial", "agen properti", "sewa kantor", "sewa gedung", "perantara properti", "real estat"),
        "Persewaan gedung komersial/ruko/kantor/gudang serta agen/perantara jual-beli properti.",
        "Produksi (luas bangunan disewakan × tarif sewa/m² × rasio NTB).",
        "Ekstrapolasi indeks luas bangunan.",
        "Luas disewakan, tarif sewa/m², SKSPJ.",
        "Riset asosiasi properti, SKSPJ BPS.",
        "Tingkat okupansi kantor/kawasan industri sangat menentukan fluktuasinya.",
    ),

    # --- M,N: JASA PERUSAHAAN ---
    SubsektorMeta(
        "2.13.1", "M,N", "Jasa Profesional, Ilmiah dan Teknis (Kategori M)", "KBLI 69–75",
        ("jasa hukum", "pengacara", "notaris", "akuntansi", "pembukuan", "audit", "pajak", "arsitek", "teknik sipil", "periklanan", "konsultan", "penelitian"),
        "Jasa hukum, akuntansi/pajak, arsitektur & teknik sipil, litbang, periklanan, riset pasar, dan konsultasi profesional.",
        "Produksi (jumlah tenaga kerja × rata-rata output per pekerja × rasio NTB).",
        "Revaluasi (dan dukungan IHK umum).",
        "Jumlah tenaga kerja profesional & rata-rata output/pekerja.",
        "Direktorat Statistik Kependudukan & Ketenagakerjaan BPS, Harga Konsumen BPS.",
        "Mengikuti kebutuhan proyek korporasi & belanja iklan perusahaan.",
    ),
    SubsektorMeta(
        "2.13.2", "M,N", "Jasa Persewaan Tanpa Operator dan Penunjang Usaha (Kategori N)", "KBLI 77–82",
        ("sewa tanpa operator", "penyaluran tenaga kerja", "outsourcing", "agen perjalanan", "travel", "tur", "keamanan", "satpam gedung", "kebersihan gedung", "cleaning service"),
        "Sewa mesin/alat tanpa operator, ketenagakerjaan, travel/agen perjalanan, jasa keamanan, kebersihan gedung, dan penunjang kantor.",
        "Produksi (jumlah tenaga kerja × rata-rata output per pekerja × rasio NTB).",
        "Revaluasi (dan dukungan IHK umum).",
        "Tenaga kerja jasa penunjang usaha & rata-rata output.",
        "Direktorat Statistik Kependudukan & Ketenagakerjaan BPS, IHK BPS.",
        "Subkomponen travel & outsourcing sangat terpukul saat pembatasan aktivitas dan cepat rebound setelahnya.",
    ),

    # --- O: ADMINISTRASI PEMERINTAHAN ---
    SubsektorMeta(
        "2.14.1", "O", "Administrasi Pemerintahan, Pertahanan, dan Jaminan Sosial Wajib", "KBLI 84",
        ("administrasi pemerintahan", "belanja pegawai", "pertahanan", "keamanan negara", "jaminan sosial wajib", "imigrasi", "pajak", "legislatif", "pns"),
        "Penyelenggaraan pemerintahan umum, legislatif, perpajakan, pertahanan/keamanan, imigrasi, dan jaminan sosial wajib (tidak termasuk pengajaran/RS).",
        "Pendekatan biaya (belanja pegawai + penyusutan).",
        "Ekstrapolasi indeks tertimbang jumlah PNS menurut golongan kepangkatan.",
        "Realisasi belanja pegawai APBN/APBD, jumlah PNS per golongan.",
        "Realisasi APBN Kemenkeu, APBD Daerah, Statistik Keuangan Pemda (K1–K3), BKN.",
        "Pertumbuhan riil bisa negatif saat pensiun massal/moratorium ASN atau refocusing anggaran.",
    ),

    # --- P: JASA PENDIDIKAN ---
    SubsektorMeta(
        "2.15.1", "P", "Jasa Pendidikan Pemerintah", "KBLI 85 (Gov)",
        ("pendidikan pemerintah", "sekolah negeri", "ptn", "bos", "anggaran pendidikan"),
        "Layanan pendidikan formal negeri semua jenjang yang didanai APBN/APBD.",
        "Pendekatan pengeluaran (realisasi APBN/APBD fungsi pendidikan).",
        "Deflasi menggunakan IHK kelompok pendidikan/umum.",
        "Realisasi APBN/APBD pendidikan, IHK pendidikan.",
        "Realisasi APBN/APBD, Kemendikbud, Kemenag, IHK BPS.",
        "Sering melambat atau naik sejalan siklus pencairan belanja pendidikan/tunjangan guru.",
    ),
    SubsektorMeta(
        "2.15.2", "P", "Jasa Pendidikan Swasta", "KBLI 85 (Priv)",
        ("pendidikan swasta", "sekolah swasta", "pts", "kursus", "bimbel", "paud swasta", "pendidikan"),
        "Pendidikan swasta formal maupun non-formal (yayasan, kursus, pelatihan, PAUD, perguruan tinggi swasta).",
        "Pendekatan produksi (jumlah siswa/output × biaya/rata-rata output).",
        "Revaluasi (indikator jumlah siswa × biaya tahun dasar).",
        "Jumlah siswa/mahasiswa, biaya pendidikan swasta, survei DNP/DNPeng.",
        "Kemendikbud, Kemenag, Survei Khusus DNP/DNPeng BPS.",
        "Perubahan jumlah siswa atau transisi belajar daring memengaruhi tren YoY.",
    ),

    # --- Q: JASA KESEHATAN & KEGIATAN SOSIAL ---
    SubsektorMeta(
        "2.16.1", "Q", "Jasa Kesehatan Pemerintah", "KBLI 86–88 (Gov)",
        ("kesehatan pemerintah", "rsud", "puskesmas", "anggaran kesehatan", "vaksinasi pemerintah"),
        "Fasilitas kesehatan dan kegiatan sosial milik pemerintah (RSUD, puskesmas, balai kesehatan).",
        "Pendekatan pengeluaran (APBN/APBD kesehatan).",
        "Deflasi menggunakan IHK kelompok kesehatan/umum.",
        "Realisasi APBN/APBD kesehatan, IHK kesehatan.",
        "Realisasi APBN/APBD, Kemenkes, IHK BPS.",
        "Realisasi anggaran pandemi/alkes sering menciptakan lonjakan atau normalisasi tahun berikutnya.",
    ),
    SubsektorMeta(
        "2.16.2", "Q", "Jasa Kesehatan Swasta dan Kegiatan Sosial", "KBLI 86–88 (Priv)",
        ("kesehatan swasta", "rumah sakit", "klinik", "praktik dokter", "evakuasi medis", "kesehatan tradisional", "kesehatan hewan", "kegiatan sosial", "panti"),
        "RS swasta, klinik, praktik dokter, paramedis, evakuasi medis, kesehatan tradisional/hewan, dan kegiatan sosial swasta.",
        "Pendekatan produksi (kunjungan/output × tarif × rasio NTB).",
        "Revaluasi.",
        "Data pasien/layanan kesehatan, Susenas, survei khusus DNP.",
        "Kemenkes, Susenas, Survei Khusus DNP/DNPeng BPS.",
        "Bandingkan angka narasi dengan tabel jika mengimpor laporan PDF BPS (sering ada salah ketik kecil pada naskah).",
    ),

    # --- R,S,T,U: JASA LAINNYA ---
    SubsektorMeta(
        "2.17.1", "R,S,T,U", "Kesenian, Hiburan dan Rekreasi (Kategori R)", "KBLI 90–93",
        ("kesenian", "hiburan", "rekreasi", "wisata hiburan", "olahraga", "museum", "perpustakaan", "konser", "taman hiburan"),
        "Hiburan, seni, kreativitas, perpustakaan, arsip, museum, kebudayaan, olahraga, dan rekreasi.",
        "Produksi (pajak tontonan, jumlah usaha/tenaga kerja × rata-rata output × rasio NTB).",
        "Deflasi/ekstrapolasi memakai IHK rekreasi & olahraga atau indeks produksi.",
        "Pajak tontonan pemda, tenaga kerja hiburan, IHK rekreasi & olahraga.",
        "Kemenparekraf, PPPI, Ketenagakerjaan/Susenas/SE, IHK BPS.",
        "Rebound kuat pasca pembatasan keramaian (mis. 2022–2023).",
    ),
    SubsektorMeta(
        "2.17.2", "R,S,T,U", "Kegiatan Jasa Lainnya & Reparasi Barang Pribadi (Kategori S)", "KBLI 94–96",
        ("reparasi komputer", "reparasi barang pribadi", "salon", "laundry", "pangkas rambut", "keanggotaan organisasi", "jasa perorangan"),
        "Keanggotaan organisasi, reparasi komputer & barang rumah tangga/pribadi, serta jasa perorangan (salon, laundry, dll.).",
        "Produksi (tenaga kerja × rata-rata output/pekerja × rasio NTB).",
        "Deflasi memakai IHK umum.",
        "Jumlah tenaga kerja kategori S, IHK umum.",
        "Sensus Ekonomi, Demografi, Susenas, IHK BPS.",
        "Sensitif terhadap pergerakan konsumsi jasa personal rumah tangga.",
    ),
    SubsektorMeta(
        "2.17.3", "R,S,T,U", "Jasa Perorangan yang Melayani Rumah Tangga (Kategori T)", "KBLI 97–98",
        ("pekerja domestik", "pembantu rumah tangga", "prt", "asisten rumah tangga", "supir pribadi", "tukang kebun", "produksi rumah tangga sendiri", "sktir"),
        "Jasa pekerja domestik (PRT, satpam, tukang kebun, supir) dan barang/jasa yang diproduksi rumah tangga untuk dipakai sendiri.",
        "Pengeluaran/kapita × penduduk (jasa domestik, NTB = output); SKTIR & sumur/pompa (produksi sendiri).",
        "Deflasi memakai IHK umum.",
        "Pengeluaran jasa pekerja domestik per kapita, jumlah penduduk, SKTIR, IHK umum.",
        "Susenas, Sensus Penduduk, SKTIR, Statistik Air Bersih, IHK umum.",
        "Catatan khusus: NTB pekerja domestik sama dengan output karena konsumsi antaranya dicatat di rumah tangga majikan.",
    ),
    SubsektorMeta(
        "2.17.4", "R,S,T,U", "Kegiatan Badan Internasional dan Ekstra Internasional Lainnya (Kategori U)", "KBLI 99",
        ("badan internasional", "ekstra internasional", "pbb", "imf", "world bank", "who", "oecd", "opec"),
        "Operasional badan internasional/regional seperti PBB, IMF, World Bank, WHO, OECD, OPEC.",
        "Pendekatan biaya dari laporan keuangan kantor perwakilan di Indonesia.",
        "Deflasi memakai IHK umum.",
        "Laporan keuangan badan internasional & IHK umum.",
        "Laporan keuangan badan internasional, Statistik Harga Konsumen BPS.",
        "Biasanya bernilai nol atau sangat kecil di tingkat kabupaten/kota.",
    ),
)

SEKTOR_BY_KODE: dict[str, SektorMeta] = {s.kode: s for s in SEKTOR_MASTER}
SUBSEKTOR_BY_KODE: dict[str, SubsektorMeta] = {s.kode_sub: s for s in SUBSEKTOR_MASTER}
SUBSEKTORS_BY_SEKTOR: dict[str, list[SubsektorMeta]] = {s.kode: [] for s in SEKTOR_MASTER}
for _sub in SUBSEKTOR_MASTER:
    SUBSEKTORS_BY_SEKTOR[_sub.kode_sektor].append(_sub)

KODE_ALIAS: dict[str, str] = {
    "M-N": "M,N",
    "MN": "M,N",
    "M/N": "M,N",
    "M, N": "M,N",
    "M DAN N": "M,N",
    "R-U": "R,S,T,U",
    "RSTU": "R,S,T,U",
    "R,U": "R,S,T,U",
    "R-S-T-U": "R,S,T,U",
    "R, S, T, U": "R,S,T,U",
    "R,S,T, U": "R,S,T,U",
}

KELOMPOK_URUTAN: tuple[str, ...] = ("Primer", "Sekunder", "Tersier / Jasa", "Belum Terpetakan")

# Urutkan kandidat keyword dari yang paling panjang/spesifik agar tidak salah tangkap
_SUB_KEYWORD_INDEX: list[tuple[str, SubsektorMeta]] = sorted(
    [(kw.lower(), sub) for sub in SUBSEKTOR_MASTER for kw in sub.keywords],
    key=lambda pair: len(pair[0]),
    reverse=True,
)
_SEK_KEYWORD_INDEX: list[tuple[str, SektorMeta]] = sorted(
    [(kw.lower(), sek) for sek in SEKTOR_MASTER for kw in sek.keywords],
    key=lambda pair: len(pair[0]),
    reverse=True,
)


def normalisasi_kode_sektor(kode_raw: Any) -> str:
    """Normalisasi string kode sektor KBLI 2009 (mis. 'M-N' -> 'M,N', 'rstu' -> 'R,S,T,U')."""
    if kode_raw is None:
        return ""
    s = str(kode_raw).strip().upper()
    if s in {"", "-", "—", "NAN", "NONE"}:
        return ""
    s_clean = re.sub(r"\s+", " ", s)
    if s_clean in KODE_ALIAS:
        return KODE_ALIAS[s_clean]
    compact = s_clean.replace(" ", "")
    if compact in KODE_ALIAS:
        return KODE_ALIAS[compact]
    return compact if compact in SEKTOR_BY_KODE else s_clean


def klasifikasi_dua_level(kode_raw: Any, nama_raw: str) -> dict[str, Any]:
    """
    Petakan kode dan/atau nama subsektor mentah ke hierarki 2 level:
    Sektor (A s.d. R,S,T,U) + Subsektor (kode 2.x.x KBLI 2009 bila cocok).
    Urutan pencocokan:
    1. Kode subsektor eksplisit (mis. '2.3.2')
    2. Keyword subsektor paling spesifik (diutamakan agar subsektor tetap akurat)
    3. Kode sektor eksplisit atau awalan nama (mis. 'C. Industri Pengolahan')
    4. Keyword sektor umum
    """
    kode_str = "" if kode_raw is None else str(kode_raw).strip()
    kode_sek_norm = normalisasi_kode_sektor(kode_str)
    nama_low = re.sub(r"\s+", " ", str(nama_raw).strip().lower())

    # 1. Kode subsektor eksplisit (2.x.x)
    if kode_str in SUBSEKTOR_BY_KODE:
        sub = SUBSEKTOR_BY_KODE[kode_str]
        sek = SEKTOR_BY_KODE[sub.kode_sektor]
        return {
            "kode_sektor": sek.kode,
            "nama_sektor": sek.nama,
            "kelompok_makro": sek.kelompok,
            "kode_sub": sub.kode_sub,
            "nama_sub_std": sub.nama,
            "match_level": "subsektor_kode",
            "matched_keyword": kode_str,
        }

    # Cek awalan kode subsektor pada nama, mis. "2.3.2 Industri Makanan"
    sub_prefix = re.match(r"^(2\.\d+(?:\.\d+){1,2})\s*[\-.:]?\s+", nama_low)
    if sub_prefix and sub_prefix.group(1) in SUBSEKTOR_BY_KODE:
        sub = SUBSEKTOR_BY_KODE[sub_prefix.group(1)]
        sek = SEKTOR_BY_KODE[sub.kode_sektor]
        return {
            "kode_sektor": sek.kode,
            "nama_sektor": sek.nama,
            "kelompok_makro": sek.kelompok,
            "kode_sub": sub.kode_sub,
            "nama_sub_std": sub.nama,
            "match_level": "subsektor_kode",
            "matched_keyword": sub.kode_sub,
        }

    # Apakah nama persis nama sektor induk? Jika iya, jangan paksa masuk 1 subsektor!
    for sek in SEKTOR_MASTER:
        nama_sek_low = sek.nama.lower()
        nama_clean_no_en = nama_low.split("/")[0].strip().rstrip(";")
        nama_sek_no_en = nama_sek_low.split("/")[0].strip().rstrip(";")
        if nama_clean_no_en == nama_sek_no_en or (
            kode_sek_norm == sek.kode and nama_sek_no_en[:18] in nama_clean_no_en
        ):
            return {
                "kode_sektor": sek.kode,
                "nama_sektor": sek.nama,
                "kelompok_makro": sek.kelompok,
                "kode_sub": f"{sek.kode}.0",
                "nama_sub_std": sek.nama,
                "match_level": "sektor_agregat",
                "matched_keyword": sek.kode,
            }

    # 2. Keyword subsektor (prioritas dalam sektor jika kode_sek_norm valid)
    if kode_sek_norm in SEKTOR_BY_KODE:
        for kw, sub in _SUB_KEYWORD_INDEX:
            if sub.kode_sektor == kode_sek_norm and re.search(rf"(?<!\w){re.escape(kw)}(?!\w)", nama_low):
                sek = SEKTOR_BY_KODE[sub.kode_sektor]
                return {
                    "kode_sektor": sek.kode,
                    "nama_sektor": sek.nama,
                    "kelompok_makro": sek.kelompok,
                    "kode_sub": sub.kode_sub,
                    "nama_sub_std": sub.nama,
                    "match_level": "subsektor_keyword",
                    "matched_keyword": kw,
                }
        # fallback ke sektor yang dinyatakan kodenya
        sek = SEKTOR_BY_KODE[kode_sek_norm]
        return {
            "kode_sektor": sek.kode,
            "nama_sektor": sek.nama,
            "kelompok_makro": sek.kelompok,
            "kode_sub": f"{sek.kode}.X",
            "nama_sub_std": str(nama_raw).strip(),
            "match_level": "sektor_kode",
            "matched_keyword": sek.kode,
        }

    # Tanpa kode sektor: cari keyword subsektor lintas semua sektor
    for kw, sub in _SUB_KEYWORD_INDEX:
        if re.search(rf"(?<!\w){re.escape(kw)}(?!\w)", nama_low):
            sek = SEKTOR_BY_KODE[sub.kode_sektor]
            return {
                "kode_sektor": sek.kode,
                "nama_sektor": sek.nama,
                "kelompok_makro": sek.kelompok,
                "kode_sub": sub.kode_sub,
                "nama_sub_std": sub.nama,
                "match_level": "subsektor_keyword",
                "matched_keyword": kw,
            }

    # 3. Awalan kode sektor pada nama (mis. "C. Industri ..." atau "M,N Jasa ...")
    prefix_match = re.match(r"^([a-u](?:\s*[-,/]\s*[a-u])*)\s*[.\-:]\s+", nama_low)
    if prefix_match:
        cand = normalisasi_kode_sektor(prefix_match.group(1))
        if cand in SEKTOR_BY_KODE:
            sek = SEKTOR_BY_KODE[cand]
            return {
                "kode_sektor": sek.kode,
                "nama_sektor": sek.nama,
                "kelompok_makro": sek.kelompok,
                "kode_sub": f"{sek.kode}.X",
                "nama_sub_std": str(nama_raw).strip(),
                "match_level": "sektor_kode",
                "matched_keyword": sek.kode,
            }

    # 4. Keyword sektor umum
    for kw, sek in _SEK_KEYWORD_INDEX:
        if re.search(rf"(?<!\w){re.escape(kw)}(?!\w)", nama_low):
            return {
                "kode_sektor": sek.kode,
                "nama_sektor": sek.nama,
                "kelompok_makro": sek.kelompok,
                "kode_sub": f"{sek.kode}.X",
                "nama_sub_std": str(nama_raw).strip(),
                "match_level": "sektor_keyword",
                "matched_keyword": kw,
            }

    # Tidak terpetakan
    fallback_kode = kode_sek_norm if kode_sek_norm else "—"
    return {
        "kode_sektor": fallback_kode,
        "nama_sektor": f"Lainnya / Belum Terpetakan ({fallback_kode})",
        "kelompok_makro": "Belum Terpetakan",
        "kode_sub": "—",
        "nama_sub_std": str(nama_raw).strip(),
        "match_level": "unmapped",
        "matched_keyword": "",
    }


def ambil_info_metodologi(kode_sektor: str, kode_sub: str = "") -> dict[str, str]:
    """Ambil metadata ruang lingkup & metodologi BPS untuk level subsektor atau sektor."""
    if kode_sub and kode_sub in SUBSEKTOR_BY_KODE:
        sub = SUBSEKTOR_BY_KODE[kode_sub]
        return {
            "ruang_lingkup": sub.ruang_lingkup,
            "kbli_codes": sub.kbli_codes,
            "pendekatan": sub.pendekatan,
            "metode_adhk": sub.metode_adhk,
            "indikator": sub.indikator,
            "sumber_data": sub.sumber_data,
            "tips_anomali": sub.tips_anomali,
            "keywords": ", ".join(sub.keywords),
        }
    if kode_sektor in SEKTOR_BY_KODE:
        sek = SEKTOR_BY_KODE[kode_sektor]
        return {
            "ruang_lingkup": sek.ruang_lingkup,
            "kbli_codes": f"Kategori {sek.kode} (KBLI 2009)",
            "pendekatan": sek.pendekatan,
            "metode_adhk": sek.metode_adhk,
            "indikator": "Kombinasi indikator seluruh subsektor di bawah kategori ini.",
            "sumber_data": sek.sumber_data,
            "tips_anomali": "Cek pergerakan tiap subsektor agar lonjakan/kontraksi saling meniadakan (offset) tetap terdeteksi.",
            "keywords": ", ".join(sek.keywords),
        }
    return {
        "ruang_lingkup": "Belum dipetakan ke kategori KBLI 2009 standar.",
        "kbli_codes": "—",
        "pendekatan": "Pastikan kata kunci/kode kategori sesuai agar metode BPS tampil otomatis.",
        "metode_adhk": "—",
        "indikator": "—",
        "sumber_data": "Input pengguna.",
        "tips_anomali": "Periksa apakah baris ini seharusnya masuk salah satu sektor A–R,S,T,U.",
        "keywords": "—",
    }
