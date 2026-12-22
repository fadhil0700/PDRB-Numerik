"""
Komponen Visualisasi Sederhana & Konsisten berbasis Apache ECharts 6.1 (st.echarts_chart).
- Seluruh grafik menggunakan satu mesin (ECharts) agar selaras dengan tema light/dark.
- Data dikirim melalui dataset.source (DataFrame -> Arrow) sesuai praktik terbaik Streamlit 1.68.
- Seluruh grafik dilengkapi parameter alt= yang informatif untuk aksesibilitas.
"""

from __future__ import annotations

import pandas as pd
import streamlit as st

from utils.pdrb_engine import SATUAN_SINGKAT, faktor_konversi


def render_tren_adhb_adhk(
    df: pd.DataFrame,
    *,
    satuan_input: str,
    satuan_tampilan: str,
    desimal: int,
    judul_entitas: str,
    key: str,
    adhb_col: str = "adhb",
    adhk_col: str = "adhk",
    height: int = 310,
) -> None:
    """Diagram tren sederhana ADHB vs ADHK per tahun (bar + garis)."""
    if df.empty:
        st.caption("Belum ada data untuk ditampilkan pada grafik tren.")
        return

    s = df.sort_values("tahun").copy()
    faktor = faktor_konversi(satuan_input, satuan_tampilan)
    sat_short = SATUAN_SINGKAT.get(satuan_tampilan, satuan_tampilan)

    plot_df = pd.DataFrame(
        {
            "Tahun": s["tahun"].astype(str),
            f"ADHB ({sat_short})": (s[adhb_col].astype(float) * faktor).round(desimal),
            f"ADHK ({sat_short})": (s[adhk_col].astype(float) * faktor).round(desimal),
        }
    )

    col_b = f"ADHB ({sat_short})"
    col_k = f"ADHK ({sat_short})"
    fmt_num = f"%,.{desimal}f"

    spec = {
        "backgroundColor": "transparent",
        "tooltip": {"trigger": "axis", "valueFormatter": fmt_num},
        "legend": {"top": 0},
        "grid": {"left": "4%", "right": "3%", "top": 42, "bottom": 28, "containLabel": True},
        "dataset": {"source": plot_df},
        "xAxis": {"type": "category"},
        "yAxis": {"type": "value", "name": sat_short, "axisLabel": {"formatter": "compact"}},
        "series": [
            {"type": "bar", "name": col_b, "encode": {"x": "Tahun", "y": col_b}},
            {"type": "bar", "name": col_k, "encode": {"x": "Tahun", "y": col_k}},
        ],
    }

    st.echarts_chart(
        spec,
        height=height,
        key=key,
        alt=f"Perbandingan tren ADHB dan ADHK {judul_entitas} dalam satuan {satuan_tampilan}",
    )


def render_yoy_dan_ihi(
    df: pd.DataFrame,
    *,
    judul_entitas: str,
    key: str,
    height: int = 310,
) -> None:
    """Diagram pertumbuhan riil YoY ADHK (%) dibandingkan inflasi implisit IHI (%)."""
    s = df.sort_values("tahun").dropna(subset=["yoy_adhk_pct"]).copy()
    if s.empty:
        st.caption("Dibutuhkan minimal 2 tahun berurutan untuk menampilkan grafik pertumbuhan YoY.")
        return

    plot_df = pd.DataFrame(
        {
            "Tahun": s["tahun"].astype(str),
            "Pertumbuhan Riil YoY (%)": s["yoy_adhk_pct"].astype(float).round(2),
            "Inflasi Implisit IHI (%)": s["laju_ihi_pct"].astype(float).round(2)
            if "laju_ihi_pct" in s.columns
            else pd.Series([None] * len(s)),
        }
    )

    series = [
        {
            "type": "bar",
            "name": "Pertumbuhan Riil YoY (%)",
            "encode": {"x": "Tahun", "y": "Pertumbuhan Riil YoY (%)"},
            "label": {"show": True, "position": "top", "formatter": "{@Pertumbuhan Riil YoY (%)}%"},
        }
    ]
    if plot_df["Inflasi Implisit IHI (%)"].notna().any():
        series.append(
            {
                "type": "line",
                "name": "Inflasi Implisit IHI (%)",
                "encode": {"x": "Tahun", "y": "Inflasi Implisit IHI (%)"},
                "symbolSize": 7,
            }
        )

    spec = {
        "backgroundColor": "transparent",
        "tooltip": {"trigger": "axis", "valueFormatter": "%.2f%%"},
        "legend": {"top": 0},
        "grid": {"left": "4%", "right": "3%", "top": 42, "bottom": 28, "containLabel": True},
        "dataset": {"source": plot_df},
        "xAxis": {"type": "category"},
        "yAxis": {"type": "value", "name": "%", "axisLabel": {"formatter": "{value}%"}},
        "series": series,
    }

    st.echarts_chart(
        spec,
        height=height,
        key=key,
        alt=f"Laju pertumbuhan riil YoY ADHK dan inflasi implisit IHI untuk {judul_entitas}",
    )


def render_bar_horizontal(
    df: pd.DataFrame,
    *,
    label_col: str,
    value_col: str,
    value_label: str,
    alt_text: str,
    key: str,
    desimal: int = 2,
    is_pct: bool = False,
    max_label_len: int = 34,
) -> None:
    """Diagram batang horizontal sederhana untuk peringkat sektor atau subsektor."""
    s = df.dropna(subset=[value_col]).copy()
    if s.empty:
        st.caption("Tidak ada nilai yang tersedia untuk grafik ini.")
        return

    s = s.sort_values(value_col, ascending=True).reset_index(drop=True)
    s["_lbl"] = s[label_col].astype(str).map(
        lambda x: x if len(x) <= max_label_len else x[: max_label_len - 1] + "…"
    )
    plot_df = pd.DataFrame(
        {
            "Kategori": s["_lbl"],
            value_label: s[value_col].astype(float).round(desimal),
        }
    )

    fmt_tip = f"%.{desimal}f%%" if is_pct else f"%,.{desimal}f"
    n_items = len(plot_df)
    height = max(240, min(620, 64 + 30 * n_items))

    spec = {
        "backgroundColor": "transparent",
        "tooltip": {"trigger": "axis", "axisPointer": {"type": "shadow"}, "valueFormatter": fmt_tip},
        "grid": {"left": "3%", "right": "8%", "top": 18, "bottom": 26, "containLabel": True},
        "dataset": {"source": plot_df},
        "xAxis": {
            "type": "value",
            "axisLabel": {"formatter": "{value}%" if is_pct else "compact"},
        },
        "yAxis": {"type": "category"},
        "series": [
            {
                "type": "bar",
                "name": value_label,
                "encode": {"x": value_label, "y": "Kategori"},
                "label": {
                    "show": True,
                    "position": "right",
                    "formatter": f"{{@{value_label}}}%" if is_pct else f"{{@{value_label}}}",
                },
            }
        ],
    }

    st.echarts_chart(spec, height=height, key=key, alt=alt_text)


def render_donut_pangsa(
    df: pd.DataFrame,
    *,
    label_col: str,
    value_col: str,
    alt_text: str,
    key: str,
    top_n: int = 6,
    height: int = 310,
) -> None:
    """Diagram donat sederhana untuk struktur pangsa subsektor atau kelompok makro."""
    s = df.dropna(subset=[value_col]).copy()
    s = s[s[value_col] > 0].sort_values(value_col, ascending=False)
    if s.empty:
        st.caption("Tidak ada pangsa positif untuk grafik donat.")
        return

    if len(s) > top_n:
        top_part = s.head(top_n)[[label_col, value_col]].copy()
        sisa_val = float(s.iloc[top_n:][value_col].sum())
        top_part = pd.concat(
            [top_part, pd.DataFrame([{label_col: f"Lainnya ({len(s) - top_n})", value_col: sisa_val}])],
            ignore_index=True,
        )
        s = top_part

    plot_df = pd.DataFrame(
        {
            "Komponen": s[label_col].astype(str).map(lambda x: x if len(x) <= 28 else x[:27] + "…"),
            "Pangsa (%)": s[value_col].astype(float).round(2),
        }
    )

    spec = {
        "backgroundColor": "transparent",
        "tooltip": {"trigger": "item", "formatter": "{b}: {c}% ({d}%)"},
        "legend": {"bottom": 0, "type": "scroll"},
        "dataset": {"source": plot_df},
        "series": [
            {
                "type": "pie",
                "radius": ["40%", "62%"],
                "center": ["50%", "42%"],
                "encode": {"itemName": "Komponen", "value": "Pangsa (%)"},
                "label": {"formatter": "{d}%", "overflow": "none"},
                "labelLine": {"length": 10, "length2": 8},
            }
        ],
    }

    st.echarts_chart(spec, height=height, key=key, alt=alt_text)


def render_komparasi_riwayat(
    total_a: pd.DataFrame,
    total_b: pd.DataFrame,
    *,
    label_a: str,
    label_b: str,
    satuan_input_a: str,
    satuan_input_b: str,
    satuan_tampilan: str,
    desimal: int,
    key: str,
    height: int = 300,
) -> None:
    """Diagram perbandingan Total ADHB dua snapshot riwayat berdasarkan tahun."""
    fa = faktor_konversi(satuan_input_a, satuan_tampilan)
    fb = faktor_konversi(satuan_input_b, satuan_tampilan)
    sat_short = SATUAN_SINGKAT.get(satuan_tampilan, satuan_tampilan)

    a_df = total_a[["tahun", "total_adhb"]].copy()
    a_df[label_a] = (a_df["total_adhb"].astype(float) * fa).round(desimal)
    b_df = total_b[["tahun", "total_adhb"]].copy()
    b_df[label_b] = (b_df["total_adhb"].astype(float) * fb).round(desimal)

    merged = a_df[["tahun", label_a]].merge(b_df[["tahun", label_b]], on="tahun", how="outer").sort_values("tahun")
    merged["Tahun"] = merged["tahun"].astype(str)
    plot_df = merged[["Tahun", label_a, label_b]].reset_index(drop=True)

    spec = {
        "backgroundColor": "transparent",
        "tooltip": {"trigger": "axis", "valueFormatter": f"%,.{desimal}f"},
        "legend": {"top": 0},
        "grid": {"left": "4%", "right": "3%", "top": 42, "bottom": 28, "containLabel": True},
        "dataset": {"source": plot_df},
        "xAxis": {"type": "category"},
        "yAxis": {"type": "value", "name": sat_short, "axisLabel": {"formatter": "compact"}},
        "series": [
            {"type": "bar", "name": label_a, "encode": {"x": "Tahun", "y": label_a}},
            {"type": "bar", "name": label_b, "encode": {"x": "Tahun", "y": label_b}},
        ],
    }

    st.echarts_chart(
        spec,
        height=height,
        key=key,
        alt=f"Perbandingan Total ADHB antara {label_a} dan {label_b} dalam {satuan_tampilan}",
    )


def render_komparasi_sektor_grouped(
    sek_a: pd.DataFrame,
    sek_b: pd.DataFrame,
    *,
    label_a: str,
    label_b: str,
    satuan_input_a: str,
    satuan_input_b: str,
    satuan_tampilan: str,
    desimal: int,
    metrik: str = "adhb",
    key: str = "cmp_sek_grouped",
) -> None:
    """Diagram batang berdampingan (Dataset A vs Dataset B) per sektor."""
    fa = faktor_konversi(satuan_input_a, satuan_tampilan)
    fb = faktor_konversi(satuan_input_b, satuan_tampilan)
    sat_short = SATUAN_SINGKAT.get(satuan_tampilan, satuan_tampilan)

    a_sub = sek_a[["kode_sektor", "nama_sektor", "adhb", "pangsa_adhb_pct", "yoy_adhk_pct"]].copy()
    b_sub = sek_b[["kode_sektor", "nama_sektor", "adhb", "pangsa_adhb_pct", "yoy_adhk_pct"]].copy()

    merged = a_sub.merge(b_sub, on="kode_sektor", how="outer", suffixes=("_a", "_b"))
    merged["nama"] = merged["nama_sektor_a"].fillna(merged["nama_sektor_b"]).fillna(merged["kode_sektor"])
    merged["Sektor"] = merged["kode_sektor"].astype(str) + " · " + merged["nama"].astype(str).str.slice(0, 22)

    is_pct = metrik in ("pangsa_adhb_pct", "yoy_adhk_pct")
    if metrik == "adhb":
        merged[label_a] = (merged["adhb_a"].astype(float) * fa).round(desimal)
        merged[label_b] = (merged["adhb_b"].astype(float) * fb).round(desimal)
        unit_lbl = sat_short
        fmt_tip = f"%,.{desimal}f"
    elif metrik == "pangsa_adhb_pct":
        merged[label_a] = merged["pangsa_adhb_pct_a"].astype(float).round(2)
        merged[label_b] = merged["pangsa_adhb_pct_b"].astype(float).round(2)
        unit_lbl = "%"
        fmt_tip = "%.2f%%"
    else:
        merged[label_a] = merged["yoy_adhk_pct_a"].astype(float).round(2)
        merged[label_b] = merged["yoy_adhk_pct_b"].astype(float).round(2)
        unit_lbl = "%"
        fmt_tip = "%.2f%%"

    merged["_sort"] = merged[[label_a, label_b]].max(axis=1).fillna(-999)
    merged = merged.sort_values("_sort", ascending=False).head(12)
    plot_df = merged[["Sektor", label_a, label_b]].reset_index(drop=True)

    if plot_df.empty:
        st.caption("Tidak ada sektor yang dapat dibandingkan.")
        return

    spec = {
        "backgroundColor": "transparent",
        "tooltip": {"trigger": "axis", "axisPointer": {"type": "shadow"}, "valueFormatter": fmt_tip},
        "legend": {"top": 0},
        "grid": {"left": "3%", "right": "3%", "top": 42, "bottom": 62, "containLabel": True},
        "dataset": {"source": plot_df},
        "xAxis": {"type": "category", "axisLabel": {"rotate": 25, "interval": 0}},
        "yAxis": {
            "type": "value",
            "name": unit_lbl,
            "axisLabel": {"formatter": "{value}%" if is_pct else "compact"},
        },
        "series": [
            {"type": "bar", "name": label_a, "encode": {"x": "Sektor", "y": label_a}},
            {"type": "bar", "name": label_b, "encode": {"x": "Sektor", "y": label_b}},
        ],
    }

    st.echarts_chart(
        spec,
        height=370,
        key=key,
        alt=f"Perbandingan sektor antara {label_a} dan {label_b}",
    )
