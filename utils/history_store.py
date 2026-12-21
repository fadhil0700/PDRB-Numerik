"""
Penyimpanan Riwayat Analisis Persisten berbasis SQLite (data/pdrb_history.db).

Setiap kali pengguna mengimpor data baru, memproses input manual, atau mengambil
data eksternal, hasil sebelumnya TIDAK hilang — tersimpan sebagai snapshot permanen
lengkap dengan data mentah (raw), data bersih (clean), log audit, serta metadata.
"""

from __future__ import annotations

import hashlib
import io
import sqlite3
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from typing import Any, Iterator

import pandas as pd


DEFAULT_DB_PATH = Path(__file__).resolve().parent.parent / "data" / "pdrb_history.db"


@contextmanager
def _connect(db_path: Path = DEFAULT_DB_PATH) -> Iterator[sqlite3.Connection]:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path), timeout=10)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()


def init_db(db_path: Path = DEFAULT_DB_PATH) -> None:
    """Inisialisasi tabel riwayat bila belum ada."""
    with _connect(db_path) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS riwayat_analisis (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                judul TEXT NOT NULL,
                wilayah TEXT NOT NULL,
                sumber_tipe TEXT NOT NULL,
                sumber_detail TEXT NOT NULL,
                waktu_simpan TEXT NOT NULL,
                satuan_input TEXT NOT NULL,
                tahun_dasar INTEGER NOT NULL,
                rentang_tahun TEXT NOT NULL,
                tahun_terakhir INTEGER,
                jumlah_sektor INTEGER NOT NULL,
                jumlah_subsektor INTEGER NOT NULL,
                jumlah_baris_bersih INTEGER NOT NULL,
                jumlah_baris_disaring INTEGER NOT NULL,
                total_adhb_terakhir REAL,
                total_adhk_terakhir REAL,
                yoy_terakhir REAL,
                catatan TEXT DEFAULT '',
                hash_data TEXT NOT NULL,
                raw_json TEXT NOT NULL,
                clean_json TEXT NOT NULL,
                audit_json TEXT NOT NULL
            )
            """
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_riwayat_hash ON riwayat_analisis(hash_data)"
        )
        conn.commit()


def hitung_hash_dataset(
    raw_df: pd.DataFrame,
    clean_df: pd.DataFrame,
    wilayah: str,
    satuan_input: str,
    tahun_dasar: int,
) -> str:
    """Hash SHA-256 deterministik untuk mencegah duplikasi snapshot saat rerun."""
    h = hashlib.sha256()
    h.update(wilayah.encode("utf-8"))
    h.update(satuan_input.encode("utf-8"))
    h.update(str(tahun_dasar).encode("utf-8"))
    h.update(clean_df.to_csv(index=False).encode("utf-8"))
    h.update(str(len(raw_df)).encode("utf-8"))
    return h.hexdigest()


def simpan_riwayat(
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
    total_df: pd.DataFrame,
    catatan: str = "",
    db_path: Path = DEFAULT_DB_PATH,
    izinkan_duplikat: bool = False,
) -> tuple[int, bool]:
    """
    Simpan snapshot baru ke SQLite.
    Mengembalikan (id_snapshot, apakah_baru_dibuat).
    """
    init_db(db_path)
    data_hash = hitung_hash_dataset(raw_df, clean_df, wilayah, satuan_input, tahun_dasar)

    with _connect(db_path) as conn:
        if not izinkan_duplikat:
            row = conn.execute(
                "SELECT id FROM riwayat_analisis WHERE hash_data = ? ORDER BY id DESC LIMIT 1",
                (data_hash,),
            ).fetchone()
            if row is not None:
                return int(row["id"]), False

        tahun_vals = sorted(clean_df["tahun"].dropna().astype(int).unique().tolist()) if not clean_df.empty else []
        rentang = f"{tahun_vals[0]}–{tahun_vals[-1]}" if len(tahun_vals) >= 2 else (str(tahun_vals[0]) if tahun_vals else "—")
        tahun_last = tahun_vals[-1] if tahun_vals else None

        adhb_last = None
        adhk_last = None
        yoy_last = None
        if not total_df.empty and tahun_last is not None:
            rt = total_df[total_df["tahun"] == tahun_last]
            if not rt.empty:
                adhb_last = float(rt.iloc[0]["total_adhb"]) if pd.notna(rt.iloc[0]["total_adhb"]) else None
                adhk_last = float(rt.iloc[0]["total_adhk"]) if pd.notna(rt.iloc[0]["total_adhk"]) else None
                yoy_last = float(rt.iloc[0]["yoy_adhk_pct"]) if pd.notna(rt.iloc[0]["yoy_adhk_pct"]) else None

        jml_sek = int(clean_df["kode_sektor"].nunique()) if "kode_sektor" in clean_df.columns else 0
        jml_sub = int(clean_df["subsektor"].nunique()) if "subsektor" in clean_df.columns else 0
        waktu = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        cur = conn.execute(
            """
            INSERT INTO riwayat_analisis (
                judul, wilayah, sumber_tipe, sumber_detail, waktu_simpan,
                satuan_input, tahun_dasar, rentang_tahun, tahun_terakhir,
                jumlah_sektor, jumlah_subsektor, jumlah_baris_bersih, jumlah_baris_disaring,
                total_adhb_terakhir, total_adhk_terakhir, yoy_terakhir,
                catatan, hash_data, raw_json, clean_json, audit_json
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                judul,
                wilayah,
                sumber_tipe,
                sumber_detail,
                waktu,
                satuan_input,
                int(tahun_dasar),
                rentang,
                tahun_last,
                jml_sek,
                jml_sub,
                int(len(clean_df)),
                int(len(audit_df)),
                adhb_last,
                adhk_last,
                yoy_last,
                catatan,
                data_hash,
                raw_df.to_json(orient="records", force_ascii=False, date_format="iso"),
                clean_df.to_json(orient="records", force_ascii=False, date_format="iso"),
                audit_df.to_json(orient="records", force_ascii=False, date_format="iso"),
            ),
        )
        conn.commit()
        return int(cur.lastrowid), True


def daftar_riwayat(db_path: Path = DEFAULT_DB_PATH) -> pd.DataFrame:
    """Ambil ringkasan seluruh riwayat analisis terbaru ke terlama."""
    init_db(db_path)
    with _connect(db_path) as conn:
        rows = conn.execute(
            """
            SELECT id, judul, wilayah, sumber_tipe, sumber_detail, waktu_simpan,
                   satuan_input, tahun_dasar, rentang_tahun, tahun_terakhir,
                   jumlah_sektor, jumlah_subsektor, jumlah_baris_bersih,
                   jumlah_baris_disaring, total_adhb_terakhir, total_adhk_terakhir,
                   yoy_terakhir, catatan
            FROM riwayat_analisis
            ORDER BY id DESC
            """
        ).fetchall()
    if not rows:
        return pd.DataFrame()
    return pd.DataFrame([dict(r) for r in rows])


def muat_riwayat(record_id: int, db_path: Path = DEFAULT_DB_PATH) -> dict[str, Any] | None:
    """Muat penuh satu snapshot riwayat beserta DataFrame raw, clean, dan audit."""
    init_db(db_path)
    with _connect(db_path) as conn:
        row = conn.execute(
            "SELECT * FROM riwayat_analisis WHERE id = ?", (int(record_id),)
        ).fetchone()
    if row is None:
        return None
    d = dict(row)
    raw_df = pd.read_json(io.StringIO(d["raw_json"]), orient="records") if d["raw_json"] not in ("[]", "") else pd.DataFrame()
    clean_df = pd.read_json(io.StringIO(d["clean_json"]), orient="records") if d["clean_json"] not in ("[]", "") else pd.DataFrame()
    audit_df = pd.read_json(io.StringIO(d["audit_json"]), orient="records") if d["audit_json"] not in ("[]", "") else pd.DataFrame()
    return {
        "meta": {k: v for k, v in d.items() if not k.endswith("_json")},
        "raw_df": raw_df,
        "clean_df": clean_df,
        "audit_df": audit_df,
    }


def ubah_judul_riwayat(record_id: int, judul_baru: str, catatan_baru: str = "", db_path: Path = DEFAULT_DB_PATH) -> None:
    init_db(db_path)
    with _connect(db_path) as conn:
        conn.execute(
            "UPDATE riwayat_analisis SET judul = ?, catatan = ? WHERE id = ?",
            (judul_baru.strip(), catatan_baru.strip(), int(record_id)),
        )
        conn.commit()


def hapus_riwayat(record_id: int, db_path: Path = DEFAULT_DB_PATH) -> None:
    init_db(db_path)
    with _connect(db_path) as conn:
        conn.execute("DELETE FROM riwayat_analisis WHERE id = ?", (int(record_id),))
        conn.commit()
