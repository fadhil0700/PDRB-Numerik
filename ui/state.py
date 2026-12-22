"""Manajemen session state, snapshot aktif, cache metrik, dan konteks aplikasi PDRB."""

from __future__ import annotations

from dataclasses import dataclass
from io import StringIO
from typing import Any

import pandas as pd
import streamlit as st

from utils.history_store import daftar_riwayat, init_db, muat_riwayat, simpan_riwayat
from utils.pdrb_engine import (
    buat_data_simulasi_subsektor,
    deteksi_mapping_kolom,
    hitung_metrik_berjenjang,
    proses_data_mentah,
)


@dataclass
class AppContext:
    """Konteks data dan pengaturan tampilan aktif yang dibagikan ke seluruh halaman."""

    snap: dict[str, Any]
    sub_df: pd.DataFrame
    sektor_df: pd.DataFrame
    makro_df: pd.DataFrame
    total_df: pd.DataFrame
    audit_math: dict[str, Any]
    tahun_fokus: int
    satuan_tampilan: str
    faktor_tampil: float
    sat_short: str
    desimal: int


@st.cache_data(show_spinner=False)
def hitung_cache(clean_json: str) -> dict[str, Any]:
    """Hitung metrik PDRB berjenjang dengan cache berbasis JSON snapshot bersih."""
    df = pd.read_json(StringIO(clean_json), orient="records")
    return hitung_metrik_berjenjang(df)


def aktifkan_snapshot(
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
    """Aktifkan snapshot dataset ke session state dan opsional simpan ke riwayat SQLite."""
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


def muat_snapshot_awal() -> None:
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

    raw_sim = buat_data_simulasi_subsektor(sertakan_kotoran=True)
    map_sim = deteksi_mapping_kolom(list(raw_sim.columns))
    clean_sim, audit_sim = proses_data_mentah(
        raw_sim,
        map_sim,
        metode_hitung="direct",
        buang_baris_total=True,
        format_angka="Otomatis",
    )
    aktifkan_snapshot(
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


def selesai_proses_dan_buka_sektor(pesan: str) -> None:
    """Simpan notifikasi lintas-rerun dan arahkan otomatis ke Kategori sektor."""
    st.session_state["_flash_success"] = pesan
    st.session_state["_redirect_nav"] = "Kategori sektor"
    st.rerun()


def init_session_state() -> None:
    """Inisialisasi DB, kunci default session_state, redirect navigasi, dan snapshot awal."""
    init_db()

    st.session_state.setdefault("selected_sektor", None)
    st.session_state.setdefault("selected_subsektor", None)
    st.session_state.setdefault("compare_sektor_kode", None)
    st.session_state.setdefault("nav_menu", "Kategori sektor")
    st.session_state.setdefault("bps_search_results", None)
    st.session_state.setdefault("remote_sheets", None)
    st.session_state.setdefault("remote_url_loaded", "")

    if st.session_state.get("input_mode_seg") == "Input manual":
        st.session_state["input_mode_seg"] = "Unggah file CSV / Excel"

    pending_nav = st.session_state.pop("_redirect_nav", None)
    if pending_nav:
        st.session_state["nav_menu"] = pending_nav

    if "active_snapshot" not in st.session_state or st.session_state["active_snapshot"] is None:
        muat_snapshot_awal()
