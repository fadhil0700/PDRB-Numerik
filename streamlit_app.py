"""
Titik Masuk Utama (Router) Aplikasi Analisis & Kalkulator PDRB Berjenjang.

Struktur proyek yang telah dipisah per tanggung jawab:
- `ui/`    : Tema glassmorphism (`glass_theme.py`), sidebar (`sidebar.py`),
             komponen tampilan bersama (`components.py`), dan state (`state.py`).
- `views/` : Masing-masing halaman terpisah:
             * `panduan_view.py`          — Panduan & kamus istilah
             * `sektor_grid_view.py`      — Grid kartu kategori sektor (Level 0)
             * `sektor_detail_view.py`    — Detail sektor (Level 1)
             * `subsektor_detail_view.py` — Detail subsektor (Level 2)
             * `makro_view.py`            — Ringkasan makro PDRB
             * `compare_view.py`          — Bandingkan 2 dataset
             * `input_view.py`            — Unggah file, data eksternal & kalkulator
             * `export_view.py`           — Export Excel & validasi audit
- `utils/` : Rumus perhitungan (`pdrb_engine.py`, `adhb_adhk_engine.py`),
             katalog KBLI (`kbli_catalog.py`), narasi & anomali (`narrative_engine.py`),
             grafik (`charts.py`), penarik data luar (`external_fetcher.py`),
             riwayat SQLite (`history_store.py`), dan export (`export_excel.py`).
"""

from __future__ import annotations

from typing import Any

import streamlit as st

from ui.components import render_dataset_switcher
from ui.glass_theme import inject_glass_theme
from ui.sidebar import render_sidebar
from ui.state import AppContext, hitung_cache, init_session_state
from utils.history_store import init_db
from utils.pdrb_engine import SATUAN_OPSI_TAMPILAN, SATUAN_SINGKAT, faktor_konversi, resolusi_satuan
from views import (
    render_compare,
    render_export,
    render_input,
    render_makro,
    render_panduan,
    render_sektor_detail,
    render_sektor_grid,
    render_subsektor_detail,
)

# 1. Konfigurasi halaman, tema glassmorphism, database & session state
st.set_page_config(
    page_title="Analisis PDRB Sektor & Subsektor",
    page_icon=":material/analytics:",
    layout="wide",
    initial_sidebar_state="expanded",
)

inject_glass_theme()
init_db()
init_session_state()

# 2. Hitung metrik berjenjang (subsektor -> sektor -> makro) dengan cache
snap: dict[str, Any] = st.session_state["active_snapshot"]
hasil_calc = hitung_cache(snap["clean_df"].to_json(orient="records"))

# 3. Render sidebar (navigasi utama)
nav_menu = render_sidebar()

# 4. Resolusi pengaturan tampilan global (diatur lewat popover Kelola) & susun konteks aplikasi
total_df = hasil_calc["total_df"]
tahun_tersedia = (
    sorted([int(t) for t in total_df["tahun"].unique().tolist()], reverse=True)
    if not total_df.empty
    else [2025]
)
if st.session_state.get("global_tahun_fokus") not in tahun_tersedia:
    st.session_state["global_tahun_fokus"] = tahun_tersedia[0]
if st.session_state.get("global_satuan_tampilan") not in SATUAN_OPSI_TAMPILAN:
    st.session_state["global_satuan_tampilan"] = SATUAN_OPSI_TAMPILAN[0]
if st.session_state.get("global_desimal") not in (0, 1, 2, 3):
    st.session_state["global_desimal"] = 2

tahun_fokus = int(st.session_state["global_tahun_fokus"])
satuan_pilihan = str(st.session_state["global_satuan_tampilan"])
desimal = int(st.session_state["global_desimal"])

nilai_maks_global = float(total_df["total_adhb"].max()) if not total_df.empty else 0.0
satuan_tampilan = resolusi_satuan(satuan_pilihan, snap["satuan_input"], nilai_maks_global)
faktor_tampil = faktor_konversi(snap["satuan_input"], satuan_tampilan)
sat_short = SATUAN_SINGKAT.get(satuan_tampilan, satuan_tampilan)

ctx = AppContext(
    snap=snap,
    sub_df=hasil_calc["sub_df"],
    sektor_df=hasil_calc["sektor_df"],
    makro_df=hasil_calc["makro_df"],
    total_df=total_df,
    audit_math=hasil_calc["audit_math"],
    tahun_fokus=tahun_fokus,
    satuan_tampilan=satuan_tampilan,
    faktor_tampil=faktor_tampil,
    sat_short=sat_short,
    desimal=desimal,
)

# 5. Bar pemilih dataset & tombol Kelola (tampil di Kategori sektor, Ringkasan makro, dan Export & validasi)
if nav_menu not in ("Panduan & kamus", "Bandingkan data", "Input & data luar"):
    render_dataset_switcher(ctx, "global")

# 6. Tampilkan notifikasi sukses lintas-rerun bila baru saja mengimpor/menyimpan data
_flash_msg = st.session_state.pop("_flash_success", None)
if _flash_msg:
    st.success(_flash_msg, icon=":material/check_circle:")
    st.toast(_flash_msg, icon=":material/check_circle:")

# 6. Routing ke halaman aktif
if nav_menu == "Panduan & kamus":
    render_panduan(ctx)

elif nav_menu == "Kategori sektor":
    sel_sek: str | None = st.session_state.get("selected_sektor")
    sel_sub: str | None = st.session_state.get("selected_subsektor")

    kode_aktif_set = set(ctx.sektor_df["kode_sektor"].unique().tolist())
    if sel_sek not in kode_aktif_set:
        sel_sek = None
        sel_sub = None
        st.session_state["selected_sektor"] = None
        st.session_state["selected_subsektor"] = None

    if sel_sek and sel_sub:
        render_subsektor_detail(ctx, sel_sek, sel_sub)
    elif sel_sek:
        render_sektor_detail(ctx, sel_sek)
    else:
        render_sektor_grid(ctx)

elif nav_menu == "Ringkasan makro":
    render_makro(ctx)

elif nav_menu == "Input & data luar":
    render_input(ctx)

elif nav_menu == "Bandingkan data":
    render_compare(ctx)

elif nav_menu == "Export & validasi":
    render_export(ctx)
