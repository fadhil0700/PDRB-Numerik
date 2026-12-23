"""Komponen UI bersama untuk pemilih dataset, analisis makro, narasi BPS, dan badge kelompok."""

from __future__ import annotations

from typing import Any

import streamlit as st

from ui.state import AppContext, aktifkan_snapshot
from utils.history_store import (
    daftar_riwayat,
    hapus_riwayat,
    muat_riwayat,
    ubah_judul_riwayat,
)
from utils.narrative_engine import buat_penjelasan_makro
from utils.pdrb_engine import SATUAN_OPSI_TAMPILAN


def render_dataset_switcher(ctx: AppContext, key_prefix: str) -> None:
    """Tampilkan pemilih dataset aktif & popover Kelola (pengaturan tampilan + kelola dataset) di semua halaman."""
    snap = ctx.snap
    hist_all = daftar_riwayat()
    if hist_all.empty:
        return

    id_list = [int(x) for x in hist_all["id"].tolist()]
    label_hist = {
        int(r["id"]): f"#{int(r['id'])} · {r['judul']} ({r['rentang_tahun']})"
        for _, r in hist_all.iterrows()
    }
    cur_id = snap.get("history_id")
    cur_idx = id_list.index(int(cur_id)) if (cur_id in id_list) else 0

    tahun_tersedia = (
        sorted([int(t) for t in ctx.total_df["tahun"].unique().tolist()], reverse=True)
        if not ctx.total_df.empty
        else [2025]
    )
    if st.session_state.get("global_tahun_fokus") not in tahun_tersedia:
        st.session_state["global_tahun_fokus"] = tahun_tersedia[0]
    if st.session_state.get("global_satuan_tampilan") not in SATUAN_OPSI_TAMPILAN:
        st.session_state["global_satuan_tampilan"] = SATUAN_OPSI_TAMPILAN[0]
    if st.session_state.get("global_desimal") not in (0, 1, 2, 3):
        st.session_state["global_desimal"] = 2

    with st.container(horizontal=True, vertical_alignment="bottom"):
        picked_id = int(
            st.selectbox(
                "Dataset yang ditampilkan",
                options=id_list,
                index=cur_idx,
                format_func=lambda i: label_hist[i],
                key=f"{key_prefix}_dataset_switcher",
            )
        )
        with st.popover("Kelola", icon=":material/tune:"):
            # Bagian 1: Pengaturan tampilan global (dipindah dari sidebar)
            st.markdown("**:material/display_settings: Pengaturan tampilan**")
            st.selectbox(
                "Tahun fokus",
                options=tahun_tersedia,
                key="global_tahun_fokus",
            )
            st.selectbox(
                "Pembulatan satuan angka",
                options=SATUAN_OPSI_TAMPILAN,
                key="global_satuan_tampilan",
                help="Ubah skala tampilan nilai ADHB/ADHK ke Ribu, Juta, Miliar, Triliun, atau Otomatis.",
            )
            st.segmented_control(
                "Jumlah angka desimal",
                options=[0, 1, 2, 3],
                required=True,
                key="global_desimal",
            )

            st.divider()

            # Bagian 2: Kelola metadata & hapus dataset aktif
            st.markdown("**:material/folder_managed: Kelola dataset aktif**")
            row_cur = hist_all[hist_all["id"] == picked_id].iloc[0]
            st.caption(
                f"Sumber: {row_cur['sumber_detail']} · Satuan asli: {row_cur['satuan_input']} · "
                f"Disimpan {row_cur['waktu_simpan']}"
            )
            j_edit = st.text_input(
                "Ubah judul",
                value=str(row_cur["judul"]),
                key=f"{key_prefix}_pop_j_{picked_id}",
            )
            c_edit = st.text_input(
                "Catatan",
                value=str(row_cur["catatan"] or ""),
                key=f"{key_prefix}_pop_c_{picked_id}",
            )
            with st.container(horizontal=True):
                if st.button(
                    "Simpan",
                    icon=":material/save:",
                    type="primary",
                    key=f"{key_prefix}_pop_save_{picked_id}",
                ):
                    ubah_judul_riwayat(picked_id, j_edit, c_edit)
                    if picked_id == snap.get("history_id"):
                        st.session_state["active_snapshot"]["judul"] = j_edit.strip() or snap["judul"]
                        st.session_state["active_snapshot"]["catatan"] = c_edit.strip()
                    st.toast("Judul dataset diperbarui.", icon=":material/check_circle:")
                    st.rerun()
                if st.button(
                    "Hapus",
                    icon=":material/delete:",
                    disabled=(len(id_list) <= 1),
                    help="Minimal harus ada 1 dataset tersimpan." if len(id_list) <= 1 else "Hapus dataset ini dari riwayat tersimpan.",
                    key=f"{key_prefix}_pop_del_{picked_id}",
                ):
                    hapus_riwayat(picked_id)
                    if picked_id == snap.get("history_id"):
                        st.session_state["active_snapshot"] = None
                    st.toast(f"Dataset #{picked_id} dihapus.", icon=":material/delete:")
                    st.rerun()

    if picked_id != cur_id:
        loaded_pick = muat_riwayat(picked_id)
        if loaded_pick is not None:
            m = loaded_pick["meta"]
            aktifkan_snapshot(
                judul=m["judul"],
                wilayah=m["wilayah"],
                sumber_tipe=m["sumber_tipe"],
                sumber_detail=m["sumber_detail"],
                satuan_input=m["satuan_input"],
                tahun_dasar=int(m["tahun_dasar"]),
                raw_df=loaded_pick["raw_df"],
                clean_df=loaded_pick["clean_df"],
                audit_df=loaded_pick["audit_df"],
                simpan_ke_db=False,
                catatan=m.get("catatan", ""),
                history_id=picked_id,
            )
            st.rerun()


def render_analisis_makro(ctx: AppContext, key_prefix: str) -> None:
    """Tampilkan penjelasan mudah dipahami: Kenapa/Faktor, Dampak/Akibat, dan Solusi."""
    _ = key_prefix
    paket_m = buat_penjelasan_makro(
        ctx.total_df,
        ctx.sektor_df,
        ctx.makro_df,
        tahun_fokus=ctx.tahun_fokus,
        satuan_input=ctx.snap["satuan_input"],
        satuan_tampilan=ctx.satuan_tampilan,
        desimal=ctx.desimal,
        wilayah=ctx.snap["wilayah"],
    )
    if not paket_m["ringkasan"]:
        return

    with st.container(border=True):
        st.markdown(f"**:material/lightbulb: Penjelasan & rekomendasi ekonomi ({ctx.tahun_fokus})**")
        st.markdown(paket_m["ringkasan"])
        cm1, cm2, cm3 = st.columns(3)
        with cm1:
            st.markdown("**:material/search_insights: Faktor penyebab**")
            for item in paket_m["faktor"]:
                st.markdown(f"- {item}")
        with cm2:
            st.markdown("**:material/bolt: Dampak / akibat**")
            for item in paket_m["dampak"]:
                st.markdown(f"- {item}")
        with cm3:
            st.markdown("**:material/tips_and_updates: Solusi & rekomendasi**")
            for item in paket_m["solusi"]:
                st.markdown(f"- {item}")


def render_blok_penjelasan(paket: dict[str, Any], *, judul_metode: str) -> None:
    """Tampilkan 3 pilar penjelasan bergaya publikasi BPS: Perhitungan, Fenomena, Anomali."""
    col_a, col_b = st.columns(2)

    with col_a:
        with st.container(border=True):
            st.markdown("**:material/calculate: Perhitungan & rumus nyata**")
            for item in paket["perhitungan"]:
                st.markdown(f"- {item}")

        with st.container(border=True):
            st.markdown(f"**:material/menu_book: Metodologi BPS ({judul_metode})**")
            m = paket["metodologi"]
            st.table(
                {
                    "Kode KBLI": m["kbli_codes"],
                    "Ruang lingkup": m["ruang_lingkup"],
                    "Pendekatan estimasi": m["pendekatan"],
                    "Metode ADHK": m["metode_adhk"],
                    "Indikator harga/volume": m["indikator"],
                    "Sumber data BPS": m["sumber_data"],
                    "Kata kunci klasifikasi": m["keywords"],
                },
                border="horizontal",
                alt=f"Metodologi dan ruang lingkup BPS untuk {judul_metode}",
            )

    with col_b:
        with st.container(border=True):
            st.markdown("**:material/trending_up: Fenomena & dinamika**")
            if paket["fenomena"]:
                for p in paket["fenomena"]:
                    st.markdown(f"- {p}")
            else:
                st.caption("Belum cukup data historis untuk menyusun narasi fenomena.")

        with st.container(border=True):
            st.markdown("**:material/warning: Deteksi anomali & catatan analitis**")
            if paket["anomali"]:
                for a in paket["anomali"]:
                    tingkat = a["tingkat"]
                    if tingkat == "tinggi":
                        badge_txt = f":red-badge[:material/error: Tinggi · {a['tahun']}]"
                    elif tingkat == "sedang":
                        badge_txt = f":orange-badge[:material/warning: Perhatian · {a['tahun']}]"
                    else:
                        badge_txt = f":blue-badge[:material/info: Info · {a['tahun']}]"
                    st.markdown(f"{badge_txt} **{a['judul']}**")
                    st.caption(a["penjelasan"])
            else:
                st.success(
                    "Tidak terdeteksi anomali ekstrem pada seri waktu entitas ini.",
                    icon=":material/check_circle:",
                )
            st.caption(f"Catatan domain BPS: {paket['metodologi']['tips_anomali']}")

    if paket.get("faktor") or paket.get("dampak") or paket.get("solusi"):
        with st.container(border=True):
            st.markdown("**:material/lightbulb: Faktor penyebab, dampak & solusi**")
            cf1, cf2, cf3 = st.columns(3)
            with cf1:
                st.markdown("**Kenapa terjadi (faktor)**")
                for item in paket.get("faktor", []):
                    st.markdown(f"- {item}")
            with cf2:
                st.markdown("**Dampak / akibat**")
                for item in paket.get("dampak", []):
                    st.markdown(f"- {item}")
            with cf3:
                st.markdown("**Solusi / rekomendasi**")
                for item in paket.get("solusi", []):
                    st.markdown(f"- {item}")


def kelompok_badge(kelompok: str) -> str:
    """Kembalikan markup badge Streamlit sesuai kelompok sektor makro."""
    if kelompok == "Primer":
        return ":green-badge[Primer]"
    if kelompok == "Sekunder":
        return ":blue-badge[Sekunder]"
    if kelompok == "Tersier / Jasa":
        return ":orange-badge[Tersier / Jasa]"
    return ":gray-badge[Lainnya]"
