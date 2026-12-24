"""
Modul Export Laporan Excel Multi-Sheet (openpyxl) Bergaya Lampiran Publikasi BPS.

Mendukung:
- 7 Tabel Lampiran resmi BPS (format melebar: Kategori, Lapangan Usaha, Tahun-tahun, + baris Total PDRB):
  1. Tabel 1 — PDRB Atas Dasar Harga Berlaku (ADHB)
  2. Tabel 2 — PDRB Atas Dasar Harga Konstan (ADHK)
  3. Tabel 3 — Distribusi Persentase PDRB ADHB (%)
  4. Tabel 4 — Laju Pertumbuhan PDRB ADHK (%)
  5. Tabel 5 — Indeks Perkembangan PDRB ADHK
  6. Tabel 6 — Indeks Harga Implisit PDRB (IHI)
  7. Tabel 7 — Laju Pertumbuhan Indeks Harga Implisit (%)
- Lembar tambahan opsional: Per_Subsektor, Ringkasan_Makro, Kelompok_Makro, Anomali, Clean_PDRB, Raw_PDRB, Audit_Disaring.
- Pemilihan tabel & pemilihan tahun secara fleksibel.
"""

from __future__ import annotations

import io
from typing import Any

import pandas as pd

try:
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter

    HAS_OPENPYXL = True
except ImportError:
    HAS_OPENPYXL = False

from utils.pdrb_engine import faktor_konversi

KBLI_ORDER: list[str] = [
    "A", "B", "C", "D", "E", "F", "G", "H", "I",
    "J", "K", "L", "M,N", "O", "P", "Q", "R,S,T,U",
]

# Daftar 7 tabel Lampiran BPS + 3 opsi lembar tambahan
LAMPIRAN_BPS_SPECS: list[dict[str, str]] = [
    {
        "id": "tabel_1_adhb",
        "sheet": "Tabel_1_ADHB",
        "label": "Tabel 1 · PDRB Atas Dasar Harga Berlaku (ADHB)",
        "judul_tpl": "Tabel 1. Produk Domestik Regional Bruto {wilayah} Atas Dasar Harga Berlaku Menurut Lapangan Usaha ({satuan}), {rentang}",
        "kind": "currency",
    },
    {
        "id": "tabel_2_adhk",
        "sheet": "Tabel_2_ADHK",
        "label": "Tabel 2 · PDRB Atas Dasar Harga Konstan (ADHK)",
        "judul_tpl": "Tabel 2. Produk Domestik Regional Bruto {wilayah} Atas Dasar Harga Konstan {tahun_dasar} Menurut Lapangan Usaha ({satuan}), {rentang}",
        "kind": "currency",
    },
    {
        "id": "tabel_3_distribusi",
        "sheet": "Tabel_3_Distribusi",
        "label": "Tabel 3 · Distribusi Persentase PDRB ADHB (%)",
        "judul_tpl": "Tabel 3. Distribusi Persentase Produk Domestik Regional Bruto {wilayah} Atas Dasar Harga Berlaku Menurut Lapangan Usaha (Persen), {rentang}",
        "kind": "percent",
    },
    {
        "id": "tabel_4_laju_adhk",
        "sheet": "Tabel_4_Laju_ADHK",
        "label": "Tabel 4 · Laju Pertumbuhan PDRB ADHK (%)",
        "judul_tpl": "Tabel 4. Laju Pertumbuhan Produk Domestik Regional Bruto {wilayah} Atas Dasar Harga Konstan {tahun_dasar} Menurut Lapangan Usaha (Persen), {rentang}",
        "kind": "percent",
    },
    {
        "id": "tabel_5_indeks_perkembangan",
        "sheet": "Tabel_5_Indeks_Perkembangan",
        "label": "Tabel 5 · Indeks Perkembangan PDRB ADHK",
        "judul_tpl": "Tabel 5. Indeks Perkembangan Produk Domestik Regional Bruto {wilayah} Atas Dasar Harga Konstan {tahun_dasar} Menurut Lapangan Usaha (Basis {tahun_awal}=100), {rentang}",
        "kind": "index2",
    },
    {
        "id": "tabel_6_ihi",
        "sheet": "Tabel_6_Indeks_Implisit",
        "label": "Tabel 6 · Indeks Harga Implisit PDRB",
        "judul_tpl": "Tabel 6. Indeks Harga Implisit Produk Domestik Regional Bruto {wilayah} Menurut Lapangan Usaha, {rentang}",
        "kind": "index1",
    },
    {
        "id": "tabel_7_laju_ihi",
        "sheet": "Tabel_7_Laju_Implisit",
        "label": "Tabel 7 · Laju Pertumbuhan Indeks Harga Implisit (%)",
        "judul_tpl": "Tabel 7. Laju Pertumbuhan Indeks Harga Implisit Produk Domestik Regional Bruto {wilayah} Menurut Lapangan Usaha (Persen), {rentang}",
        "kind": "percent",
    },
]

EXTRA_SHEET_SPECS: list[dict[str, str]] = [
    {"id": "extra_ringkasan_makro", "sheet": "Ringkasan_Makro", "label": "Tambahan · Ringkasan Makro & Per Kapita"},
    {"id": "extra_per_sektor", "sheet": "Per_Sektor", "label": "Tambahan · Data Panjang per Sektor"},
    {"id": "extra_per_subsektor", "sheet": "Per_Subsektor", "label": "Tambahan · Rincian per Subsektor"},
    {"id": "extra_audit_anomali", "sheet": "Audit_dan_Anomali", "label": "Tambahan · Audit Pipeline & Anomali"},
]

ALL_EXPORT_OPTIONS: list[dict[str, str]] = LAMPIRAN_BPS_SPECS + EXTRA_SHEET_SPECS
DEFAULT_LAMPIRAN_IDS: list[str] = [s["id"] for s in LAMPIRAN_BPS_SPECS]


def _safe_excel_val(val: Any) -> Any:
    """Cegah Excel/CSV formula injection pada teks yang diawali karakter formula (=, +, -, @)."""
    if isinstance(val, str) and val and val[0] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + val
    return val


def _header_tahun_bps(tahun: int, status_map: dict[int, str]) -> str:
    """Format header tahun ala BPS: 2024* (Sementara), 2025** (Sangat Sementara)."""
    st = str(status_map.get(tahun, "") or "").lower()
    if "sangat" in st:
        return f"{tahun}**"
    if "sementara" in st:
        return f"{tahun}*"
    return str(tahun)


def _bangun_status_map(total_df: pd.DataFrame) -> dict[int, str]:
    status_map: dict[int, str] = {}
    if total_df is None or total_df.empty or "status_angka" not in total_df.columns:
        return status_map
    for _, r in total_df.iterrows():
        status_map[int(r["tahun"])] = str(r.get("status_angka", "") or "")
    return status_map


def bangun_tabel_lampiran_bps(
    tabel_id: str,
    *,
    sektor_df: pd.DataFrame,
    total_df: pd.DataFrame,
    satuan_input: str,
    satuan_tampilan: str,
    tahun_list: list[int] | None = None,
    desimal: int = 2,
) -> tuple[pd.DataFrame, list[str]]:
    """
    Bangun DataFrame format melebar ala Lampiran PDF BPS untuk salah satu dari 7 tabel.
    Mengembalikan (df_wide, daftar_header_tahun).
    Kolom: ['Kategori', 'Lapangan Usaha', '<tahun1>', '<tahun2>', ...]
    Baris terakhir: Kategori='', Lapangan Usaha='Produk Domestik Regional Bruto'
    """
    if sektor_df.empty or total_df.empty:
        return pd.DataFrame(columns=["Kategori", "Lapangan Usaha"]), []

    semua_tahun = sorted(int(t) for t in total_df["tahun"].unique().tolist())
    tahun_pilih = sorted(int(t) for t in (tahun_list or semua_tahun) if int(t) in semua_tahun)
    if not tahun_pilih:
        tahun_pilih = semua_tahun

    status_map = _bangun_status_map(total_df)
    tahun_headers = [_header_tahun_bps(t, status_map) for t in tahun_pilih]
    faktor = faktor_konversi(satuan_input, satuan_tampilan)

    sek_sub = sektor_df[sektor_df["tahun"].isin(tahun_pilih)].copy()
    tot_sub = total_df[total_df["tahun"].isin(tahun_pilih)].copy().sort_values("tahun")

    # Urutkan kategori sesuai urutan resmi KBLI A..R,S,T,U
    order_map = {k: i for i, k in enumerate(KBLI_ORDER)}
    kat_df = (
        sek_sub[["kode_sektor", "nama_sektor"]]
        .drop_duplicates(subset=["kode_sektor"])
        .assign(_ord=lambda d: d["kode_sektor"].map(lambda k: order_map.get(k, 999)))
        .sort_values(["_ord", "kode_sektor"])
    )

    tahun_basis = tahun_pilih[0]

    # Pre-index untuk akses cepat
    sek_lookup: dict[tuple[str, int], Any] = {}
    for _, r in sek_sub.iterrows():
        sek_lookup[(str(r["kode_sektor"]), int(r["tahun"]))] = r

    tot_lookup: dict[int, Any] = {int(r["tahun"]): r for _, r in tot_sub.iterrows()}

    rows: list[dict[str, Any]] = []
    for _, kr in kat_df.iterrows():
        kode = str(kr["kode_sektor"])
        nama = str(kr["nama_sektor"])
        row_out: dict[str, Any] = {"Kategori": kode, "Lapangan Usaha": nama}

        # Nilai basis ADHK untuk Tabel 5
        basis_rec = sek_lookup.get((kode, tahun_basis))
        adhk_basis = float(basis_rec["adhk"]) if (basis_rec is not None and pd.notna(basis_rec.get("adhk"))) else None

        for t, hdr in zip(tahun_pilih, tahun_headers):
            rec = sek_lookup.get((kode, t))
            val: float | None = None
            if rec is not None:
                if tabel_id == "tabel_1_adhb":
                    v = rec.get("adhb")
                    val = round(float(v) * faktor, desimal) if pd.notna(v) else None
                elif tabel_id == "tabel_2_adhk":
                    v = rec.get("adhk")
                    val = round(float(v) * faktor, desimal) if pd.notna(v) else None
                elif tabel_id == "tabel_3_distribusi":
                    v = rec.get("pangsa_adhb_pct")
                    val = round(float(v), 2) if pd.notna(v) else None
                elif tabel_id == "tabel_4_laju_adhk":
                    v = rec.get("yoy_adhk_pct")
                    val = round(float(v), 2) if pd.notna(v) else None
                elif tabel_id == "tabel_5_indeks_perkembangan":
                    v = rec.get("adhk")
                    if pd.notna(v) and adhk_basis and adhk_basis != 0:
                        val = round((float(v) / adhk_basis) * 100.0, 2)
                elif tabel_id == "tabel_6_ihi":
                    v = rec.get("ihi")
                    val = round(float(v), 1) if pd.notna(v) else None
                elif tabel_id == "tabel_7_laju_ihi":
                    v = rec.get("laju_ihi_pct")
                    val = round(float(v), 2) if pd.notna(v) else None
            row_out[hdr] = val
        rows.append(row_out)

    # Baris total PDRB di bagian bawah
    tot_row: dict[str, Any] = {"Kategori": "", "Lapangan Usaha": "Produk Domestik Regional Bruto"}
    tot_basis_rec = tot_lookup.get(tahun_basis)
    tot_adhk_basis = (
        float(tot_basis_rec["total_adhk"])
        if (tot_basis_rec is not None and pd.notna(tot_basis_rec.get("total_adhk")))
        else None
    )

    for t, hdr in zip(tahun_pilih, tahun_headers):
        rec = tot_lookup.get(t)
        val = None
        if rec is not None:
            if tabel_id == "tabel_1_adhb":
                v = rec.get("total_adhb")
                val = round(float(v) * faktor, desimal) if pd.notna(v) else None
            elif tabel_id == "tabel_2_adhk":
                v = rec.get("total_adhk")
                val = round(float(v) * faktor, desimal) if pd.notna(v) else None
            elif tabel_id == "tabel_3_distribusi":
                val = 100.00
            elif tabel_id == "tabel_4_laju_adhk":
                v = rec.get("yoy_adhk_pct")
                val = round(float(v), 2) if pd.notna(v) else None
            elif tabel_id == "tabel_5_indeks_perkembangan":
                v = rec.get("total_adhk")
                if pd.notna(v) and tot_adhk_basis and tot_adhk_basis != 0:
                    val = round((float(v) / tot_adhk_basis) * 100.0, 2)
            elif tabel_id == "tabel_6_ihi":
                v = rec.get("ihi")
                val = round(float(v), 1) if pd.notna(v) else None
            elif tabel_id == "tabel_7_laju_ihi":
                v = rec.get("laju_ihi_pct")
                val = round(float(v), 2) if pd.notna(v) else None
        tot_row[hdr] = val
    rows.append(tot_row)

    return pd.DataFrame(rows), tahun_headers


def _tulis_sheet_lampiran_bps(
    ws: Any,
    *,
    judul: str,
    df_wide: pd.DataFrame,
    tahun_headers: list[str],
    kind: str,
    desimal: int,
) -> None:
    """Tulis dan format satu sheet Lampiran BPS bergaya hijau resmi seperti PDF BPS."""
    ws.views.sheetView[0].showGridLines = True

    n_cols = len(df_wide.columns)
    last_col_letter = get_column_letter(n_cols)

    # Palet warna hijau resmi tabel Lampiran BPS
    green_hdr = PatternFill(start_color="A9D08E", end_color="A9D08E", fill_type="solid")
    green_zebra = PatternFill(start_color="E2EFDA", end_color="E2EFDA", fill_type="solid")
    white_fill = PatternFill(start_color="FFFFFF", end_color="FFFFFF", fill_type="solid")
    green_total = PatternFill(start_color="A9D08E", end_color="A9D08E", fill_type="solid")

    font_title = Font(name="Calibri", size=11, bold=True, color="111827")
    font_hdr = Font(name="Calibri", size=10, bold=True, color="111827")
    font_colnum = Font(name="Calibri", size=9, italic=False, color="374151")
    font_body = Font(name="Calibri", size=10, color="111827")
    font_total = Font(name="Calibri", size=10, bold=True, color="111827")
    font_note = Font(name="Calibri", size=9, italic=True, color="4B5563")

    thin_side = Side(style="thin", color="94A3B8")
    med_top = Side(style="medium", color="548235")
    med_bot = Side(style="medium", color="548235")

    border_hdr = Border(top=med_top, bottom=thin_side, left=thin_side, right=thin_side)
    border_colnum = Border(top=thin_side, bottom=med_bot, left=thin_side, right=thin_side)
    border_body = Border(left=thin_side, right=thin_side, top=Side(style="hair", color="CBD5E1"), bottom=Side(style="hair", color="CBD5E1"))
    border_total = Border(top=med_top, bottom=med_bot, left=thin_side, right=thin_side)

    if kind == "currency":
        num_fmt = "#,##0" if desimal == 0 else f"#,##0.{'0' * desimal}"
    elif kind == "index1":
        num_fmt = "#,##0.0"
    else:
        num_fmt = "#,##0.00"

    # Baris 1: Judul tabel
    ws.merge_cells(f"A1:{last_col_letter}1")
    c_title = ws["A1"]
    c_title.value = judul
    c_title.font = font_title
    c_title.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)
    ws.row_dimensions[1].height = 30

    # Baris 3: Header kolom
    hdr_row = 3
    ws.row_dimensions[hdr_row].height = 28
    for c_idx, col_name in enumerate(df_wide.columns, start=1):
        cell = ws.cell(row=hdr_row, column=c_idx, value=col_name)
        cell.fill = green_hdr
        cell.font = font_hdr
        cell.border = border_hdr
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)

    # Baris 4: Nomor kolom (1), (2), (3), ...
    num_row = 4
    ws.row_dimensions[num_row].height = 18
    for c_idx in range(1, n_cols + 1):
        cell = ws.cell(row=num_row, column=c_idx, value=f"({c_idx})")
        cell.fill = white_fill
        cell.font = font_colnum
        cell.border = border_colnum
        cell.alignment = Alignment(horizontal="center", vertical="center")

    # Baris data (sektor + total di baris terakhir)
    n_rows = len(df_wide)
    for i, (_, r) in enumerate(df_wide.iterrows()):
        excel_row = 5 + i
        is_total = i == n_rows - 1
        ws.row_dimensions[excel_row].height = 22 if not is_total else 24

        row_fill = green_total if is_total else (green_zebra if i % 2 == 0 else white_fill)
        row_font = font_total if is_total else font_body
        row_border = border_total if is_total else border_body

        for c_idx, col_name in enumerate(df_wide.columns, start=1):
            val = r[col_name]
            cell = ws.cell(row=excel_row, column=c_idx)
            if pd.isna(val):
                cell.value = "-" if c_idx >= 3 else ""
                cell.alignment = Alignment(horizontal="center" if c_idx != 2 else "left", vertical="center")
            else:
                cell.value = _safe_excel_val(val)
                if c_idx == 1:
                    cell.alignment = Alignment(horizontal="center", vertical="center")
                elif c_idx == 2:
                    cell.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)
                else:
                    cell.alignment = Alignment(horizontal="right", vertical="center")
                    if isinstance(val, (int, float)):
                        cell.number_format = num_fmt

            cell.fill = row_fill
            cell.font = row_font
            cell.border = row_border

    # Catatan kaki BPS di bawah tabel
    foot_row = 5 + n_rows + 1
    has_star = any(h.endswith("*") and not h.endswith("**") for h in tahun_headers)
    has_dstar = any(h.endswith("**") for h in tahun_headers)
    if has_star:
        c_f = ws.cell(row=foot_row, column=1, value="*) angka sementara")
        c_f.font = font_note
        foot_row += 1
    if has_dstar:
        c_f2 = ws.cell(row=foot_row, column=1, value="**) angka sangat sementara")
        c_f2.font = font_note

    # Lebar kolom proporsional
    ws.column_dimensions["A"].width = 12
    ws.column_dimensions["B"].width = 48
    for c_idx in range(3, n_cols + 1):
        ws.column_dimensions[get_column_letter(c_idx)].width = 16

    ws.freeze_panes = "C5"


def buat_excel_laporan_lengkap(
    *,
    wilayah: str,
    satuan_input: str,
    satuan_tampilan: str,
    tahun_dasar: int,
    desimal: int,
    total_df: pd.DataFrame,
    sektor_df: pd.DataFrame,
    sub_df: pd.DataFrame,
    makro_df: pd.DataFrame,
    anomali_df: pd.DataFrame,
    clean_df: pd.DataFrame,
    raw_df: pd.DataFrame,
    audit_df: pd.DataFrame,
    tabel_pilihan: list[str] | None = None,
    tahun_pilihan: list[int] | None = None,
) -> bytes:
    """
    Bangun file .xlsx multi-sheet bergaya Lampiran PDF BPS sesuai tabel & tahun yang dipilih.
    Jika `tabel_pilihan` tidak diberikan, menyertakan seluruh 7 Tabel Lampiran BPS + lembar tambahan.
    """
    if not HAS_OPENPYXL:
        raise ImportError("Library openpyxl belum terpasang.")

    semua_tahun = sorted(int(t) for t in total_df["tahun"].unique().tolist()) if not total_df.empty else []
    tahun_use = sorted(int(t) for t in (tahun_pilihan or semua_tahun) if int(t) in semua_tahun)
    if not tahun_use:
        tahun_use = semua_tahun

    rentang_str = f"{tahun_use[0]}–{tahun_use[-1]}" if len(tahun_use) >= 2 else (str(tahun_use[0]) if tahun_use else "")
    tahun_awal = tahun_use[0] if tahun_use else tahun_dasar

    selected_ids = (
        list(tabel_pilihan)
        if tabel_pilihan is not None and len(tabel_pilihan) > 0
        else [s["id"] for s in ALL_EXPORT_OPTIONS]
    )

    faktor = faktor_konversi(satuan_input, satuan_tampilan)

    def _skala(df: pd.DataFrame, cols: list[str]) -> pd.DataFrame:
        out = df.copy()
        for c in cols:
            if c in out.columns:
                out[c] = (pd.to_numeric(out[c], errors="coerce") * faktor).round(desimal)
        return out

    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        wb = writer.book

        # 1. Tulis tabel Lampiran BPS yang dipilih (Tabel 1 s.d. Tabel 7)
        for spec in LAMPIRAN_BPS_SPECS:
            if spec["id"] not in selected_ids:
                continue
            df_wide, tahun_headers = bangun_tabel_lampiran_bps(
                spec["id"],
                sektor_df=sektor_df,
                total_df=total_df,
                satuan_input=satuan_input,
                satuan_tampilan=satuan_tampilan,
                tahun_list=tahun_use,
                desimal=desimal,
            )
            judul = spec["judul_tpl"].format(
                wilayah=wilayah,
                satuan=satuan_tampilan,
                tahun_dasar=tahun_dasar,
                tahun_awal=tahun_awal,
                rentang=rentang_str,
            )
            ws = wb.create_sheet(title=spec["sheet"])
            _tulis_sheet_lampiran_bps(
                ws,
                judul=judul,
                df_wide=df_wide,
                tahun_headers=tahun_headers,
                kind=spec["kind"],
                desimal=desimal,
            )

        # 2. Lembar tambahan opsional (difilter sesuai tahun_use)
        extra_sheets_written: list[str] = []

        if "extra_ringkasan_makro" in selected_ids:
            tot_f = total_df[total_df["tahun"].isin(tahun_use)].sort_values("tahun") if not total_df.empty else total_df
            tot_xl = _skala(tot_f, ["total_adhb", "total_adhk", "pdrb_per_kapita_adhb", "pdrb_per_kapita_adhk"])
            meta = pd.DataFrame(
                [
                    ["Wilayah / Dataset", wilayah],
                    ["Rentang Tahun Export", rentang_str],
                    ["Satuan Input Asli", satuan_input],
                    ["Satuan Tampilan Export", satuan_tampilan],
                    ["Tahun Dasar ADHK", tahun_dasar],
                ],
                columns=["Parameter", "Nilai"],
            )
            meta.to_excel(writer, sheet_name="Ringkasan_Makro", index=False, startrow=0)
            tot_xl.to_excel(writer, sheet_name="Ringkasan_Makro", index=False, startrow=len(meta) + 2)
            extra_sheets_written.append("Ringkasan_Makro")

        if "extra_per_sektor" in selected_ids:
            sek_f = sektor_df[sektor_df["tahun"].isin(tahun_use)] if (not sektor_df.empty and "tahun" in sektor_df.columns) else sektor_df
            sek_xl = _skala(sek_f, ["adhb", "adhk"])
            sek_xl.to_excel(writer, sheet_name="Per_Sektor", index=False)
            extra_sheets_written.append("Per_Sektor")

        if "extra_per_subsektor" in selected_ids:
            sub_f = sub_df[sub_df["tahun"].isin(tahun_use)] if (not sub_df.empty and "tahun" in sub_df.columns) else sub_df
            sub_xl = _skala(sub_f, ["adhb", "adhk"])
            sub_xl.to_excel(writer, sheet_name="Per_Subsektor", index=False)
            extra_sheets_written.append("Per_Subsektor")

        if "extra_audit_anomali" in selected_ids:
            anom_out = (
                anomali_df
                if not anomali_df.empty
                else pd.DataFrame([{"info": "Tidak ada anomali signifikan pada tahun fokus"}])
            )
            anom_out.to_excel(writer, sheet_name="Anomali", index=False)
            extra_sheets_written.append("Anomali")

            audit_out = (
                audit_df
                if not audit_df.empty
                else pd.DataFrame([{"info": "Tidak ada baris yang disaring"}])
            )
            audit_out.to_excel(writer, sheet_name="Audit_Disaring", index=False)
            extra_sheets_written.append("Audit_Disaring")

        # Format lembar tambahan
        header_fill = PatternFill(start_color="0F766E", end_color="0F766E", fill_type="solid")
        header_font = Font(color="FFFFFF", bold=True, size=10)
        zebra_fill = PatternFill(start_color="F2F6F6", end_color="F2F6F6", fill_type="solid")
        thin_border = Border(
            left=Side(style="thin", color="CBD5E1"),
            right=Side(style="thin", color="CBD5E1"),
            top=Side(style="thin", color="CBD5E1"),
            bottom=Side(style="thin", color="CBD5E1"),
        )
        num_fmt = "#,##0" if desimal == 0 else f"#,##0.{'0' * desimal}"

        for sheet_name in extra_sheets_written:
            ws = wb[sheet_name]
            ws.views.sheetView[0].showGridLines = True
            header_rows = {1}
            if sheet_name == "Ringkasan_Makro":
                header_rows.add(8)

            for row_idx in range(1, ws.max_row + 1):
                is_header = row_idx in header_rows
                active_hdr = max(h for h in header_rows if h <= row_idx)
                for col_idx in range(1, ws.max_column + 1):
                    cell = ws.cell(row=row_idx, column=col_idx)
                    cell.border = thin_border
                    if is_header:
                        cell.fill = header_fill
                        cell.font = header_font
                        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
                    else:
                        if row_idx % 2 == 0 and sheet_name != "Ringkasan_Makro":
                            cell.fill = zebra_fill
                        hdr_val = str(ws.cell(row=active_hdr, column=col_idx).value or "").lower()
                        if isinstance(cell.value, (int, float)):
                            if "tahun" in hdr_val:
                                cell.number_format = "0"
                                cell.alignment = Alignment(horizontal="center")
                            elif "penduduk" in hdr_val or "jml_" in hdr_val:
                                cell.number_format = "#,##0"
                            elif any(k in hdr_val for k in ("pct", "pp", "ihi")):
                                cell.number_format = "0.00"
                            else:
                                cell.number_format = num_fmt

            for col_idx in range(1, ws.max_column + 1):
                col_letter = get_column_letter(col_idx)
                max_len = 12
                for row_idx in range(1, min(ws.max_row + 1, 200)):
                    v = ws.cell(row=row_idx, column=col_idx).value
                    if v is not None:
                        max_len = max(max_len, len(str(v)) + 2)
                ws.column_dimensions[col_letter].width = min(max_len, 42)

            if sheet_name != "Ringkasan_Makro":
                ws.freeze_panes = "A2"
                ws.auto_filter.ref = ws.dimensions

    buf.seek(0)
    return buf.getvalue()
