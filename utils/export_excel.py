"""
Modul Export Laporan Excel Multi-Sheet (openpyxl) untuk Hasil Analisis PDRB.
Menyertakan sheet: Ringkasan_Makro, Per_Sektor, Per_Subsektor, Kelompok_Makro,
Anomali, Clean_PDRB, Raw_PDRB, dan Audit_Disaring.
"""

from __future__ import annotations

import io

import pandas as pd

try:
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter

    HAS_OPENPYXL = True
except ImportError:
    HAS_OPENPYXL = False

from utils.pdrb_engine import faktor_konversi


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
) -> bytes:
    """Bangun file .xlsx multi-sheet dengan nilai sudah dikonversi ke satuan tampilan."""
    if not HAS_OPENPYXL:
        raise ImportError("Library openpyxl belum terpasang.")

    faktor = faktor_konversi(satuan_input, satuan_tampilan)

    def _skala(df: pd.DataFrame, cols: list[str]) -> pd.DataFrame:
        out = df.copy()
        for c in cols:
            if c in out.columns:
                out[c] = (pd.to_numeric(out[c], errors="coerce") * faktor).round(desimal)
        return out

    tot_xl = _skala(total_df.sort_values("tahun"), ["total_adhb", "total_adhk", "pdrb_per_kapita_adhb", "pdrb_per_kapita_adhk"])
    sek_xl = _skala(sektor_df, ["adhb", "adhk"])
    sub_xl = _skala(sub_df, ["adhb", "adhk"])
    mak_xl = _skala(makro_df, ["adhb", "adhk"])

    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        meta = pd.DataFrame(
            [
                ["Wilayah / Dataset", wilayah],
                ["Satuan Input Asli", satuan_input],
                ["Satuan Tampilan Export", satuan_tampilan],
                ["Tahun Dasar ADHK", tahun_dasar],
                ["Total Baris Bersih", len(clean_df)],
                ["Total Baris Disaring", len(audit_df)],
                ["Jumlah Anomali Terdeteksi", len(anomali_df)],
            ],
            columns=["Parameter", "Nilai"],
        )
        meta.to_excel(writer, sheet_name="Ringkasan_Makro", index=False, startrow=0)
        tot_xl.to_excel(writer, sheet_name="Ringkasan_Makro", index=False, startrow=len(meta) + 2)

        sek_xl.to_excel(writer, sheet_name="Per_Sektor", index=False)
        sub_xl.to_excel(writer, sheet_name="Per_Subsektor", index=False)
        mak_xl.to_excel(writer, sheet_name="Kelompok_Makro", index=False)
        (
            anomali_df
            if not anomali_df.empty
            else pd.DataFrame([{"info": "Tidak ada anomali signifikan pada tahun fokus"}])
        ).to_excel(writer, sheet_name="Anomali", index=False)
        clean_df.to_excel(writer, sheet_name="Clean_PDRB", index=False)
        raw_df.to_excel(writer, sheet_name="Raw_PDRB", index=False)
        (
            audit_df
            if not audit_df.empty
            else pd.DataFrame([{"info": "Tidak ada baris yang disaring"}])
        ).to_excel(writer, sheet_name="Audit_Disaring", index=False)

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

        wb = writer.book
        for sheet_name in wb.sheetnames:
            ws = wb[sheet_name]
            ws.views.sheetView[0].showGridLines = True
            header_rows = {1}
            if sheet_name == "Ringkasan_Makro":
                header_rows.add(len(meta) + 3)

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
