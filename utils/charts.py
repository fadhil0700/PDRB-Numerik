"""
Komponen Visualisasi Sederhana & Konsisten berbasis Apache ECharts 6.1 (st.echarts_chart).
- Seluruh grafik menggunakan satu mesin (ECharts) agar selaras dengan tema light/dark dan kartu Liquid Glass.
- Data dikirim melalui dataset.source (DataFrame -> Arrow) sesuai praktik terbaik Streamlit 1.68.
- Seluruh grafik dilengkapi parameter alt= yang informatif untuk aksesibilitas.
"""

from __future__ import annotations

from typing import Any

import pandas as pd
import streamlit as st

from utils.pdrb_engine import SATUAN_SINGKAT, faktor_konversi

_CLEAN_AXIS_CHROME: dict[str, Any] = {
    "axisLine": {"show": False},
    "axisTick": {"show": False},
}


def _chart_colors() -> dict[str, str]:
    """Kembalikan palet warna teks, garis bantu, dan tooltip yang tajam sesuai tema aktif."""
    is_light = False
    try:
        theme = getattr(st.context, "theme", None)
        is_light = getattr(theme, "type", None) == "light"
    except Exception:
        is_light = False

    if is_light:
        return {
            "axis_label": "#1e293b",
            "axis_name": "#334155",
            "legend": "#0f172a",
            "data_label": "#0f172a",
            "split_line": "rgba(15, 23, 42, 0.12)",
            "tooltip_bg": "rgba(255, 255, 255, 0.94)",
            "tooltip_border": "rgba(15, 118, 110, 0.22)",
            "tooltip_text": "#0f172a",
            "tooltip_shadow": "rgba(15, 23, 42, 0.14)",
            "pointer_shadow": "rgba(15, 118, 110, 0.06)",
        }

    return {
        "axis_label": "#e2e8f0",
        "axis_name": "#cbd5e1",
        "legend": "#f1f5f9",
        "data_label": "#f8fafc",
        "split_line": "rgba(226, 232, 240, 0.16)",
        "tooltip_bg": "rgba(10, 20, 34, 0.90)",
        "tooltip_border": "rgba(255, 255, 255, 0.24)",
        "tooltip_text": "#f8fafc",
        "tooltip_shadow": "rgba(0, 0, 0, 0.28)",
        "pointer_shadow": "rgba(255, 255, 255, 0.06)",
    }


def _axis_label(c: dict[str, str], **kwargs: Any) -> dict[str, Any]:
    """Konfigurasi label sumbu dengan kontras tinggi."""
    return {
        "color": c["axis_label"],
        "fontSize": 12,
        "fontWeight": 500,
        **kwargs,
    }


def _axis_name_style(c: dict[str, str]) -> dict[str, Any]:
    """Konfigurasi gaya nama sumbu."""
    return {
        "color": c["axis_name"],
        "fontSize": 12,
        "fontWeight": 600,
    }


def _subtle_split_line(c: dict[str, str]) -> dict[str, Any]:
    """Konfigurasi garis grid putus-putus yang halus."""
    return {
        "show": True,
        "lineStyle": {"type": "dashed", "color": c["split_line"]},
    }


def _legend_top(c: dict[str, str], **kwargs: Any) -> dict[str, Any]:
    """Konfigurasi legenda kiri atas agar tidak bertabrakan dengan toolbar hover ECharts."""
    return {
        "left": 0,
        "top": 0,
        "itemGap": 16,
        "itemWidth": 12,
        "itemHeight": 10,
        "icon": "roundRect",
        "textStyle": {
            "color": c["legend"],
            "fontSize": 12,
            "fontWeight": 500,
        },
        **kwargs,
    }


def _shadow_pointer(c: dict[str, str]) -> dict[str, Any]:
    """Sorotan hover bergaya kaca lembut untuk grafik sumbu."""
    return {
        "type": "shadow",
        "shadowStyle": {"color": c["pointer_shadow"]},
    }


def _frosted_tooltip(c: dict[str, str], **kwargs: Any) -> dict[str, Any]:
    """Bangun konfigurasi tooltip frosted glass yang adaptif terhadap tema."""
    return {
        "backgroundColor": c["tooltip_bg"],
        "borderColor": c["tooltip_border"],
        "borderWidth": 1,
        "textStyle": {"color": c["tooltip_text"], "fontSize": 12},
        "extraCssText": (
            f"backdrop-filter: blur(12px); border-radius: 10px; "
            f"box-shadow: 0 8px 24px {c['tooltip_shadow']};"
        ),
        **kwargs,
    }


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
    height: int = 320,
) -> None:
    """Diagram tren ADHB (batang gradien) vs ADHK (garis halus + area) bergaya Tufte modern."""
    if df.empty:
        st.caption("Belum ada data untuk ditampilkan pada grafik tren.")
        return

    s = df.sort_values("tahun").copy()
    faktor = faktor_konversi(satuan_input, satuan_tampilan)
    sat_short = SATUAN_SINGKAT.get(satuan_tampilan, satuan_tampilan)

    col_b = f"ADHB ({sat_short})"
    col_k = f"ADHK ({sat_short})"
    plot_df = pd.DataFrame(
        {
            "Tahun": s["tahun"].astype(str),
            col_b: (s[adhb_col].astype(float) * faktor).round(desimal),
            col_k: (s[adhk_col].astype(float) * faktor).round(desimal),
        }
    )

    c = _chart_colors()
    fmt_num = f"%,.{desimal}f"
    adhb_grad = {
        "type": "linear",
        "x": 0,
        "y": 0,
        "x2": 0,
        "y2": 1,
        "colorStops": [
            {"offset": 0, "color": "#14b8a6"},
            {"offset": 1, "color": "rgba(15, 118, 110, 0.28)"},
        ],
    }
    adhk_area = {
        "type": "linear",
        "x": 0,
        "y": 0,
        "x2": 0,
        "y2": 1,
        "colorStops": [
            {"offset": 0, "color": "rgba(56, 189, 248, 0.26)"},
            {"offset": 1, "color": "rgba(56, 189, 248, 0.01)"},
        ],
    }

    spec = {
        "backgroundColor": "transparent",
        "animationDuration": 420,
        "animationEasing": "cubicOut",
        "tooltip": _frosted_tooltip(
            c,
            trigger="axis",
            axisPointer={"type": "cross", "lineStyle": {"color": c["split_line"], "type": "dashed"}},
            valueFormatter=fmt_num,
        ),
        "legend": _legend_top(c),
        "grid": {"left": "3%", "right": "4%", "top": 52, "bottom": 24, "containLabel": True},
        "dataset": {"source": plot_df},
        "xAxis": {
            "type": "category",
            **_CLEAN_AXIS_CHROME,
            "axisLabel": _axis_label(c),
        },
        "yAxis": {
            "type": "value",
            "name": sat_short,
            "nameGap": 12,
            "nameTextStyle": _axis_name_style(c),
            **_CLEAN_AXIS_CHROME,
            "splitLine": _subtle_split_line(c),
            "axisLabel": _axis_label(c, formatter="compact"),
        },
        "series": [
            {
                "type": "bar",
                "name": col_b,
                "barMaxWidth": 38,
                "itemStyle": {"borderRadius": [10, 10, 2, 2], "color": adhb_grad},
                "encode": {"x": "Tahun", "y": col_b},
                "label": {
                    "show": True,
                    "position": "top",
                    "distance": 6,
                    "color": c["data_label"],
                    "fontSize": 11,
                    "fontWeight": 600,
                },
            },
            {
                "type": "line",
                "name": col_k,
                "smooth": 0.32,
                "symbol": "circle",
                "symbolSize": 8,
                "lineStyle": {"width": 2.8, "color": "#38bdf8"},
                "itemStyle": {"color": "#38bdf8", "borderColor": "#0f172a", "borderWidth": 1.5},
                "areaStyle": {"color": adhk_area},
                "encode": {"x": "Tahun", "y": col_k},
            },
        ],
    }

    st.echarts_chart(
        spec,
        height=height,
        key=key,
        alt=f"Perbandingan tren ADHB dan ADHK {judul_entitas} dalam satuan {satuan_tampilan}",
    )
    st.caption(
        "**Cara baca grafik:** **Batang ADHB** menunjukkan nilai ekonomi pada *harga tahun berjalan* (masih dipengaruhi inflasi/kenaikan harga), "
        "sedangkan **garis ADHK** menunjukkan nilai riil pada *harga tetap tahun dasar* (murni pertumbuhan volume produksi). "
        "Semakin lebar jarak antara batang ADHB dan garis ADHK, semakin besar pengaruh kenaikan harga (inflasi) pada periode tersebut."
    )


def render_yoy_dan_ihi(
    df: pd.DataFrame,
    *,
    judul_entitas: str,
    key: str,
    height: int = 320,
) -> None:
    """Diagram kombinasi pertumbuhan riil YoY ADHK (batang gradien + garis rata-rata) vs inflasi implisit IHI (garis aksen)."""
    s = df.sort_values("tahun").dropna(subset=["yoy_adhk_pct"]).copy()
    if s.empty:
        st.caption("Dibutuhkan minimal 2 tahun berurutan untuk menampilkan grafik pertumbuhan YoY.")
        return

    col_yoy = "Pertumbuhan Riil YoY (%)"
    col_ihi = "Inflasi Implisit IHI (%)"

    has_ihi = "laju_ihi_pct" in s.columns and s["laju_ihi_pct"].notna().any()
    plot_dict: dict[str, Any] = {
        "Tahun": s["tahun"].astype(str),
        col_yoy: s["yoy_adhk_pct"].astype(float).round(2),
    }
    if has_ihi:
        plot_dict[col_ihi] = s["laju_ihi_pct"].astype(float).round(2)

    plot_df = pd.DataFrame(plot_dict)

    val_cols = [col_yoy, col_ihi] if has_ihi else [col_yoy]
    all_vals = pd.concat([plot_df[c].dropna() for c in val_cols], ignore_index=True)
    v_max = float(all_vals.max()) if not all_vals.empty else 5.0
    v_min = float(all_vals.min()) if not all_vals.empty else 0.0
    span = max(abs(v_max - min(0.0, v_min)), 1.0)
    y_max = round(max(v_max, 0.0) + max(span * 0.30, 1.4), 1)
    y_min = round(v_min - max(span * 0.24, 1.0), 1) if v_min < 0 else 0

    c = _chart_colors()
    yoy_grad = {
        "type": "linear",
        "x": 0,
        "y": 0,
        "x2": 0,
        "y2": 1,
        "colorStops": [
            {"offset": 0, "color": "#2dd4bf"},
            {"offset": 1, "color": "rgba(15, 118, 110, 0.30)"},
        ],
    }
    avg_yoy = round(float(plot_df[col_yoy].mean()), 2)

    series: list[dict[str, Any]] = [
        {
            "type": "bar",
            "name": col_yoy,
            "barMaxWidth": 36,
            "itemStyle": {"borderRadius": [10, 10, 2, 2], "color": yoy_grad},
            "encode": {"x": "Tahun", "y": col_yoy},
            "label": {
                "show": True,
                "position": "top",
                "distance": 6,
                "color": c["data_label"],
                "fontSize": 11,
                "fontWeight": 600,
                "textBorderWidth": 0,
                "formatter": f"{{@{col_yoy}}}%",
            },
            "markLine": {
                "silent": True,
                "symbol": ["none", "none"],
                "lineStyle": {"type": "dashed", "color": "rgba(45, 212, 191, 0.55)", "width": 1.3},
                "label": {
                    "formatter": f"Rata-rata YoY {avg_yoy:.2f}%",
                    "color": c["axis_name"],
                    "fontSize": 10,
                    "position": "insideEndTop",
                },
                "data": [{"yAxis": avg_yoy}],
            },
        }
    ]
    if has_ihi:
        series.append(
            {
                "type": "line",
                "name": col_ihi,
                "smooth": 0.30,
                "symbol": "circle",
                "symbolSize": 8,
                "lineStyle": {"width": 2.6, "color": "#f59e0b"},
                "itemStyle": {"color": "#f59e0b", "borderColor": "#0f172a", "borderWidth": 1.5},
                "encode": {"x": "Tahun", "y": col_ihi},
                "label": {
                    "show": True,
                    "position": "bottom",
                    "distance": 6,
                    "color": "#f59e0b",
                    "fontSize": 11,
                    "fontWeight": 600,
                    "textBorderWidth": 0,
                    "formatter": f"{{@{col_ihi}}}%",
                },
            }
        )

    spec = {
        "backgroundColor": "transparent",
        "animationDuration": 420,
        "animationEasing": "cubicOut",
        "tooltip": _frosted_tooltip(
            c,
            trigger="axis",
            axisPointer={"type": "cross", "lineStyle": {"color": c["split_line"], "type": "dashed"}},
            valueFormatter="%.2f%%",
        ),
        "legend": _legend_top(c),
        "grid": {"left": "3%", "right": "4%", "top": 52, "bottom": 24, "containLabel": True},
        "dataset": {"source": plot_df},
        "xAxis": {
            "type": "category",
            **_CLEAN_AXIS_CHROME,
            "axisLabel": _axis_label(c),
        },
        "yAxis": {
            "type": "value",
            "name": "%",
            "nameGap": 12,
            "nameTextStyle": _axis_name_style(c),
            "min": y_min,
            "max": y_max,
            **_CLEAN_AXIS_CHROME,
            "splitLine": _subtle_split_line(c),
            "axisLabel": _axis_label(c, formatter="{value}%"),
        },
        "series": series,
    }

    st.echarts_chart(
        spec,
        height=height,
        key=key,
        alt=f"Perbandingan laju pertumbuhan riil YoY ADHK dan inflasi implisit IHI untuk {judul_entitas}",
    )
    st.caption(
        "**Cara baca grafik:** **Batang Pertumbuhan Riil YoY (%)** mengukur kenaikan output ekonomi nyata dibanding tahun sebelumnya "
        "(positif = ekspansi, negatif = kontraksi, garis putus-putus = rata-rata periode). "
        "**Garis Inflasi Implisit IHI (%)** mengukur perubahan rata-rata harga produsen dari tahun ke tahun — jika inflasi implisit lebih tinggi "
        "dari pertumbuhan riil, artinya kenaikan nilai nominal lebih banyak didorong oleh naiknya harga daripada volume produksi."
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
    """Diagram batang horizontal membulat untuk peringkat sektor atau subsektor."""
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

    c = _chart_colors()
    fmt_tip = f"%.{desimal}f%%" if is_pct else f"%,.{desimal}f"
    n_items = len(plot_df)
    height = max(250, min(620, 68 + 34 * n_items))

    # Sorot item terbesar (baris terakhir karena ascending=True) dengan gradien cerah; lainnya elegan muted
    top_grad = {
        "type": "linear",
        "x": 0,
        "y": 0,
        "x2": 1,
        "y2": 0,
        "colorStops": [
            {"offset": 0, "color": "#0d9488"},
            {"offset": 1, "color": "#2dd4bf"},
        ],
    }
    mid_grad = {
        "type": "linear",
        "x": 0,
        "y": 0,
        "x2": 1,
        "y2": 0,
        "colorStops": [
            {"offset": 0, "color": "rgba(56, 189, 248, 0.35)"},
            {"offset": 1, "color": "rgba(56, 189, 248, 0.78)"},
        ],
    }
    bar_data = []
    for idx, row in plot_df.iterrows():
        is_top = idx == n_items - 1
        bar_data.append(
            {
                "value": row[value_label],
                "itemStyle": {
                    "color": top_grad if is_top else mid_grad,
                    "borderRadius": [4, 10, 10, 4],
                },
            }
        )

    spec = {
        "backgroundColor": "transparent",
        "animationDuration": 420,
        "animationEasing": "cubicOut",
        "tooltip": _frosted_tooltip(
            c,
            trigger="axis",
            axisPointer=_shadow_pointer(c),
            valueFormatter=fmt_tip,
        ),
        "grid": {"left": "2%", "right": "13%", "top": 12, "bottom": 16, "containLabel": True},
        "xAxis": {
            "type": "value",
            **_CLEAN_AXIS_CHROME,
            "splitLine": {"show": False},
            "axisLabel": {"show": False},
        },
        "yAxis": {
            "type": "category",
            "data": plot_df["Kategori"].tolist(),
            **_CLEAN_AXIS_CHROME,
            "axisLabel": _axis_label(c),
        },
        "series": [
            {
                "type": "bar",
                "name": value_label,
                "barMaxWidth": 28,
                "showBackground": True,
                "backgroundStyle": {
                    "color": c["pointer_shadow"],
                    "borderRadius": [4, 10, 10, 4],
                },
                "data": bar_data,
                "label": {
                    "show": True,
                    "position": "right",
                    "distance": 8,
                    "color": c["data_label"],
                    "fontSize": 12,
                    "fontWeight": 600,
                    "textBorderWidth": 0,
                    "formatter": "{c}%" if is_pct else "{c}",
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
    """Diagram donat cincin bersegmen untuk struktur pangsa subsektor atau kelompok makro."""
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

    c = _chart_colors()
    top_name = str(plot_df.iloc[0]["Komponen"])
    top_name_short = top_name if len(top_name) <= 18 else top_name[:17] + "…"
    top_pct = float(plot_df.iloc[0]["Pangsa (%)"])
    palette = ["#14b8a6", "#38bdf8", "#f59e0b", "#a78bfa", "#fb7185", "#34d399", "#94a3b8"]

    spec = {
        "backgroundColor": "transparent",
        "color": palette,
        "animationDuration": 480,
        "animationEasing": "cubicOut",
        "title": {
            "text": f"{top_pct:.1f}%",
            "subtext": top_name_short,
            "left": "center",
            "top": "40%",
            "textStyle": {
                "color": c["data_label"],
                "fontSize": 22,
                "fontWeight": 700,
            },
            "subtextStyle": {
                "color": c["axis_name"],
                "fontSize": 11,
                "fontWeight": 500,
            },
            "itemGap": 4,
        },
        "tooltip": _frosted_tooltip(
            c,
            trigger="item",
            formatter="{b}: {c}% ({d}%)",
        ),
        "legend": {"show": False},
        "dataset": {"source": plot_df},
        "series": [
            {
                "type": "pie",
                "radius": ["52%", "74%"],
                "center": ["50%", "50%"],
                "padAngle": 3,
                "itemStyle": {
                    "borderRadius": 8,
                    "borderWidth": 2,
                    "borderColor": "transparent",
                },
                "emphasis": {
                    "scale": True,
                    "scaleSize": 8,
                },
                "encode": {"itemName": "Komponen", "value": "Pangsa (%)"},
                "label": {
                    "formatter": "{b}\n{d}%",
                    "overflow": "truncate",
                    "color": c["data_label"],
                    "fontSize": 11,
                    "fontWeight": 600,
                    "lineHeight": 15,
                    "textBorderWidth": 0,
                },
                "labelLine": {
                    "length": 12,
                    "length2": 10,
                    "smooth": True,
                    "lineStyle": {"color": c["axis_name"], "width": 1.2},
                },
            }
        ],
    }

    st.echarts_chart(spec, height=height, key=key, alt=alt_text)


def render_kuadran_sektor(
    sek_df: pd.DataFrame,
    *,
    tahun_fokus: int,
    judul_entitas: str,
    key: str,
    height: int = 380,
) -> dict[str, Any] | None:
    """Peta kuadran kinerja sektor (Pangsa ADHB % vs Pertumbuhan Riil YoY %) dengan 4 tipologi."""
    s = sek_df.dropna(subset=["pangsa_adhb_pct", "yoy_adhk_pct"]).copy()
    if s.empty:
        st.caption(
            "Dibutuhkan minimal 2 tahun berurutan untuk menampilkan peta kuadran pertumbuhan vs pangsa sektor."
        )
        return None

    avg_pangsa = round(float(s["pangsa_adhb_pct"].mean()), 2)
    avg_yoy = round(float(s["yoy_adhk_pct"].mean()), 2)

    def _klasifikasi(row: pd.Series) -> str:
        hi_share = float(row["pangsa_adhb_pct"]) >= avg_pangsa
        hi_growth = float(row["yoy_adhk_pct"]) >= avg_yoy
        if hi_share and hi_growth:
            return "Unggulan"
        if (not hi_share) and hi_growth:
            return "Potensial"
        if hi_share and (not hi_growth):
            return "Mapan"
        return "Perlu Perhatian"

    s["Kuadran"] = s.apply(_klasifikasi, axis=1)

    plot_df = pd.DataFrame(
        {
            "Kode": s["kode_sektor"].astype(str),
            "Sektor": s["nama_sektor"].astype(str),
            "Pangsa ADHB (%)": s["pangsa_adhb_pct"].astype(float).round(2),
            "Pertumbuhan YoY (%)": s["yoy_adhk_pct"].astype(float).round(2),
            "Kuadran": s["Kuadran"],
        }
    ).reset_index(drop=True)

    kuadran_meta = [
        ("Unggulan", "#10B981", "rgba(16, 185, 129, 0.55)"),
        ("Potensial", "#38BDF8", "rgba(56, 189, 248, 0.55)"),
        ("Mapan", "#F59E0B", "rgba(245, 158, 11, 0.55)"),
        ("Perlu Perhatian", "#F43F5E", "rgba(244, 63, 94, 0.55)"),
    ]

    c = _chart_colors()
    datasets: list[dict[str, Any]] = [{"source": plot_df}]
    series: list[dict[str, Any]] = []
    kuadran_codes: dict[str, list[str]] = {}

    mark_line_spec: dict[str, Any] = {
        "silent": True,
        "symbol": ["none", "none"],
        "lineStyle": {"type": "dashed", "width": 1.4, "color": c["axis_name"], "opacity": 0.65},
        "label": {
            "color": c["axis_name"],
            "fontSize": 11,
            "fontWeight": 600,
            "textBorderWidth": 0,
        },
        "data": [
            {
                "xAxis": avg_pangsa,
                "label": {
                    "formatter": f"Rata-rata pangsa {avg_pangsa:.2f}%",
                    "position": "insideEndTop",
                    "distance": [0, 6],
                },
            },
            {
                "yAxis": avg_yoy,
                "label": {
                    "formatter": f"Rata-rata YoY {avg_yoy:.2f}%",
                    "position": "insideEndTop",
                },
            },
        ],
    }

    mark_line_attached = False
    for idx, (q_name, color_hex, glow_rgba) in enumerate(kuadran_meta, start=1):
        codes = (
            plot_df.loc[plot_df["Kuadran"] == q_name]
            .sort_values("Pangsa ADHB (%)", ascending=False)["Kode"]
            .tolist()
        )
        kuadran_codes[q_name] = codes
        datasets.append(
            {
                "transform": {
                    "type": "filter",
                    "config": {"dimension": "Kuadran", "=": q_name},
                }
            }
        )
        s_item: dict[str, Any] = {
            "type": "scatter",
            "name": q_name,
            "datasetIndex": idx,
            "symbolSize": 16,
            "encode": {
                "x": "Pangsa ADHB (%)",
                "y": "Pertumbuhan YoY (%)",
            },
            "itemStyle": {
                "color": color_hex,
                "shadowBlur": 14,
                "shadowColor": glow_rgba,
                "borderColor": "rgba(255, 255, 255, 0.70)",
                "borderWidth": 1.5,
            },
            "emphasis": {
                "scale": 1.35,
            },
            "label": {
                "show": True,
                "position": "top",
                "distance": 7,
                "formatter": "{@Kode}",
                "color": c["data_label"],
                "fontSize": 11,
                "fontWeight": 600,
                "textBorderWidth": 0,
            },
            "labelLayout": {
                "hideOverlap": False,
                "moveOverlap": "shiftY",
            },
        }
        if not mark_line_attached and codes:
            s_item["markLine"] = mark_line_spec
            mark_line_attached = True
        series.append(s_item)

    if not mark_line_attached and series:
        series[0]["markLine"] = mark_line_spec

    x_vals = plot_df["Pangsa ADHB (%)"].astype(float)
    use_log_x = bool((x_vals > 0).all() and float(x_vals.max()) >= 20.0 and float(x_vals.min()) < 2.0)
    x_min_log = 0.03 if float(x_vals.min()) < 0.1 else 0.1
    x_max = round(max(float(x_vals.max()), avg_pangsa) * 1.15 + 1.0, 1)

    y_max_raw = float(plot_df["Pertumbuhan YoY (%)"].max())
    y_min_raw = float(plot_df["Pertumbuhan YoY (%)"].min())
    y_span = max(y_max_raw - y_min_raw, 2.0)
    y_max = round(y_max_raw + max(y_span * 0.24, 1.2), 1)
    y_min = round(y_min_raw - max(y_span * 0.20, 1.0), 1)

    x_axis_spec: dict[str, Any] = {
        "type": "log" if use_log_x else "value",
        "name": "Pangsa ADHB (% · skala log)" if use_log_x else "Pangsa ADHB (%)",
        "nameLocation": "middle",
        "nameGap": 28,
        "nameTextStyle": _axis_name_style(c),
        "min": x_min_log if use_log_x else 0,
        "max": 100 if use_log_x else x_max,
        **_CLEAN_AXIS_CHROME,
        "splitLine": {"show": False},
        "axisLabel": _axis_label(c, formatter="{value}%"),
    }

    spec = {
        "backgroundColor": "transparent",
        "animationDuration": 450,
        "animationEasing": "cubicOut",
        "tooltip": _frosted_tooltip(
            c,
            trigger="item",
            formatter=(
                "<b>{@Kode} · {@Sektor}</b><br/>"
                "Kuadran: {@Kuadran}<br/>"
                "Pangsa ADHB: {@Pangsa ADHB (%)}%<br/>"
                "Pertumbuhan YoY: {@Pertumbuhan YoY (%)}%"
            ),
        ),
        "legend": _legend_top(c, icon="circle"),
        "grid": {"left": "4%", "right": "5%", "top": 52, "bottom": 40, "containLabel": True},
        "dataZoom": [
            {"type": "inside", "xAxisIndex": 0},
            {"type": "inside", "yAxisIndex": 0},
        ],
        "dataset": datasets,
        "xAxis": x_axis_spec,
        "yAxis": {
            "type": "value",
            "name": "YoY ADHK (%)",
            "nameGap": 12,
            "nameTextStyle": _axis_name_style(c),
            "min": y_min,
            "max": y_max,
            **_CLEAN_AXIS_CHROME,
            "splitLine": _subtle_split_line(c),
            "axisLabel": _axis_label(c, formatter="{value}%"),
        },
        "series": series,
    }

    st.echarts_chart(
        spec,
        height=height,
        key=key,
        alt=(
            f"Peta kuadran kinerja sektor {judul_entitas} tahun {tahun_fokus} "
            f"memetakan pangsa ADHB terhadap pertumbuhan riil YoY"
        ),
    )

    return {
        "avg_pangsa": avg_pangsa,
        "avg_yoy": avg_yoy,
        "kuadran": kuadran_codes,
    }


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

    c = _chart_colors()
    bar_style = {"borderRadius": [8, 8, 0, 0]}

    spec = {
        "backgroundColor": "transparent",
        "tooltip": _frosted_tooltip(
            c,
            trigger="axis",
            axisPointer=_shadow_pointer(c),
            valueFormatter=f"%,.{desimal}f",
        ),
        "legend": _legend_top(c),
        "grid": {"left": "3%", "right": "3%", "top": 48, "bottom": 24, "containLabel": True},
        "dataset": {"source": plot_df},
        "xAxis": {
            "type": "category",
            **_CLEAN_AXIS_CHROME,
            "axisLabel": _axis_label(c),
        },
        "yAxis": {
            "type": "value",
            "name": sat_short,
            "nameGap": 12,
            "nameTextStyle": _axis_name_style(c),
            **_CLEAN_AXIS_CHROME,
            "splitLine": _subtle_split_line(c),
            "axisLabel": _axis_label(c, formatter="compact"),
        },
        "series": [
            {
                "type": "bar",
                "name": label_a,
                "barMaxWidth": 36,
                "barGap": "20%",
                "itemStyle": bar_style,
                "encode": {"x": "Tahun", "y": label_a},
            },
            {
                "type": "bar",
                "name": label_b,
                "barMaxWidth": 36,
                "barGap": "20%",
                "itemStyle": bar_style,
                "encode": {"x": "Tahun", "y": label_b},
            },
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
    merged = merged.sort_values("_sort", ascending=False).head(12).iloc[::-1]
    plot_df = merged[["Sektor", label_a, label_b]].reset_index(drop=True)

    if plot_df.empty:
        st.caption("Tidak ada sektor yang dapat dibandingkan.")
        return

    c = _chart_colors()
    grad_a = {
        "type": "linear",
        "x": 0,
        "y": 0,
        "x2": 1,
        "y2": 0,
        "colorStops": [
            {"offset": 0, "color": "rgba(15, 118, 110, 0.55)"},
            {"offset": 1, "color": "#2dd4bf"},
        ],
    }
    grad_b = {
        "type": "linear",
        "x": 0,
        "y": 0,
        "x2": 1,
        "y2": 0,
        "colorStops": [
            {"offset": 0, "color": "rgba(37, 99, 235, 0.55)"},
            {"offset": 1, "color": "#60a5fa"},
        ],
    }

    spec = {
        "backgroundColor": "transparent",
        "animationDuration": 420,
        "animationEasing": "cubicOut",
        "tooltip": _frosted_tooltip(
            c,
            trigger="axis",
            axisPointer=_shadow_pointer(c),
            valueFormatter=fmt_tip,
        ),
        "legend": _legend_top(c),
        "grid": {"left": "2%", "right": "10%", "top": 46, "bottom": 16, "containLabel": True},
        "dataset": {"source": plot_df},
        "xAxis": {
            "type": "value",
            "name": unit_lbl,
            "nameGap": 8,
            "nameTextStyle": _axis_name_style(c),
            **_CLEAN_AXIS_CHROME,
            "splitLine": {"show": False},
            "axisLabel": _axis_label(c, formatter="{value}%" if is_pct else "compact"),
        },
        "yAxis": {
            "type": "category",
            **_CLEAN_AXIS_CHROME,
            "axisLabel": _axis_label(c),
        },
        "series": [
            {
                "type": "bar",
                "name": label_a,
                "barMaxWidth": 14,
                "barGap": "20%",
                "itemStyle": {"borderRadius": [3, 8, 8, 3], "color": grad_a},
                "encode": {"x": label_a, "y": "Sektor"},
            },
            {
                "type": "bar",
                "name": label_b,
                "barMaxWidth": 14,
                "barGap": "20%",
                "itemStyle": {"borderRadius": [3, 8, 8, 3], "color": grad_b},
                "encode": {"x": label_b, "y": "Sektor"},
            },
        ],
    }

    st.echarts_chart(
        spec,
        height=max(380, 60 + 36 * len(plot_df)),
        key=key,
        alt=f"Perbandingan sektor antara {label_a} dan {label_b}",
    )
