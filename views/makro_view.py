"""
Halaman Ringkasan Makro PDRB.

Mengelola tampilan agregat tingkat wilayah: pemilih dataset, grafik tren
total ADHB vs ADHK, pertumbuhan ekonomi riil vs inflasi implisit (IHI),
peringkat sektor berdasarkan metrik pilihan, donut struktur kelompok ekonomi
(Primer, Sekunder, Tersier), narasi analisis makro, dan tabel ringkasan tahunan.
"""

from __future__ import annotations

import streamlit as st

from ui.components import render_analisis_makro
from ui.state import AppContext
from utils.charts import (
    render_bar_horizontal,
    render_donut_pangsa,
    render_kuadran_sektor,
    render_tren_adhb_adhk,
    render_yoy_dan_ihi,
)


def render_makro(ctx: AppContext) -> None:
    """Merender halaman Ringkasan makro PDRB."""
    snap = ctx.snap
    sektor_df = ctx.sektor_df
    makro_df = ctx.makro_df
    total_df = ctx.total_df
    audit_math = ctx.audit_math
    tahun_fokus = ctx.tahun_fokus
    satuan_tampilan = ctx.satuan_tampilan
    faktor_tampil = ctx.faktor_tampil
    sat_short = ctx.sat_short
    desimal = ctx.desimal

    st.title("Ringkasan makro PDRB", icon=":material/monitoring:", anchor=False)
    st.caption(f"{snap['wilayah']} · Tahun fokus {tahun_fokus} · Satuan tampilan {satuan_tampilan}")

    c1, c2 = st.columns(2)
    with c1:
        with st.container(border=True):
            st.markdown(f"**Tren total ADHB vs ADHK ({satuan_tampilan})**")
            render_tren_adhb_adhk(
                total_df,
                satuan_input=snap["satuan_input"],
                satuan_tampilan=satuan_tampilan,
                desimal=desimal,
                judul_entitas=snap["wilayah"],
                key="makro_tren_total",
                adhb_col="total_adhb",
                adhk_col="total_adhk",
            )
    with c2:
        with st.container(border=True):
            st.markdown("**Pertumbuhan ekonomi riil vs inflasi implisit (%)**")
            render_yoy_dan_ihi(
                total_df,
                judul_entitas=snap["wilayah"],
                key="makro_yoy_ihi",
            )

    sek_t = sektor_df[sektor_df["tahun"] == tahun_fokus].copy()
    c3, c4 = st.columns([3, 2])
    with c3:
        with st.container(border=True):
            metrik_bar = st.segmented_control(
                "Metrik peringkat sektor",
                options=["Pangsa ADHB (%)", "YoY ADHK (%)", f"ADHB ({sat_short})", f"ADHK ({sat_short})"],
                default="Pangsa ADHB (%)",
                required=True,
                key="makro_bar_metric",
                label_visibility="collapsed",
            )
            sek_t["label_sek"] = sek_t["kode_sektor"] + " — " + sek_t["nama_sektor"]
            sek_t["adhb_skala"] = sek_t["adhb"] * faktor_tampil
            sek_t["adhk_skala"] = sek_t["adhk"] * faktor_tampil
            if metrik_bar == "Pangsa ADHB (%)":
                render_bar_horizontal(
                    sek_t,
                    label_col="label_sek",
                    value_col="pangsa_adhb_pct",
                    value_label="Pangsa (%)",
                    alt_text=f"Peringkat pangsa ADHB per sektor tahun {tahun_fokus}",
                    key="makro_bar_pangsa",
                    is_pct=True,
                )
            elif metrik_bar == "YoY ADHK (%)":
                render_bar_horizontal(
                    sek_t,
                    label_col="label_sek",
                    value_col="yoy_adhk_pct",
                    value_label="YoY ADHK (%)",
                    alt_text=f"Peringkat pertumbuhan riil YoY per sektor tahun {tahun_fokus}",
                    key="makro_bar_yoy",
                    is_pct=True,
                )
            elif metrik_bar == f"ADHB ({sat_short})":
                render_bar_horizontal(
                    sek_t,
                    label_col="label_sek",
                    value_col="adhb_skala",
                    value_label=f"ADHB ({sat_short})",
                    alt_text=f"Peringkat nilai ADHB per sektor tahun {tahun_fokus}",
                    key="makro_bar_adhb",
                    desimal=desimal,
                )
            else:
                render_bar_horizontal(
                    sek_t,
                    label_col="label_sek",
                    value_col="adhk_skala",
                    value_label=f"ADHK ({sat_short})",
                    alt_text=f"Peringkat nilai ADHK per sektor tahun {tahun_fokus}",
                    key="makro_bar_adhk",
                    desimal=desimal,
                )
    with c4:
        with st.container(border=True):
            st.markdown(f"**Struktur kelompok ekonomi ({tahun_fokus})**")
            mak_t = makro_df[makro_df["tahun"] == tahun_fokus]
            render_donut_pangsa(
                mak_t,
                label_col="kelompok_makro",
                value_col="pangsa_adhb_pct",
                alt_text=f"Struktur pangsa kelompok Primer, Sekunder, dan Tersier tahun {tahun_fokus}",
                key="makro_donut_kelompok",
            )
            st.caption(
                "**Arti struktur ekonomi:** **Primer** (pertanian & tambang) mencerminkan basis sumber daya alam; "
                "**Sekunder** (industri, energi, konstruksi) menandakan kekuatan manufaktur/nilai tambah; "
                "**Tersier** (perdagangan & jasa) mencerminkan ekonomi modern berbasis layanan dan konsumsi."
            )

    with st.container(border=True):
        st.markdown(f"**:material/scatter_plot: Peta kuadran kinerja sektor — Tipologi 4 kuadran ({tahun_fokus})**")
        st.caption(
            "Memetakan kontribusi pangsa ADHB (%) terhadap laju pertumbuhan riil YoY (%) untuk mengidentifikasi sektor penggerak utama."
        )
        quad_info = render_kuadran_sektor(
            sek_t,
            tahun_fokus=tahun_fokus,
            judul_entitas=snap["wilayah"],
            key="makro_kuadran_sektor",
        )
        if quad_info is not None:
            q_map = quad_info["kuadran"]
            qc1, qc2, qc3, qc4 = st.columns(4)
            with qc1:
                st.markdown(":green-badge[:material/rocket_launch: Unggulan]")
                st.caption("Pangsa ≥ rata-rata · YoY ≥ rata-rata — Mesin utama ekonomi: kontribusi besar & tumbuh cepat.")
                st.markdown(f"**Sektor:** {', '.join(q_map['Unggulan']) if q_map['Unggulan'] else '—'}")
            with qc2:
                st.markdown(":blue-badge[:material/trending_up: Potensial]")
                st.caption("Pangsa < rata-rata · YoY ≥ rata-rata — Bintang baru: porsi masih kecil tetapi melesat cepat.")
                st.markdown(f"**Sektor:** {', '.join(q_map['Potensial']) if q_map['Potensial'] else '—'}")
            with qc3:
                st.markdown(":orange-badge[:material/balance: Mapan]")
                st.caption("Pangsa ≥ rata-rata · YoY < rata-rata — Tulang punggung besar yang mulai melambat, perlu inovasi.")
                st.markdown(f"**Sektor:** {', '.join(q_map['Mapan']) if q_map['Mapan'] else '—'}")
            with qc4:
                st.markdown(":red-badge[:material/priority_high: Perlu Perhatian]")
                st.caption("Pangsa < rata-rata · YoY < rata-rata — Kontribusi kecil & lambat, butuh intervensi/stimulus.")
                st.markdown(
                    f"**Sektor:** {', '.join(q_map['Perlu Perhatian']) if q_map['Perlu Perhatian'] else '—'}"
                )

    render_analisis_makro(ctx, "makro")

    with st.container(border=True):
        st.markdown(f"**Tabel ringkasan makro tahunan ({satuan_tampilan})**")
        t_show = total_df.sort_values("tahun", ascending=False).copy()
        t_show["adhb_t"] = (t_show["total_adhb"] * faktor_tampil).round(desimal)
        t_show["adhk_t"] = (t_show["total_adhk"] * faktor_tampil).round(desimal)
        cols_makro = ["tahun", "adhb_t", "adhk_t", "yoy_adhb_pct", "yoy_adhk_pct", "ihi", "laju_ihi_pct", "status_angka"]
        if audit_math["has_penduduk"]:
            t_show["kapita_t"] = (t_show["pdrb_per_kapita_adhb"] * faktor_tampil).round(desimal)
            cols_makro.insert(-1, "penduduk")
            cols_makro.insert(-1, "kapita_t")
        st.dataframe(
            t_show[cols_makro],
            hide_index=True,
            alt=f"Tabel ringkasan makro PDRB tahunan {snap['wilayah']}",
            column_config={
                "tahun": st.column_config.NumberColumn("Tahun", format="%d"),
                "adhb_t": st.column_config.NumberColumn(f"ADHB ({sat_short})", format=f"%.{desimal}f"),
                "adhk_t": st.column_config.NumberColumn(f"ADHK ({sat_short})", format=f"%.{desimal}f"),
                "yoy_adhb_pct": st.column_config.NumberColumn("YoY ADHB (%)", format="%.2f%%"),
                "yoy_adhk_pct": st.column_config.NumberColumn("YoY ADHK (%)", format="%.2f%%"),
                "ihi": st.column_config.NumberColumn("IHI", format="%.2f"),
                "laju_ihi_pct": st.column_config.NumberColumn("Inflasi IHI (%)", format="%.2f%%"),
                "penduduk": st.column_config.NumberColumn("Penduduk", format="%,.0f"),
                "kapita_t": st.column_config.NumberColumn(f"PDRB/Kapita ({sat_short})", format=f"%.{desimal}f"),
                "status_angka": st.column_config.TextColumn("Status"),
            },
        )
