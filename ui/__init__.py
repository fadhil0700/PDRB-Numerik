"""Paket UI modular untuk aplikasi Analisis & Kalkulator PDRB."""

from ui.components import (
    kelompok_badge,
    render_analisis_makro,
    render_blok_penjelasan,
    render_dataset_switcher,
)
from ui.glass_theme import inject_glass_theme
from ui.sidebar import NAV_LABELS, NAV_OPTIONS, render_sidebar
from ui.state import (
    AppContext,
    aktifkan_snapshot,
    hitung_cache,
    init_session_state,
    muat_snapshot_awal,
    selesai_proses_dan_buka_sektor,
)

__all__ = [
    "AppContext",
    "NAV_LABELS",
    "NAV_OPTIONS",
    "aktifkan_snapshot",
    "hitung_cache",
    "init_session_state",
    "inject_glass_theme",
    "kelompok_badge",
    "muat_snapshot_awal",
    "render_analisis_makro",
    "render_blok_penjelasan",
    "render_dataset_switcher",
    "render_sidebar",
    "selesai_proses_dan_buka_sektor",
]
