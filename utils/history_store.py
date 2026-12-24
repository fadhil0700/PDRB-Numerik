"""
Penyimpanan Riwayat Analisis Privat per Sesi (Session-Isolated Privacy Store)
dengan fallback SQLite untuk pengujian lokal/CLI.

Keamanan & Privasi Data:
- Saat berjalan di aplikasi web Streamlit, seluruh data yang diunggah/diinput
  pengguna HANYA disimpan di memori sesi privat browser pengguna (`st.session_state`),
  TIDAK pernah ditulis ke disk server bersama (mencegah kebocoran data lintas-pengguna
  di Streamlit Cloud maupun jaringan lokal).
- Data otomatis hilang saat tab ditutup atau saat pengguna menekan tombol
  "Bersihkan data sesi".
- Saat dipanggil dengan `db_path` khusus (mis. unit test / skrip lokal), tetap
  mendukung SQLite secara penuh.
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
_SESSION_STORE_KEY = "_private_session_history"
_SESSION_SEQ_KEY = "_private_session_seq"


def _use_session_store(db_path: Path) -> bool:
    """Gunakan memori sesi privat per pengguna saat berjalan di runtime Streamlit dengan path default."""
    if db_path != DEFAULT_DB_PATH:
        return False
    try:
        import streamlit as st
        from streamlit.runtime.scriptrunner import get_script_run_ctx

        return get_script_run_ctx() is not None and hasattr(st, "session_state")
    except Exception:
        return False


def _get_session_store() -> dict[int, dict[str, Any]]:
    import streamlit as st

    if _SESSION_STORE_KEY not in st.session_state:
        st.session_state[_SESSION_STORE_KEY] = {}
    if _SESSION_SEQ_KEY not in st.session_state:
        st.session_state[_SESSION_SEQ_KEY] = 0
    return st.session_state[_SESSION_STORE_KEY]


def reset_riwayat_sesi() -> None:
    """Hapus seluruh data riwayat & snapshot aktif dari memori sesi pengguna saat ini."""
    try:
        import streamlit as st

        st.session_state[_SESSION_STORE_KEY] = {}
        st.session_state[_SESSION_SEQ_KEY] = 0
        st.session_state["active_snapshot"] = None
        st.session_state["selected_sektor"] = None
        st.session_state["selected_subsektor"] = None
    except Exception:
        pass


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
    """Inisialisasi store (memori sesi privat di web, atau tabel SQLite untuk CLI/test)."""
    if _use_session_store(db_path):
        _get_session_store()
        return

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


def _bangun_metadata_snapshot(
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
    catatan: str,
    data_hash: str,
) -> dict[str, Any]:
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

    return {
        "judul": judul,
        "wilayah": wilayah,
        "sumber_tipe": sumber_tipe,
        "sumber_detail": sumber_detail,
        "waktu_simpan": waktu,
        "satuan_input": satuan_input,
        "tahun_dasar": int(tahun_dasar),
        "rentang_tahun": rentang,
        "tahun_terakhir": tahun_last,
        "jumlah_sektor": jml_sek,
        "jumlah_subsektor": jml_sub,
        "jumlah_baris_bersih": int(len(clean_df)),
        "jumlah_baris_disaring": int(len(audit_df)),
        "total_adhb_terakhir": adhb_last,
        "total_adhk_terakhir": adhk_last,
        "yoy_terakhir": yoy_last,
        "catatan": catatan,
        "hash_data": data_hash,
    }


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
    Simpan snapshot baru ke memori sesi privat (web) atau SQLite (test/CLI).
    Mengembalikan (id_snapshot, apakah_baru_dibuat).
    """
    init_db(db_path)
    data_hash = hitung_hash_dataset(raw_df, clean_df, wilayah, satuan_input, tahun_dasar)
    meta = _bangun_metadata_snapshot(
        judul=judul,
        wilayah=wilayah,
        sumber_tipe=sumber_tipe,
        sumber_detail=sumber_detail,
        satuan_input=satuan_input,
        tahun_dasar=tahun_dasar,
        raw_df=raw_df,
        clean_df=clean_df,
        audit_df=audit_df,
        total_df=total_df,
        catatan=catatan,
        data_hash=data_hash,
    )

    if _use_session_store(db_path):
        import streamlit as st

        store = _get_session_store()
        if not izinkan_duplikat:
            for rid in sorted(store.keys(), reverse=True):
                if store[rid]["meta"]["hash_data"] == data_hash:
                    return int(rid), False

        st.session_state[_SESSION_SEQ_KEY] = int(st.session_state.get(_SESSION_SEQ_KEY, 0)) + 1
        new_id = int(st.session_state[_SESSION_SEQ_KEY])
        meta["id"] = new_id
        store[new_id] = {
            "meta": meta,
            "raw_df": raw_df.copy(),
            "clean_df": clean_df.copy(),
            "audit_df": audit_df.copy(),
        }
        return new_id, True

    with _connect(db_path) as conn:
        if not izinkan_duplikat:
            row = conn.execute(
                "SELECT id FROM riwayat_analisis WHERE hash_data = ? ORDER BY id DESC LIMIT 1",
                (data_hash,),
            ).fetchone()
            if row is not None:
                return int(row["id"]), False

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
                meta["judul"],
                meta["wilayah"],
                meta["sumber_tipe"],
                meta["sumber_detail"],
                meta["waktu_simpan"],
                meta["satuan_input"],
                meta["tahun_dasar"],
                meta["rentang_tahun"],
                meta["tahun_terakhir"],
                meta["jumlah_sektor"],
                meta["jumlah_subsektor"],
                meta["jumlah_baris_bersih"],
                meta["jumlah_baris_disaring"],
                meta["total_adhb_terakhir"],
                meta["total_adhk_terakhir"],
                meta["yoy_terakhir"],
                meta["catatan"],
                meta["hash_data"],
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
    if _use_session_store(db_path):
        store = _get_session_store()
        if not store:
            return pd.DataFrame()
        rows = [store[rid]["meta"] for rid in sorted(store.keys(), reverse=True)]
        return pd.DataFrame(rows)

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
    if _use_session_store(db_path):
        store = _get_session_store()
        rec = store.get(int(record_id))
        if rec is None:
            return None
        return {
            "meta": dict(rec["meta"]),
            "raw_df": rec["raw_df"].copy(),
            "clean_df": rec["clean_df"].copy(),
            "audit_df": rec["audit_df"].copy(),
        }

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
    if _use_session_store(db_path):
        store = _get_session_store()
        rec = store.get(int(record_id))
        if rec is not None:
            rec["meta"]["judul"] = judul_baru.strip() or rec["meta"]["judul"]
            rec["meta"]["catatan"] = catatan_baru.strip()
        return

    with _connect(db_path) as conn:
        conn.execute(
            "UPDATE riwayat_analisis SET judul = ?, catatan = ? WHERE id = ?",
            (judul_baru.strip(), catatan_baru.strip(), int(record_id)),
        )
        conn.commit()


def hapus_riwayat(record_id: int, db_path: Path = DEFAULT_DB_PATH) -> None:
    init_db(db_path)
    if _use_session_store(db_path):
        store = _get_session_store()
        store.pop(int(record_id), None)
        return

    with _connect(db_path) as conn:
        conn.execute("DELETE FROM riwayat_analisis WHERE id = ?", (int(record_id),))
        conn.commit()
