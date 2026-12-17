"""KriyaTrack — Dashboard Analitik UMKM Chiessewby (Tim A26-CS288, Asah 2026)."""

from __future__ import annotations

import io
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st

from icons import (
    brand_badge_svg,
    brand_logo_svg,
    build_favicon_image,
    get_palette,
    icon_img_tag,
    inject_kriyatrack_theme,
    render_banner,
    render_kpi_card,
    render_section_header,
)
from utils.wrangling import (
    compute_association_rules,
    compute_cart_personas,
    compute_forecast_6m,
    compute_pareto_table,
    detect_col,
    generate_demo_dataset,
    read_tabular_file,
    standardize_dataframe,
    try_load_local_dataset,
    try_load_local_forecast,
    try_load_local_rules,
)


# ---------------------------------------------------------------------------
# 1. Konfigurasi Halaman, State Tema (Light / Dark), & CSS Responsif Lintas Rasio
# ---------------------------------------------------------------------------
def is_embed_mode() -> bool:
    return str(st.query_params.get("embed", "false")).lower() == "true"


def init_theme_state() -> bool:
    if "dark_mode" not in st.session_state:
        theme_param = str(st.query_params.get("theme", "")).lower()
        st.session_state["dark_mode"] = theme_param == "dark"
    # Sinkronkan key toggle sebelum widget dirender agar tidak memicu rerun ganda
    if "dark_mode_toggle" not in st.session_state:
        st.session_state["dark_mode_toggle"] = bool(st.session_state["dark_mode"])
    return bool(st.session_state["dark_mode"])


def _on_sidebar_toggle_change() -> None:
    st.session_state["dark_mode"] = bool(st.session_state.get("dark_mode_toggle", False))


def _flip_theme() -> None:
    new_val = not bool(st.session_state.get("dark_mode", False))
    st.session_state["dark_mode"] = new_val
    st.session_state["dark_mode_toggle"] = new_val


def mark_layout_row(marker_class: str) -> None:
    """Penanda DOM tak terlihat (0 tinggi) untuk target grid responsif via CSS :has()."""
    st.markdown(f'<span class="kt-marker {marker_class}" aria-hidden="true"></span>', unsafe_allow_html=True)


def inject_ui_overrides(dark_mode: bool, embed: bool) -> None:
    """Override CSS agar responsif di semua perangkat/rasio, bebas dimming, dan kontras tinggi."""
    pal = get_palette(dark_mode)
    if dark_mode:
        canvas_bg = "#0A1410"
        sidebar_bg = "#102019"
        dropzone_bg = "#14271F"
        input_bg = "#13261E"
        popover_bg = "#13261E"
        option_hover = "#1F4434"
        btn_bg = "#1F4D3A"
        btn_bg_hover = "#2A664D"
        btn_text = "#ECFDF5"
        sec_btn_bg = "#14271F"
        sec_btn_bg_hover = "#1E3A2E"
        sec_btn_text = "#ECFDF5"
        chart_title = "#ECFDF5"
        chart_text = "#C3D6CC"
        nav_active = "#56B88A"
        nav_inactive = "#9CB2A7"
        border_line = "rgba(148, 210, 178, 0.22)"
        sidebar_shadow = "4px 0 18px rgba(0, 0, 0, 0.30)"
        alert_info_bg = "#122820"
        alert_info_border = "#3E9B72"
        alert_warn_bg = "#2B2210"
        alert_warn_border = "#D99A2B"
        alert_err_bg = "#2D1619"
        alert_err_border = "#D9535F"
        alert_ok_bg = "#122B1E"
        alert_ok_border = "#56B88A"
        alert_text = "#ECFDF5"
        code_bg = "rgba(86, 184, 138, 0.16)"
    else:
        canvas_bg = "#F3F7F4"
        sidebar_bg = "#FFFFFF"
        dropzone_bg = "#F6FAF7"
        input_bg = "#FFFFFF"
        popover_bg = "#FFFFFF"
        option_hover = "#E6F1EB"
        btn_bg = "#173324"
        btn_bg_hover = "#234C36"
        btn_text = "#FFFFFF"
        sec_btn_bg = "#FFFFFF"
        sec_btn_bg_hover = "#E9F2ED"
        sec_btn_text = "#173324"
        chart_title = "#122B1E"
        chart_text = "#3C5549"
        nav_active = "#173324"
        nav_inactive = "#526B5F"
        border_line = "rgba(23, 51, 36, 0.16)"
        sidebar_shadow = "2px 0 12px rgba(15, 41, 30, 0.06)"
        alert_info_bg = "#EAF4EE"
        alert_info_border = "#2E7D5B"
        alert_warn_bg = "#FEF6E6"
        alert_warn_border = "#D97706"
        alert_err_bg = "#FDECEC"
        alert_err_border = "#DC2626"
        alert_ok_bg = "#E7F6EE"
        alert_ok_border = "#1E7E50"
        alert_text = "#122B1E"
        code_bg = "rgba(23, 51, 36, 0.08)"

    top_pad = "clamp(0.75rem, 2vw, 1.25rem)" if embed else "clamp(3.3rem, 5vh, 3.85rem)"
    side_pad = "clamp(0.75rem, 2.2vw, 2.2rem)"
    max_content_w = "100%" if embed else "1560px"

    st.markdown(
        f"""
        <style>
        /* 0. Container Query & fluida lintas rasio (Desktop, Ultrawide, Tablet, Mobile, Embed) */
        *, *::before, *::after {{
            box-sizing: border-box;
        }}
        html,
        body,
        .stApp,
        [data-testid="stAppViewContainer"],
        [data-testid="stMain"] {{
            overflow-x: clip !important;
            max-width: 100vw !important;
        }}

        /* 1. Ruang aman header atas agar logo K & tombol ganti tema tidak terpotong */
        [data-testid="stDecoration"] {{
            display: none !important;
        }}
        header[data-testid="stHeader"] {{
            background: transparent !important;
            height: 3rem !important;
            z-index: 999 !important;
        }}
        [data-testid="stMainBlockContainer"],
        .main .block-container,
        .block-container {{
            padding-top: {top_pad} !important;
            padding-bottom: clamp(1.5rem, 3vw, 2.5rem) !important;
            padding-left: {side_pad} !important;
            padding-right: {side_pad} !important;
            margin-top: 0 !important;
            margin-left: auto !important;
            margin-right: auto !important;
            width: 100% !important;
            max-width: {max_content_w} !important;
            container-type: inline-size;
            container-name: kt-main;
        }}
        [data-testid="stExpandSidebarButton"],
        [data-testid="collapsedControl"],
        [data-testid="stSidebarCollapseButton"] button {{
            color: {pal["text"]} !important;
        }}
        [data-testid="stExpandSidebarButton"] svg,
        [data-testid="collapsedControl"] svg,
        [data-testid="stSidebarCollapseButton"] svg {{
            color: {pal["text"]} !important;
            fill: currentColor !important;
        }}

        /* Sembunyikan penanda layout tak terlihat tanpa menambah jarak vertikal */
        [data-testid="stElementContainer"]:has(.kt-marker),
        div[data-testid="element-container"]:has(.kt-marker) {{
            display: none !important;
            margin: 0 !important;
            padding: 0 !important;
            height: 0 !important;
        }}

        /* 2. Matikan efek meredup (stale dimming) & flash saat ganti tema */
        html,
        body,
        .stApp,
        [data-testid="stAppViewContainer"],
        [data-testid="stMain"],
        .main,
        [data-testid="stAppViewBlockContainer"] {{
            background-color: {canvas_bg} !important;
            color: {pal["text"]} !important;
            transition: none !important;
        }}
        [data-stale="true"],
        .stApp [data-stale="true"],
        div[data-testid="stElementContainer"][data-stale="true"],
        div[data-testid="stVerticalBlock"][data-stale="true"],
        [data-testid="stAppViewContainer"] [data-stale="true"],
        [data-testid="stPlotlyChart"][data-stale="true"],
        [data-testid="stDataFrame"][data-stale="true"] {{
            opacity: 1 !important;
            filter: none !important;
            transition: none !important;
        }}

        /* 3. Pisahkan sidebar dari background utama & aman di layar sentuh sempit */
        section[data-testid="stSidebar"] {{
            background-color: {sidebar_bg} !important;
            border-right: 1px solid {border_line} !important;
            box-shadow: {sidebar_shadow} !important;
            transition: none !important;
        }}
        section[data-testid="stSidebar"] > div:first-child,
        [data-testid="stSidebarContent"] {{
            background-color: {sidebar_bg} !important;
        }}
        section[data-testid="stSidebar"] [data-testid="stWidgetLabel"] p,
        section[data-testid="stSidebar"] [data-testid="stFileUploader"] label p {{
            color: {pal["text"]} !important;
            font-weight: 600 !important;
        }}

        /* Hilangkan border kotak kaku di sekitar st.toggle sidebar */
        section[data-testid="stSidebar"] [data-testid="stToggle"],
        section[data-testid="stSidebar"] [data-testid="stToggle"] > label,
        section[data-testid="stSidebar"] [data-testid="stToggle"] label[data-baseweb="checkbox"],
        section[data-testid="stSidebar"] label[data-baseweb="checkbox"] {{
            border: none !important;
            background: transparent !important;
            box-shadow: none !important;
            padding-left: 0 !important;
            padding-right: 0 !important;
        }}
        section[data-testid="stSidebar"] [data-testid="stToggle"] p {{
            color: {pal["text"]} !important;
        }}

        /* Tombol Upload di file uploader kontras tinggi & teks ekstensi tidak terpotong */
        [data-testid="stFileUploaderDropzone"] {{
            background-color: {dropzone_bg} !important;
            border: 1px dashed {border_line} !important;
            border-radius: 10px !important;
        }}
        .stApp [data-testid="stFileUploaderDropzone"] button,
        .stApp [data-testid="stFileUploaderDropzone"] [data-testid^="stBaseButton"] {{
            background-color: {btn_bg} !important;
            color: {btn_text} !important;
            border: 1px solid {border_line} !important;
            font-weight: 600 !important;
            box-shadow: none !important;
        }}
        .stApp [data-testid="stFileUploaderDropzone"] button:hover,
        .stApp [data-testid="stFileUploaderDropzone"] [data-testid^="stBaseButton"]:hover {{
            background-color: {btn_bg_hover} !important;
            color: {btn_text} !important;
        }}
        .stApp [data-testid="stFileUploaderDropzone"] button *,
        .stApp [data-testid="stFileUploaderDropzone"] button [data-testid="stMarkdownContainer"] p,
        .stApp [data-testid="stFileUploaderDropzone"] button span,
        .stApp [data-testid="stFileUploaderDropzone"] button div,
        .stApp [data-testid="stFileUploaderDropzone"] button p {{
            color: {btn_text} !important;
        }}
        .stApp [data-testid="stFileUploaderDropzone"] button svg {{
            color: {btn_text} !important;
            fill: {btn_text} !important;
        }}
        .stApp [data-testid="stFileUploaderDropzone"] button svg[fill="none"] {{
            fill: none !important;
            stroke: {btn_text} !important;
        }}
        [data-testid="stFileUploaderDropzoneInstructions"] small,
        [data-testid="stFileUploaderDropzone"] small,
        [data-testid="stFileUploaderDropzoneInstructions"] span {{
            color: {pal["text_muted"]} !important;
            white-space: normal !important;
            word-break: break-word !important;
            overflow-wrap: anywhere !important;
            text-overflow: clip !important;
            overflow: visible !important;
            line-height: 1.35 !important;
        }}

        /* 4. FIX tombol download & tombol biasa agar teks p/span/div/svg selalu kontras */
        .stApp [data-testid="stDownloadButton"] button,
        .stApp [data-testid="stDownloadButton"] a {{
            background-color: {btn_bg} !important;
            color: {btn_text} !important;
            border: 1px solid {border_line} !important;
            border-radius: 8px !important;
            font-weight: 600 !important;
            max-width: 100% !important;
            white-space: normal !important;
        }}
        .stApp [data-testid="stDownloadButton"] button:hover,
        .stApp [data-testid="stDownloadButton"] button:focus,
        .stApp [data-testid="stDownloadButton"] button:active,
        .stApp [data-testid="stDownloadButton"] a:hover {{
            background-color: {btn_bg_hover} !important;
            color: {btn_text} !important;
        }}
        .stApp [data-testid="stDownloadButton"] button *,
        .stApp [data-testid="stDownloadButton"] button [data-testid="stMarkdownContainer"] p,
        .stApp [data-testid="stDownloadButton"] button span,
        .stApp [data-testid="stDownloadButton"] button div,
        .stApp [data-testid="stDownloadButton"] button p,
        .stApp [data-testid="stDownloadButton"] a *,
        .stApp [data-testid="stDownloadButton"] a p {{
            color: {btn_text} !important;
        }}
        .stApp [data-testid="stDownloadButton"] button svg,
        .stApp [data-testid="stDownloadButton"] a svg {{
            color: {btn_text} !important;
            fill: {btn_text} !important;
        }}
        .stApp [data-testid="stDownloadButton"] button svg[fill="none"],
        .stApp [data-testid="stDownloadButton"] a svg[fill="none"] {{
            fill: none !important;
            stroke: {btn_text} !important;
        }}

        .stApp [data-testid="stMain"] [data-testid="stButton"] button {{
            background-color: {sec_btn_bg} !important;
            color: {sec_btn_text} !important;
            border: 1px solid {border_line} !important;
            border-radius: 8px !important;
            font-weight: 600 !important;
            min-height: 40px !important;
            white-space: nowrap !important;
        }}
        .stApp [data-testid="stMain"] [data-testid="stButton"] button:hover,
        .stApp [data-testid="stMain"] [data-testid="stButton"] button:focus,
        .stApp [data-testid="stMain"] [data-testid="stButton"] button:active {{
            background-color: {sec_btn_bg_hover} !important;
            color: {sec_btn_text} !important;
        }}
        .stApp [data-testid="stMain"] [data-testid="stButton"] button *,
        .stApp [data-testid="stMain"] [data-testid="stButton"] button [data-testid="stMarkdownContainer"] p,
        .stApp [data-testid="stMain"] [data-testid="stButton"] button span,
        .stApp [data-testid="stMain"] [data-testid="stButton"] button div,
        .stApp [data-testid="stMain"] [data-testid="stButton"] button p {{
            color: {sec_btn_text} !important;
        }}

        /* 5. FIX kotak st.info / st.warning / st.error / st.success di kedua tema */
        .stApp [data-testid="stAlertContainer"],
        .stApp [data-testid="stNotification"],
        .stApp div[data-baseweb="notification"],
        .stApp div[role="alert"] {{
            background-color: {alert_info_bg} !important;
            border: 1px solid {alert_info_border} !important;
            border-left: 4px solid {alert_info_border} !important;
            border-radius: 10px !important;
            color: {alert_text} !important;
        }}
        .stApp [data-testid="stAlertContainer"]:has([data-testid="stAlertContentWarning"]),
        .stApp div[data-baseweb="notification"]:has([data-testid="stAlertContentWarning"]),
        .stApp div[role="alert"]:has([data-testid="stAlertContentWarning"]) {{
            background-color: {alert_warn_bg} !important;
            border-color: {alert_warn_border} !important;
            border-left-color: {alert_warn_border} !important;
        }}
        .stApp [data-testid="stAlertContainer"]:has([data-testid="stAlertContentError"]),
        .stApp div[data-baseweb="notification"]:has([data-testid="stAlertContentError"]),
        .stApp div[role="alert"]:has([data-testid="stAlertContentError"]) {{
            background-color: {alert_err_bg} !important;
            border-color: {alert_err_border} !important;
            border-left-color: {alert_err_border} !important;
        }}
        .stApp [data-testid="stAlertContainer"]:has([data-testid="stAlertContentSuccess"]),
        .stApp div[data-baseweb="notification"]:has([data-testid="stAlertContentSuccess"]),
        .stApp div[role="alert"]:has([data-testid="stAlertContentSuccess"]) {{
            background-color: {alert_ok_bg} !important;
            border-color: {alert_ok_border} !important;
            border-left-color: {alert_ok_border} !important;
        }}
        .stApp [data-testid="stAlertContainer"] *,
        .stApp [data-testid="stAlert"] [data-testid="stMarkdownContainer"] p,
        .stApp [data-testid="stNotification"] *,
        .stApp div[data-baseweb="notification"] *,
        .stApp div[role="alert"] * {{
            color: {alert_text} !important;
            overflow-wrap: anywhere !important;
        }}
        .stApp [data-testid="stAlertContainer"] svg,
        .stApp [data-testid="stNotification"] svg,
        .stApp div[data-baseweb="notification"] svg,
        .stApp div[role="alert"] svg {{
            color: {alert_text} !important;
            fill: {alert_text} !important;
        }}
        .stApp [data-testid="stAlertContainer"] svg[fill="none"],
        .stApp div[role="alert"] svg[fill="none"] {{
            fill: none !important;
            stroke: {alert_text} !important;
        }}
        .stApp [data-testid="stAlertContainer"] code,
        .stApp div[role="alert"] code {{
            background-color: {code_bg} !important;
            color: {alert_text} !important;
            border-radius: 4px !important;
            padding: 1px 5px !important;
            word-break: break-word !important;
        }}

        /* 6. FIX selectbox, multiselect, & dropdown popover */
        div[data-baseweb="select"] > div {{
            background-color: {input_bg} !important;
            border: 1px solid {border_line} !important;
            color: {pal["text"]} !important;
            border-radius: 8px !important;
        }}
        div[data-baseweb="select"] div,
        div[data-baseweb="select"] span,
        div[data-baseweb="select"] input {{
            color: {pal["text"]} !important;
            -webkit-text-fill-color: {pal["text"]} !important;
            caret-color: {pal["text"]} !important;
        }}
        div[data-baseweb="select"] svg {{
            color: {pal["text"]} !important;
            fill: {pal["text"]} !important;
        }}
        div[data-baseweb="select"] svg[fill="none"] {{
            fill: none !important;
            stroke: {pal["text"]} !important;
        }}
        div[data-baseweb="select"] [data-baseweb="tag"] {{
            background-color: {btn_bg} !important;
            border-radius: 6px !important;
        }}
        div[data-baseweb="select"] [data-baseweb="tag"] span,
        div[data-baseweb="select"] [data-baseweb="tag"] svg {{
            color: {btn_text} !important;
            fill: {btn_text} !important;
            -webkit-text-fill-color: {btn_text} !important;
        }}
        div[data-baseweb="select"] [data-baseweb="tag"] svg[fill="none"] {{
            fill: none !important;
            stroke: {btn_text} !important;
        }}
        div[data-baseweb="popover"],
        div[data-baseweb="popover"] > div,
        div[data-baseweb="menu"],
        ul[role="listbox"] {{
            background-color: {popover_bg} !important;
            color: {pal["text"]} !important;
            border-color: {border_line} !important;
        }}
        ul[role="listbox"] li[role="option"],
        div[data-baseweb="menu"] li[role="option"] {{
            background-color: {popover_bg} !important;
            color: {pal["text"]} !important;
        }}
        ul[role="listbox"] li[role="option"] *,
        div[data-baseweb="menu"] li[role="option"] * {{
            color: {pal["text"]} !important;
        }}
        ul[role="listbox"] li[role="option"]:hover,
        ul[role="listbox"] li[role="option"][aria-selected="true"],
        div[data-baseweb="menu"] li[role="option"]:hover {{
            background-color: {option_hover} !important;
            color: {pal["text"]} !important;
        }}

        /* 7. Label widget, slider, caption, kartu info, & fluida SVG / tabel */
        .stApp [data-testid="stMain"] [data-testid="stWidgetLabel"] p,
        .stApp [data-testid="stThumbValue"],
        .stApp [data-testid="stTickBarMin"],
        .stApp [data-testid="stTickBarMax"] {{
            color: {pal["text"]} !important;
        }}
        .stApp [data-testid="stCaptionContainer"],
        .stApp [data-testid="stCaptionContainer"] p {{
            color: {pal["text_muted"]} !important;
            line-height: 1.45 !important;
        }}
        .kt-info-card {{
            color: {pal["text"]} !important;
            max-width: 100% !important;
            overflow-wrap: anywhere !important;
        }}
        .kt-brand-wrap {{
            display: flex;
            align-items: center;
            max-width: 100%;
        }}
        .kt-brand-wrap svg {{
            max-width: 100% !important;
            height: auto !important;
            max-height: 38px !important;
        }}
        [data-testid="stPlotlyChart"],
        [data-testid="stPlotlyChart"] > div,
        .js-plotly-plot,
        .plot-container,
        .svg-container {{
            max-width: 100% !important;
        }}
        [data-testid="stDataFrame"] {{
            max-width: 100% !important;
            -webkit-overflow-scrolling: touch !important;
        }}

        /* 8. Navigasi tab tunggal (st.radio horizontal + scroll sentuh di layar kecil) */
        [data-testid="stMain"] [data-testid="stRadio"] > div[role="radiogroup"] {{
            display: flex !important;
            flex-direction: row !important;
            flex-wrap: nowrap !important;
            gap: 4px clamp(14px, 2vw, 24px) !important;
            border-bottom: 1px solid {border_line} !important;
            padding-bottom: 0 !important;
            margin-bottom: 14px !important;
            background: transparent !important;
            overflow-x: auto !important;
            overflow-y: hidden !important;
            -webkit-overflow-scrolling: touch !important;
            scrollbar-width: none !important;
        }}
        [data-testid="stMain"] [data-testid="stRadio"] > div[role="radiogroup"]::-webkit-scrollbar {{
            display: none !important;
        }}
        [data-testid="stMain"] [data-testid="stRadio"] label[data-baseweb="radio"] {{
            background: transparent !important;
            border: none !important;
            border-bottom: 2.5px solid transparent !important;
            border-radius: 0 !important;
            padding: 9px 4px 10px 4px !important;
            margin: 0 !important;
            cursor: pointer !important;
            box-shadow: none !important;
            flex: 0 0 auto !important;
        }}
        [data-testid="stMain"] [data-testid="stRadio"] label[data-baseweb="radio"] > div:first-child {{
            position: absolute !important;
            width: 0 !important;
            height: 0 !important;
            overflow: hidden !important;
            opacity: 0 !important;
            margin: 0 !important;
            padding: 0 !important;
        }}
        [data-testid="stMain"] [data-testid="stRadio"] label[data-baseweb="radio"] p {{
            color: {nav_inactive} !important;
            font-size: clamp(0.80rem, 1.05vw, 0.89rem) !important;
            font-weight: 500 !important;
            margin: 0 !important;
            white-space: nowrap !important;
        }}
        [data-testid="stMain"] [data-testid="stRadio"] label[data-baseweb="radio"]:hover p {{
            color: {pal["text"]} !important;
        }}
        [data-testid="stMain"] [data-testid="stRadio"] label[data-baseweb="radio"]:has(input:checked) {{
            border-bottom: 2.5px solid {nav_active} !important;
        }}
        [data-testid="stMain"] [data-testid="stRadio"] label[data-baseweb="radio"]:has(input:checked) p {{
            color: {pal["text"]} !important;
            font-weight: 700 !important;
        }}

        /* 9. Fallback kontras tinggi untuk judul & label grafik Plotly */
        .js-plotly-plot .gtitle {{
            fill: {chart_title} !important;
        }}
        .js-plotly-plot .xtitle,
        .js-plotly-plot .ytitle,
        .js-plotly-plot .y2title,
        .js-plotly-plot .legendtext {{
            fill: {chart_text} !important;
        }}

        /* 10. Grid Responsif Berbasis Lebar Konten Aktual (Container Query kt-main)
               Otomatis menyesuaikan saat sidebar dibuka/tutup, split-screen, & rotasi layar */
        div[data-testid="stHorizontalBlock"]:has(.kt-hdr-row) {{
            display: grid !important;
            grid-template-columns: minmax(0, 1fr) auto !important;
            align-items: center !important;
            gap: 10px 16px !important;
        }}
        div[data-testid="stHorizontalBlock"]:has(.kt-hdr-row) > [data-testid="stColumn"],
        div[data-testid="stHorizontalBlock"]:has(.kt-hdr-row) > [data-testid="column"] {{
            width: 100% !important;
            min-width: 0 !important;
            flex: none !important;
        }}
        div[data-testid="stHorizontalBlock"]:has(.kt-hdr-row) > :nth-child(2) {{
            min-width: 126px !important;
        }}

        div[data-testid="stHorizontalBlock"]:has(.kt-kpi-row) {{
            display: grid !important;
            grid-template-columns: repeat(4, minmax(0, 1fr)) !important;
            gap: 12px !important;
        }}
        div[data-testid="stHorizontalBlock"]:has(.kt-kpi-row) > [data-testid="stColumn"],
        div[data-testid="stHorizontalBlock"]:has(.kt-kpi-row) > [data-testid="column"] {{
            width: 100% !important;
            min-width: 0 !important;
            flex: none !important;
        }}

        div[data-testid="stHorizontalBlock"]:has(.kt-kpi-3-row) {{
            display: grid !important;
            grid-template-columns: repeat(3, minmax(0, 1fr)) !important;
            gap: 12px !important;
        }}
        div[data-testid="stHorizontalBlock"]:has(.kt-kpi-3-row) > [data-testid="stColumn"],
        div[data-testid="stHorizontalBlock"]:has(.kt-kpi-3-row) > [data-testid="column"] {{
            width: 100% !important;
            min-width: 0 !important;
            flex: none !important;
        }}

        /* Tablet / Laptop split-screen / Sidebar terbuka (konten <= 980px) */
        @container kt-main (max-width: 980px) {{
            div[data-testid="stHorizontalBlock"]:has(.kt-kpi-row) {{
                grid-template-columns: repeat(2, minmax(0, 1fr)) !important;
            }}
            div[data-testid="stHorizontalBlock"]:has(.kt-chart-pair-wide) {{
                display: grid !important;
                grid-template-columns: minmax(0, 1fr) !important;
                gap: 14px !important;
            }}
            div[data-testid="stHorizontalBlock"]:has(.kt-chart-pair-wide) > [data-testid="stColumn"],
            div[data-testid="stHorizontalBlock"]:has(.kt-chart-pair-wide) > [data-testid="column"] {{
                width: 100% !important;
                min-width: 0 !important;
                flex: none !important;
            }}
        }}

        /* Tablet potret / Layar sedang (konten <= 860px) -> tumpuk pasangan grafik */
        @container kt-main (max-width: 860px) {{
            div[data-testid="stHorizontalBlock"]:has(.kt-chart-pair) {{
                display: grid !important;
                grid-template-columns: minmax(0, 1fr) !important;
                gap: 14px !important;
            }}
            div[data-testid="stHorizontalBlock"]:has(.kt-chart-pair) > [data-testid="stColumn"],
            div[data-testid="stHorizontalBlock"]:has(.kt-chart-pair) > [data-testid="column"] {{
                width: 100% !important;
                min-width: 0 !important;
                flex: none !important;
            }}
            div[data-testid="stHorizontalBlock"]:has(.kt-kpi-3-row) {{
                grid-template-columns: repeat(2, minmax(0, 1fr)) !important;
            }}
            div[data-testid="stHorizontalBlock"]:has(.kt-kpi-3-row) > :nth-child(3) {{
                grid-column: 1 / -1 !important;
            }}
        }}

        /* Smartphone potret / Embed iframe sempit (konten <= 520px) */
        @container kt-main (max-width: 520px) {{
            div[data-testid="stHorizontalBlock"]:has(.kt-kpi-row),
            div[data-testid="stHorizontalBlock"]:has(.kt-kpi-3-row) {{
                grid-template-columns: minmax(0, 1fr) !important;
                gap: 10px !important;
            }}
            div[data-testid="stHorizontalBlock"]:has(.kt-kpi-3-row) > :nth-child(3) {{
                grid-column: auto !important;
            }}
            .js-plotly-plot .gtitle {{
                font-size: 12.5px !important;
            }}
        }}

        /* Smartphone ekstra sempit (konten <= 400px) -> tombol tema turun rapi di bawah logo */
        @container kt-main (max-width: 400px) {{
            div[data-testid="stHorizontalBlock"]:has(.kt-hdr-row) {{
                grid-template-columns: minmax(0, 1fr) !important;
                gap: 8px !important;
            }}
            div[data-testid="stHorizontalBlock"]:has(.kt-hdr-row) > :nth-child(2) {{
                min-width: 0 !important;
                max-width: 160px !important;
            }}
        }}

        /* 11. Media Query pelengkap untuk sidebar mobile, rasio pendek landscape, & browser lama */
        @media (max-width: 768px) {{
            section[data-testid="stSidebar"] {{
                max-width: 86vw !important;
            }}
            div[data-testid="stHorizontalBlock"]:has(.kt-chart-pair),
            div[data-testid="stHorizontalBlock"]:has(.kt-chart-pair-wide) {{
                display: grid !important;
                grid-template-columns: minmax(0, 1fr) !important;
                gap: 14px !important;
            }}
            div[data-testid="stHorizontalBlock"]:has(.kt-chart-pair) > [data-testid="stColumn"],
            div[data-testid="stHorizontalBlock"]:has(.kt-chart-pair) > [data-testid="column"],
            div[data-testid="stHorizontalBlock"]:has(.kt-chart-pair-wide) > [data-testid="stColumn"],
            div[data-testid="stHorizontalBlock"]:has(.kt-chart-pair-wide) > [data-testid="column"] {{
                width: 100% !important;
                min-width: 0 !important;
                flex: none !important;
            }}
        }}
        @media (max-width: 520px) {{
            div[data-testid="stHorizontalBlock"]:has(.kt-kpi-row),
            div[data-testid="stHorizontalBlock"]:has(.kt-kpi-3-row) {{
                grid-template-columns: minmax(0, 1fr) !important;
            }}
            div[data-testid="stHorizontalBlock"]:has(.kt-kpi-3-row) > :nth-child(3) {{
                grid-column: auto !important;
            }}
        }}
        @media (max-height: 700px) and (orientation: landscape) {{
            [data-testid="stMainBlockContainer"],
            .main .block-container,
            .block-container {{
                padding-top: {"0.65rem" if embed else "2.85rem"} !important;
                padding-bottom: 1.25rem !important;
            }}
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def setup_page(page_title: str = "KriyaTrack — Dashboard UMKM Chiessewby") -> tuple[bool, bool]:
    """Inisialisasi page_config sebelum elemen Streamlit lain, lalu suntikkan tema aktif."""
    embed = is_embed_mode()
    favicon = build_favicon_image()

    st.set_page_config(
        page_title=page_title,
        page_icon=favicon if favicon is not None else "K",
        layout="wide",
        initial_sidebar_state="collapsed" if embed else "expanded",
    )

    dark_mode = init_theme_state()
    inject_kriyatrack_theme(dark_mode=dark_mode, embed=embed)
    inject_ui_overrides(dark_mode=dark_mode, embed=embed)
    return dark_mode, embed


# ---------------------------------------------------------------------------
# 2. Helper Formatting & Standarisasi Grafik Plotly (Support Light & Dark)
# ---------------------------------------------------------------------------
def fmt_rupiah(value: float) -> str:
    return f"Rp {value:,.0f}".replace(",", ".")


def fmt_rupiah_short(value: float) -> str:
    """Singkatan rupiah ramah stakeholder Indonesia (jt = juta, M = miliar)."""
    abs_val = abs(value)
    if abs_val >= 1_000_000_000:
        return f"{value / 1_000_000_000:.1f}".replace(".", ",") + " M"
    if abs_val >= 1_000_000:
        return f"{value / 1_000_000:.1f}".replace(".", ",") + " jt"
    if abs_val >= 1_000:
        return f"{value / 1_000:.0f} rb"
    return f"{value:,.0f}".replace(",", ".")


def apply_kriyatrack_plotly_theme(
    fig: go.Figure,
    hovermode: str = "x unified",
    dark_mode: bool = False,
    height: int = 380,
    legend_pos: str = "top",
    bottom_margin: int | None = None,
    top_margin: int | None = None,
) -> go.Figure:
    """Standarisasi visual Plotly: 6 warna unik, bebas tabrakan judul-legenda, responsif."""
    pal = get_palette(dark_mode)
    chart_title = "#ECFDF5" if dark_mode else "#122B1E"
    chart_text = "#C3D6CC" if dark_mode else "#3C5549"
    # 6 warna kontras & serasi agar 6 kategori tidak mengulang warna yang sama
    colorway = (
        ["#56B88A", "#9BE2BE", "#2E7D5B", "#E0B354", "#6C9BB8", "#C8E6D6"]
        if dark_mode
        else ["#173324", "#2E7D5B", "#52A87E", "#8FC7AA", "#D49A3A", "#3D5A6C"]
    )
    existing_title = (
        fig.layout.title.text
        if (fig.layout.title and fig.layout.title.text)
        else None
    )

    if legend_pos == "bottom":
        legend_cfg = dict(
            orientation="h",
            yref="container",
            y=0.02,
            yanchor="bottom",
            xanchor="center",
            x=0.5,
            title_text="",
            font=dict(color=chart_text, size=10.5),
            itemwidth=30,
        )
        t_margin = 52 if existing_title else 26
        b_margin = 104
    else:
        legend_cfg = dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1,
            title_text="",
            font=dict(color=chart_text, size=10.5),
        )
        t_margin = 70 if existing_title else 36
        b_margin = 46

    if top_margin is not None:
        t_margin = top_margin
    if bottom_margin is not None:
        b_margin = bottom_margin

    layout_kwargs: dict = dict(
        template="plotly_dark" if dark_mode else "plotly_white",
        autosize=True,
        height=height,
        colorway=colorway,
        paper_bgcolor=pal["surface"],
        plot_bgcolor=pal["surface"],
        font=dict(family="Inter, sans-serif", color=chart_text, size=12),
        hovermode=hovermode,
        hoverlabel=dict(
            bgcolor=pal["hover_bg"],
            bordercolor=pal["hover_border"],
            font=dict(color=pal["hover_text"], size=11.5),
            align="left",
            namelength=-1,
        ),
        margin=dict(l=18, r=18, t=t_margin, b=b_margin),
        legend=legend_cfg,
    )
    if existing_title:
        layout_kwargs["title"] = dict(
            text=existing_title,
            font=dict(family="Inter, sans-serif", color=chart_title, size=14),
            x=0.01,
            xanchor="left",
            y=0.97,
            yanchor="top",
            yref="container",
        )

    fig.update_layout(**layout_kwargs)
    fig.update_xaxes(
        showgrid=hovermode == "y unified",
        gridcolor=pal["grid"],
        zeroline=False,
        linecolor=pal["border"],
        tickfont=dict(color=chart_text, size=11),
        title_font=dict(color=chart_text, size=11.5),
        automargin=True,
    )
    fig.update_yaxes(
        showgrid=hovermode != "y unified",
        gridcolor=pal["grid"],
        zeroline=False,
        linecolor=pal["border"],
        tickfont=dict(color=chart_text, size=11),
        title_font=dict(color=chart_text, size=11.5),
        automargin=True,
    )
    # Matikan grid yaxis2 hanya jika benar-benar sumbu kanan overlay, bukan subplot bertumpuk
    if "yaxis2" in fig.layout and fig.layout.yaxis2.overlaying:
        fig.update_layout(
            yaxis2=dict(
                tickfont=dict(color=chart_text, size=11),
                title_font=dict(color=chart_text, size=11.5),
                linecolor=pal["border"],
                showgrid=False,
                automargin=True,
            )
        )
    if fig.layout.annotations:
        updated_anns = []
        for ann in fig.layout.annotations:
            ann_dict = ann.to_plotly_json()
            font_cfg = dict(ann_dict.get("font") or {})
            if not font_cfg.get("color"):
                font_cfg["color"] = chart_text
            ann_dict["font"] = font_cfg
            updated_anns.append(ann_dict)
        fig.update_layout(annotations=updated_anns)

    return fig


def render_plotly(fig: go.Figure, key: str) -> None:
    """Render Plotly responsif penuh, modebar hanya saat hover, dan tanpa scrollZoom."""
    st.plotly_chart(
        fig,
        use_container_width=True,
        theme=None,
        key=key,
        config={
            "displayModeBar": "hover",
            "displaylogo": False,
            "responsive": True,
            "scrollZoom": False,
        },
    )


# ---------------------------------------------------------------------------
# 3. Cache Pembacaan File & Analitik (Pergantian Tema Jadi Instan)
# ---------------------------------------------------------------------------
def _data_dir_signature() -> tuple:
    data_dir = Path("data")
    if not data_dir.is_dir():
        return ()
    return tuple(
        sorted(
            (p.name, p.stat().st_mtime_ns, p.stat().st_size)
            for p in data_dir.iterdir()
            if p.is_file()
        )
    )


@st.cache_data(show_spinner=False)
def _load_demo() -> pd.DataFrame:
    return generate_demo_dataset()


@st.cache_data(show_spinner=False)
def _load_uploaded_tabular(file_bytes: bytes, file_name: str) -> pd.DataFrame:
    buf = io.BytesIO(file_bytes)
    buf.name = file_name
    if file_name.lower().endswith(".json"):
        return pd.read_json(buf)
    return read_tabular_file(buf)


@st.cache_data(show_spinner=False)
def _load_uploaded_tx(file_bytes: bytes, file_name: str) -> pd.DataFrame:
    return standardize_dataframe(_load_uploaded_tabular(file_bytes, file_name))


@st.cache_data(show_spinner=False)
def _load_local_dataset_cached(_sig: tuple) -> tuple[pd.DataFrame | None, str]:
    return try_load_local_dataset()


@st.cache_data(show_spinner=False)
def _load_local_forecast_cached(_sig: tuple) -> pd.DataFrame | None:
    return try_load_local_forecast()


@st.cache_data(show_spinner=False)
def _load_local_rules_cached(_sig: tuple) -> pd.DataFrame | None:
    return try_load_local_rules()


@st.cache_data(show_spinner=False)
def _cached_forecast(
    monthly_df: pd.DataFrame,
    external_forecast: pd.DataFrame | None,
) -> tuple[pd.DataFrame, str]:
    return compute_forecast_6m(monthly_df, external_forecast)


@st.cache_data(show_spinner=False)
def _cached_pareto(df: pd.DataFrame) -> pd.DataFrame:
    return compute_pareto_table(df)


@st.cache_data(show_spinner=False)
def _cached_personas(df: pd.DataFrame) -> pd.DataFrame:
    return compute_cart_personas(df)


@st.cache_data(show_spinner=False)
def _cached_rules(
    df: pd.DataFrame,
    external_rules: pd.DataFrame | None,
    min_lift: float,
) -> pd.DataFrame:
    return compute_association_rules(df, external_rules, min_lift=min_lift)


# ---------------------------------------------------------------------------
# 4. Filter Sidebar Dinamis & Sinkronisasi Antar Tab
# ---------------------------------------------------------------------------
def render_sidebar_filters(df: pd.DataFrame, dark_mode: bool) -> dict:
    """Render filter sidebar dinamis & kembalikan dictionary parameter filter."""
    month_col = detect_col(df, ["order_month", "month", "bulan"])
    cat_col = detect_col(df, ["category", "kategori"])
    po_col = detect_col(df, ["open_po_session", "po_wave", "batch_po"])
    sku_col = detect_col(df, ["SKU Induk", "sku_induk", "sku"])

    st.sidebar.markdown(
        f'<div style="display:flex;align-items:center;gap:8px;margin:10px 0 6px 0;">'
        f'{icon_img_tag("sliders", color=get_palette(dark_mode)["primary"], size=16)}'
        f'<span style="font-size:0.86rem;font-weight:700;color:{get_palette(dark_mode)["text"]};">Filter Data Global</span></div>',
        unsafe_allow_html=True,
    )

    # Rentang bulan
    month_start, month_end = None, None
    if month_col:
        months = sorted([m for m in df[month_col].dropna().astype(str).unique().tolist() if m != "NaT"])
        if len(months) >= 2:
            month_start, month_end = st.sidebar.select_slider(
                "Rentang Bulan",
                options=months,
                value=(months[0], months[-1]),
            )
        elif len(months) == 1:
            month_start = month_end = months[0]

    # Kategori Produk
    categories = []
    if cat_col:
        cat_opts = sorted(df[cat_col].dropna().astype(str).unique().tolist())
        categories = st.sidebar.multiselect("Kategori Produk", options=cat_opts, default=[])

    # Sesi Open PO
    po_waves = []
    if po_col:
        po_opts = sorted(df[po_col].dropna().astype(str).unique().tolist())
        po_waves = st.sidebar.multiselect("Sesi Open PO", options=po_opts, default=[])

    # SKU Induk (menyesuaikan kategori yang dipilih)
    skus = []
    if sku_col:
        sku_source = df[df[cat_col].astype(str).isin(categories)] if (cat_col and categories) else df
        sku_opts = sorted(sku_source[sku_col].dropna().astype(str).unique().tolist())
        skus = st.sidebar.multiselect("SKU Induk", options=sku_opts, default=[])

    return {
        "month_start": month_start,
        "month_end": month_end,
        "categories": categories,
        "po_waves": po_waves,
        "skus": skus,
    }


def apply_filters(df: pd.DataFrame, filters: dict) -> pd.DataFrame:
    """Terapkan dictionary filter sidebar ke dataframe utama."""
    out = df.copy()
    month_col = detect_col(out, ["order_month", "month", "bulan"])
    cat_col = detect_col(out, ["category", "kategori"])
    po_col = detect_col(out, ["open_po_session", "po_wave", "batch_po"])
    sku_col = detect_col(out, ["SKU Induk", "sku_induk", "sku"])

    if month_col and filters.get("month_start") and filters.get("month_end"):
        out = out[
            (out[month_col].astype(str) >= str(filters["month_start"]))
            & (out[month_col].astype(str) <= str(filters["month_end"]))
        ]
    if cat_col and filters.get("categories"):
        out = out[out[cat_col].astype(str).isin([str(x) for x in filters["categories"]])]
    if po_col and filters.get("po_waves"):
        out = out[out[po_col].astype(str).isin([str(x) for x in filters["po_waves"]])]
    if sku_col and filters.get("skus"):
        out = out[out[sku_col].astype(str).isin([str(x) for x in filters["skus"]])]
    return out


def filter_association_rules(rules_df: pd.DataFrame, filters: dict, min_lift: float = 1.2) -> pd.DataFrame:
    if rules_df.empty:
        return rules_df
    out = rules_df[pd.to_numeric(rules_df["lift"], errors="coerce") >= min_lift].copy()
    selected_skus = {str(s).strip().lower() for s in filters.get("skus", [])}
    if selected_skus:
        def _match(row: pd.Series) -> bool:
            items_a = {p.strip().lower() for p in str(row["antecedents"]).split(",")}
            items_c = {p.strip().lower() for p in str(row["consequents"]).split(",")}
            return bool((items_a | items_c) & selected_skus)

        out = out[out.apply(_match, axis=1)]
    return out.reset_index(drop=True)


# ---------------------------------------------------------------------------
# 5. Inisialisasi Aplikasi & Sidebar Kontrol Tema + Upload Mandiri
# ---------------------------------------------------------------------------
dark_mode, embed_mode = setup_page()
theme_tag = "dark" if dark_mode else "light"
pal = get_palette(dark_mode)

with st.sidebar:
    st.markdown(brand_badge_svg(dark_mode=dark_mode), unsafe_allow_html=True)
    st.markdown("<div style='height:8px'></div>", unsafe_allow_html=True)

    # Toggle tema interaktif Light <-> Dark (1 rerun bersih lewat on_change)
    theme_icon = "moon" if dark_mode else "sun"
    st.markdown(
        f'<div style="display:flex;align-items:center;gap:8px;margin-bottom:4px;">'
        f'{icon_img_tag(theme_icon, color=pal["primary"], size=16)}'
        f'<span style="font-size:0.84rem;font-weight:700;color:{pal["text"]};">Tampilan Dashboard</span></div>',
        unsafe_allow_html=True,
    )
    st.toggle(
        "Mode Gelap (Dark Theme)",
        key="dark_mode_toggle",
        on_change=_on_sidebar_toggle_change,
    )

    st.divider()

    # Upload data mandiri (transaksi, proyeksi 6 bulan, & rules bundling)
    st.markdown(
        f'<div style="display:flex;align-items:center;gap:8px;margin-bottom:6px;">'
        f'{icon_img_tag("upload", color=pal["primary"], size=16)}'
        f'<span style="font-size:0.84rem;font-weight:700;color:{pal["text"]};">Sumber Data Mandiri</span></div>',
        unsafe_allow_html=True,
    )
    uploaded_tx = st.file_uploader(
        "Dataset Transaksi (.xlsx / .csv)",
        type=["xlsx", "xls", "csv"],
        key="tx_uploader",
    )
    uploaded_fc = st.file_uploader(
        "Proyeksi 6 Bulan AI (opsional)",
        type=["xlsx", "xls", "csv"],
        key="fc_uploader",
    )
    uploaded_rules = st.file_uploader(
        "Association Rules JSON/CSV (opsional)",
        type=["json", "csv", "xlsx"],
        key="rules_uploader",
    )


# ---------------------------------------------------------------------------
# 6. Muat Data (Upload > Lokal data/ > Simulasi Demo)
# ---------------------------------------------------------------------------
data_sig = _data_dir_signature()

if uploaded_tx is not None:
    try:
        df_raw = _load_uploaded_tx(uploaded_tx.getvalue(), uploaded_tx.name)
        data_source_label = f"Upload: {uploaded_tx.name}"
        is_demo = False
    except Exception as exc:
        st.error(f"Gagal membaca file transaksi: {exc}")
        st.stop()
else:
    local_df, local_label = _load_local_dataset_cached(data_sig)
    if local_df is not None:
        df_raw = local_df
        data_source_label = local_label
        is_demo = False
    else:
        df_raw = _load_demo()
        data_source_label = "Simulasi Demo Chiessewby (letakkan Excel di folder data/ untuk data asli)"
        is_demo = True

ext_forecast = None
if uploaded_fc is not None:
    try:
        ext_forecast = _load_uploaded_tabular(uploaded_fc.getvalue(), uploaded_fc.name)
    except Exception as exc:
        st.sidebar.warning(f"File proyeksi tidak terbaca: {exc}")
else:
    ext_forecast = _load_local_forecast_cached(data_sig)

ext_rules = None
if uploaded_rules is not None:
    try:
        ext_rules = _load_uploaded_tabular(uploaded_rules.getvalue(), uploaded_rules.name)
    except Exception as exc:
        st.sidebar.warning(f"File rules tidak terbaca: {exc}")
else:
    ext_rules = _load_local_rules_cached(data_sig)

# Filter global sidebar
with st.sidebar:
    st.divider()
filters = render_sidebar_filters(df_raw, dark_mode=dark_mode)
df_filtered = apply_filters(df_raw, filters)


# ---------------------------------------------------------------------------
# 7. Header Utama + Toggle Tema Cepat (responsif di HP & ?embed=true)
# ---------------------------------------------------------------------------
hdr_left, hdr_right = st.columns([5, 1.4], vertical_alignment="center")
with hdr_left:
    mark_layout_row("kt-hdr-row")
    st.markdown(f'<div class="kt-brand-wrap">{brand_logo_svg(dark_mode=dark_mode, height=38)}</div>', unsafe_allow_html=True)
with hdr_right:
    btn_label = "Mode Terang" if dark_mode else "Mode Gelap"
    st.button(btn_label, key="quick_theme_btn", use_container_width=True, on_click=_flip_theme)

st.markdown("<div style='height:8px'></div>", unsafe_allow_html=True)

if is_demo:
    render_banner(
        f"Menampilkan <b>{data_source_label}</b> — atau unggah <code>Model_Ready_Dataset_Chiessewby.xlsx</code> lewat sidebar kiri.",
        icon_name="database",
        dark_mode=dark_mode,
    )

if df_filtered.empty:
    st.warning("Tidak ada transaksi yang cocok dengan kombinasi filter sidebar saat ini. Silakan ubah atau reset filter.")
    st.stop()


# ---------------------------------------------------------------------------
# 8. Baris KPI Ringkas (4 Kartu -> 2x2 di Tablet/Split -> 1 Kolom di HP)
# ---------------------------------------------------------------------------
total_rev = float(df_filtered["net_product_revenue"].sum())
total_orders = int(df_filtered["order_id"].nunique())
aov = total_rev / total_orders if total_orders > 0 else 0.0
buyer_unique = int(df_filtered["buyer_id"].nunique())
repeat_buyer_count = int(df_filtered.loc[df_filtered["is_repeat_buyer"], "buyer_id"].nunique())
repeat_rate = (repeat_buyer_count / buyer_unique * 100.0) if buyer_unique > 0 else 0.0

k1, k2, k3, k4 = st.columns(4)
with k1:
    mark_layout_row("kt-kpi-row")
    render_kpi_card(
        "Pendapatan Bersih",
        fmt_rupiah(total_rev),
        delta=f"{len(df_filtered):,} baris item".replace(",", "."),
        icon_name="wallet",
        dark_mode=dark_mode,
        delta_positive=True,
    )
with k2:
    render_kpi_card(
        "Total Pesanan Unik",
        f"{total_orders:,}".replace(",", "."),
        delta=f"{int(df_filtered['quantity'].sum()):,} unit terjual".replace(",", "."),
        icon_name="shopping_bag",
        dark_mode=dark_mode,
        delta_positive=True,
    )
with k3:
    render_kpi_card(
        "Rata-rata Nilai Pesanan",
        fmt_rupiah(aov),
        delta="AOV per order",
        icon_name="bar_chart",
        dark_mode=dark_mode,
        delta_positive=True,
    )
with k4:
    render_kpi_card(
        "Rasio Repeat Buyer",
        f"{repeat_rate:.1f}%",
        delta=f"{repeat_buyer_count} dari {buyer_unique} pembeli",
        icon_name="users",
        dark_mode=dark_mode,
        delta_positive=repeat_rate >= 25.0,
    )

st.markdown("<div style='height:14px'></div>", unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# 9. Navigasi Empat Halaman (Geser Horizontal Halus di Layar Kecil)
# ---------------------------------------------------------------------------
TAB_TREND = "Tren Penjualan & Forecasting"
TAB_PRODUCT = "Produk Terlaris & Prioritas Stok"
TAB_BUNDLE = "Paket Bundling & Rekomendasi"
TAB_PO = "Status PO & Pengiriman"

active_tab = st.radio(
    "Navigasi Dashboard",
    options=[TAB_TREND, TAB_PRODUCT, TAB_BUNDLE, TAB_PO],
    horizontal=True,
    label_visibility="collapsed",
    key="active_tab_nav",
)

# ================= TAB 1: Tren Penjualan & Forecasting =====================
if active_tab == TAB_TREND:
    render_section_header(
        "Tren Pendapatan Aktual & Proyeksi 6 Bulan",
        "Tersinkronisasi otomatis dengan filter bulan, kategori, sesi PO, dan SKU Induk di sidebar.",
        icon_name="trending_up",
        dark_mode=dark_mode,
    )

    monthly_df = (
        df_filtered.groupby("order_month", as_index=False)
        .agg(
            net_product_revenue=("net_product_revenue", "sum"),
            orders=("order_id", "nunique"),
            qty=("quantity", "sum"),
        )
        .sort_values("order_month")
        .reset_index(drop=True)
    )
    forecast_df, fc_source = _cached_forecast(monthly_df, ext_forecast)

    fig_trend = go.Figure()
    fig_trend.add_trace(
        go.Scatter(
            x=monthly_df["order_month"],
            y=monthly_df["net_product_revenue"],
            name="Aktual",
            mode="lines+markers",
            line=dict(color=pal["primary"], width=3),
            marker=dict(size=6, color=pal["primary"]),
            hovertemplate="Aktual: Rp %{y:,.0f}<extra></extra>",
        )
    )

    if not forecast_df.empty:
        bridge_x = [monthly_df["order_month"].iloc[-1]] + forecast_df["order_month"].tolist()
        bridge_y = [float(monthly_df["net_product_revenue"].iloc[-1])] + forecast_df["forecast_revenue"].tolist()

        fig_trend.add_trace(
            go.Scatter(
                x=forecast_df["order_month"].tolist() + forecast_df["order_month"].tolist()[::-1],
                y=forecast_df["ci_high"].tolist() + forecast_df["ci_low"].tolist()[::-1],
                fill="toself",
                fillcolor="rgba(86, 184, 138, 0.16)" if dark_mode else "rgba(46, 125, 91, 0.12)",
                line=dict(color="rgba(0,0,0,0)"),
                name="Rentang Proyeksi",
                hoverinfo="skip",
            )
        )
        fig_trend.add_trace(
            go.Scatter(
                x=bridge_x,
                y=bridge_y,
                name="Proyeksi 6 Bulan",
                mode="lines+markers",
                line=dict(color=pal["accent"], width=2.5, dash="dash"),
                marker=dict(size=6, symbol="diamond", color=pal["accent"]),
                hovertemplate="Proyeksi: Rp %{y:,.0f}<extra></extra>",
            )
        )

    fig_trend.update_layout(yaxis_title="Pendapatan Bersih (Rp)", xaxis_title="Bulan")
    fig_trend = apply_kriyatrack_plotly_theme(
        fig_trend,
        hovermode="x unified",
        dark_mode=dark_mode,
        height=390,
        legend_pos="bottom",
        bottom_margin=78,
    )
    render_plotly(fig_trend, key=f"kt_trend_{theme_tag}")
    st.caption(f"Sumber proyeksi: {fc_source}")

    c_left, c_right = st.columns([1.3, 1])
    with c_left:
        mark_layout_row("kt-chart-pair")
        cat_monthly = (
            df_filtered.groupby(["order_month", "category"], as_index=False)["net_product_revenue"]
            .sum()
            .sort_values("order_month")
        )
        month_totals = cat_monthly.groupby("order_month")["net_product_revenue"].sum()
        cat_use_jt = (not month_totals.empty) and (float(month_totals.max()) >= 1_000_000)

        fig_cat = go.Figure()
        for cat in sorted(cat_monthly["category"].unique().tolist()):
            sub = cat_monthly[cat_monthly["category"] == cat]
            y_cat = (sub["net_product_revenue"] / 1_000_000.0) if cat_use_jt else sub["net_product_revenue"]
            fig_cat.add_trace(
                go.Bar(
                    x=sub["order_month"],
                    y=y_cat,
                    customdata=sub["net_product_revenue"],
                    name=cat,
                    marker=dict(line=dict(width=0.6, color=pal["surface"])),
                    hovertemplate="%{fullData.name}: Rp %{customdata:,.0f}<extra></extra>",
                )
            )
        fig_cat.update_layout(
            barmode="stack",
            title="Komposisi Pendapatan per Kategori",
            yaxis_title="Pendapatan (Rp Juta)" if cat_use_jt else "Pendapatan (Rp)",
        )
        fig_cat = apply_kriyatrack_plotly_theme(
            fig_cat,
            hovermode="x unified",
            dark_mode=dark_mode,
            height=410,
            legend_pos="bottom",
            bottom_margin=116,
        )
        render_plotly(fig_cat, key=f"kt_cat_{theme_tag}")

    with c_right:
        fig_ord = go.Figure(
            go.Bar(
                x=monthly_df["order_month"],
                y=monthly_df["orders"],
                name="Pesanan Unik",
                marker_color=pal["secondary"],
                hovertemplate="Pesanan: %{y:,}<extra></extra>",
            )
        )
        fig_ord.update_layout(title="Volume Pesanan Bulanan", yaxis_title="Jumlah Order")
        fig_ord = apply_kriyatrack_plotly_theme(
            fig_ord,
            hovermode="x unified",
            dark_mode=dark_mode,
            height=410,
        )
        render_plotly(fig_ord, key=f"kt_ord_{theme_tag}")

    st.download_button(
        "Unduh Ringkasan Tren Bulanan (CSV)",
        data=monthly_df.to_csv(index=False).encode("utf-8"),
        file_name="kriyatrack_tren_bulanan.csv",
        mime="text/csv",
    )


# ================= TAB 2: Produk Terlaris & Prioritas Stok =================
elif active_tab == TAB_PRODUCT:
    render_section_header(
        "Analisis Pareto 80/20 & Prioritas Stok SKU",
        "Identifikasi SKU kontributor utama omzet serta efektivitas diskon terhadap penjualan.",
        icon_name="inventory_box",
        dark_mode=dark_mode,
    )

    pareto_df = _cached_pareto(df_filtered)
    top_pareto = pareto_df.head(15).copy()

    p1, p2 = st.columns([1.35, 1])
    with p1:
        mark_layout_row("kt-chart-pair-wide")
        if top_pareto.empty:
            st.info("Tidak ada data SKU untuk ditampilkan pada grafik Pareto.")
        else:
            sku_order = top_pareto["SKU Induk"].astype(str).tolist()
            top_pareto["SKU Induk"] = sku_order
            max_rev = float(top_pareto["revenue"].max())
            use_jt = max_rev >= 1_000_000
            top_pareto["_y_rev"] = (
                (top_pareto["revenue"] / 1_000_000.0) if use_jt else top_pareto["revenue"]
            )
            top_pareto["_label"] = top_pareto["revenue"].apply(fmt_rupiah_short)

            # Set minimal SKU teratas yang mencapai >=80% total omzet
            is_priority = top_pareto["cum_pct"].shift(1, fill_value=0.0) < 80.0
            prio_df = top_pareto[is_priority]
            supp_df = top_pareto[~is_priority]

            muted_bar = "#3B594C" if dark_mode else "#A8C3B5"
            chart_text = "#C3D6CC" if dark_mode else "#3C5549"

            # Geser angka % ke bawah titik saat di bawah tapi dekat Target 80% agar tidak bertabrakan
            cum_text_pos = [
                "bottom center" if (62.0 <= float(v) < 80.0) else "top center"
                for v in top_pareto["cum_pct"]
            ]
            show_bar_labels = len(top_pareto) <= 12

            fig_pareto = make_subplots(
                rows=2,
                cols=1,
                shared_xaxes=True,
                vertical_spacing=0.10,
                row_heights=[0.35, 0.65],
            )

            # Panel atas: Persentase kumulatif omzet (terpisah dari batang)
            fig_pareto.add_trace(
                go.Scatter(
                    x=top_pareto["SKU Induk"],
                    y=top_pareto["cum_pct"],
                    name="Kumulatif Omzet (%)",
                    mode="lines+markers+text",
                    line=dict(color=pal["accent"], width=2.5),
                    marker=dict(size=7, color=pal["accent"]),
                    text=[f"{v:.0f}%" for v in top_pareto["cum_pct"]],
                    textposition=cum_text_pos,
                    textfont=dict(size=9.5, color=chart_text),
                    cliponaxis=False,
                    hovertemplate="<b>%{x}</b><br>Kumulatif: %{y:.1f}%<extra></extra>",
                ),
                row=1,
                col=1,
            )
            fig_pareto.add_hline(
                y=80,
                row=1,
                col=1,
                line_dash="dot",
                line_width=1.6,
                line_color=pal["warning"],
                annotation_text="Target 80%",
                annotation_position="top left",
                annotation_font=dict(size=10, color=pal["warning"]),
            )

            # Panel bawah: Batang omzet per SKU (overlay menjaga lebar batang penuh & urutan SKU)
            if not prio_df.empty:
                fig_pareto.add_trace(
                    go.Bar(
                        x=prio_df["SKU Induk"],
                        y=prio_df["_y_rev"],
                        customdata=prio_df["revenue"],
                        name="Prioritas Utama (≤80%)",
                        marker_color=pal["primary"],
                        text=prio_df["_label"] if show_bar_labels else None,
                        textposition="outside",
                        textfont=dict(size=9.5, color=chart_text),
                        cliponaxis=False,
                        hovertemplate="<b>%{x}</b><br>Omzet: Rp %{customdata:,.0f}<extra></extra>",
                    ),
                    row=2,
                    col=1,
                )
            if not supp_df.empty:
                fig_pareto.add_trace(
                    go.Bar(
                        x=supp_df["SKU Induk"],
                        y=supp_df["_y_rev"],
                        customdata=supp_df["revenue"],
                        name="Pendukung (>80%)",
                        marker_color=muted_bar,
                        text=supp_df["_label"] if show_bar_labels else None,
                        textposition="outside",
                        textfont=dict(size=9.5, color=chart_text),
                        cliponaxis=False,
                        hovertemplate="<b>%{x}</b><br>Omzet: Rp %{customdata:,.0f}<extra></extra>",
                    ),
                    row=2,
                    col=1,
                )

            fig_pareto.update_layout(
                title=f"Analisis Pareto SKU Induk (Top {len(top_pareto)})",
                barmode="overlay",
            )
            fig_pareto = apply_kriyatrack_plotly_theme(
                fig_pareto,
                hovermode="x unified",
                dark_mode=dark_mode,
                height=490,
                legend_pos="bottom",
                bottom_margin=128,
            )
            fig_pareto.update_yaxes(
                title_text="Kumulatif",
                range=[0, 130],
                tickvals=[0, 50, 80, 100],
                ticktext=["0%", "50%", "80%", "100%"],
                showgrid=True,
                row=1,
                col=1,
            )
            fig_pareto.update_yaxes(
                title_text="Omzet (Rp Juta)" if use_jt else "Omzet (Rp)",
                range=[0, max(float(top_pareto["_y_rev"].max()) * 1.25, 1.0)],
                showgrid=True,
                row=2,
                col=1,
            )
            fig_pareto.update_xaxes(
                categoryorder="array",
                categoryarray=sku_order,
                showticklabels=False,
                row=1,
                col=1,
            )
            fig_pareto.update_xaxes(
                categoryorder="array",
                categoryarray=sku_order,
                tickangle=-35 if len(sku_order) > 5 else 0,
                row=2,
                col=1,
            )
            render_plotly(fig_pareto, key=f"kt_pareto_{theme_tag}")

            all_prio_mask = pareto_df["cum_pct"].shift(1, fill_value=0.0) < 80.0
            n_prio = int(all_prio_mask.sum())
            cum_prio = float(pareto_df.loc[all_prio_mask, "cum_pct"].max()) if n_prio > 0 else 0.0
            st.caption(
                f"Ringkasan 80/20: {n_prio} dari {len(pareto_df)} SKU "
                f"({n_prio / max(len(pareto_df), 1) * 100:.0f}%) sudah menyumbang {cum_prio:.1f}% total omzet — "
                f"fokuskan stok utama pada batang berwarna tegas."
            )

    with p2:
        top_h = pareto_df.head(10).iloc[::-1]
        fig_top_h = go.Figure(
            go.Bar(
                y=top_h["SKU Induk"],
                x=top_h["qty"],
                orientation="h",
                marker_color=pal["primary"],
                name="Unit Terjual",
                hovertemplate="Terjual: %{x:,} unit<extra></extra>",
            )
        )
        fig_top_h.update_layout(title="Top 10 SKU Berdasarkan Unit Terjual", xaxis_title="Unit Terjual")
        fig_top_h = apply_kriyatrack_plotly_theme(
            fig_top_h,
            hovermode="y unified",
            dark_mode=dark_mode,
            height=490,
        )
        render_plotly(fig_top_h, key=f"kt_top_h_{theme_tag}")

    # Efektivitas Diskon
    disc_df = df_filtered.copy()
    disc_df["disc_band"] = pd.cut(
        disc_df["discount_rate"] * 100.0,
        bins=[-0.01, 0.01, 5.0, 10.0, 15.0, 100.0],
        labels=["Tanpa Diskon", "1–5%", "6–10%", "11–15%", ">15%"],
    )
    disc_summary = (
        disc_df.groupby("disc_band", observed=False, as_index=False)
        .agg(orders=("order_id", "nunique"), avg_rev=("net_product_revenue", "mean"), total_rev=("net_product_revenue", "sum"))
    )
    fig_disc = go.Figure(
        go.Bar(
            x=disc_summary["disc_band"].astype(str),
            y=disc_summary["total_rev"],
            marker_color=pal["accent"],
            name="Total Pendapatan",
            hovertemplate="Total: Rp %{y:,.0f}<extra></extra>",
        )
    )
    fig_disc.update_layout(title="Efektivitas Tingkat Diskon terhadap Pendapatan", yaxis_title="Total Pendapatan (Rp)")
    fig_disc = apply_kriyatrack_plotly_theme(fig_disc, hovermode="x unified", dark_mode=dark_mode, height=320)
    render_plotly(fig_disc, key=f"kt_disc_{theme_tag}")

    st.dataframe(
        pareto_df.assign(
            revenue=pareto_df["revenue"].round(0),
            share_pct=pareto_df["share_pct"].round(2),
            cum_pct=pareto_df["cum_pct"].round(2),
            avg_discount=(pareto_df["avg_discount"] * 100.0).round(1),
        ).rename(
            columns={
                "product_name": "Nama Produk",
                "category": "Kategori",
                "revenue": "Omzet (Rp)",
                "qty": "Unit",
                "orders": "Order",
                "share_pct": "Porsi (%)",
                "cum_pct": "Kumulatif (%)",
                "avg_discount": "Rata-rata Diskon (%)",
                "kelas_pareto": "Prioritas Stok",
            }
        ),
        use_container_width=True,
        hide_index=True,
    )


# ================= TAB 3: Paket Bundling & Rekomendasi =====================
elif active_tab == TAB_BUNDLE:
    render_section_header(
        "Persona Keranjang, Association Rules, & Simulator Bundling",
        "Temukan pasangan produk potensial (Lift >= ambang) dan simulasikan rekomendasi lintas SKU.",
        icon_name="sparkles",
        dark_mode=dark_mode,
    )

    personas = _cached_personas(df_filtered)
    pc1, pc2 = st.columns([1.1, 1.1])
    with pc1:
        mark_layout_row("kt-chart-pair")
        fig_pers = go.Figure(
            go.Bar(
                y=personas["persona"].iloc[::-1],
                x=personas["orders"].iloc[::-1],
                orientation="h",
                marker_color=pal["secondary"],
                name="Jumlah Order",
                hovertemplate="Order: %{x:,}<extra></extra>",
            )
        )
        fig_pers.update_layout(title="Distribusi Persona Keranjang Belanja", xaxis_title="Jumlah Pesanan")
        fig_pers = apply_kriyatrack_plotly_theme(fig_pers, hovermode="y unified", dark_mode=dark_mode, height=330)
        render_plotly(fig_pers, key=f"kt_pers_{theme_tag}")

    with pc2:
        st.markdown(
            f'<div class="kt-info-card" style="color:{pal["text"]};"><b>Ringkasan Nilai Rata-rata per Persona</b></div>',
            unsafe_allow_html=True,
        )
        for _, prow in personas.iterrows():
            st.markdown(
                f'<div class="kt-info-card" style="padding:10px 14px;margin-bottom:8px;display:flex;flex-wrap:wrap;gap:6px 12px;justify-content:space-between;align-items:center;">'
                f'<div style="min-width:140px;flex:1;"><div style="font-weight:600;font-size:0.86rem;color:{pal["text"]};">{prow["persona"]}</div>'
                f'<div style="font-size:0.76rem;color:{pal["text_muted"]};">{int(prow["orders"])} order ({prow["share_pct"]:.1f}%)</div></div>'
                f'<div style="font-weight:700;color:{pal["primary"]};font-size:0.90rem;white-space:nowrap;">{fmt_rupiah(float(prow["avg_value"]))}</div>'
                f'</div>',
                unsafe_allow_html=True,
            )

    min_lift = st.slider(
        "Ambang Minimum Lift Bundling",
        min_value=1.0,
        max_value=3.0,
        value=1.2,
        step=0.05,
        key="min_lift_slider",
    )
    raw_rules = _cached_rules(df_filtered, ext_rules, min_lift=min_lift)
    rules_filtered = filter_association_rules(raw_rules, filters, min_lift=min_lift)

    r_left, r_right = st.columns([1.2, 1])
    with r_left:
        mark_layout_row("kt-chart-pair")
        if rules_filtered.empty:
            st.info("Belum ada pasangan bundling pada ambang Lift dan filter SKU saat ini. Coba turunkan ambang Lift.")
        else:
            top_rules = rules_filtered.head(10).iloc[::-1].copy()
            top_rules["pair"] = top_rules["antecedents"] + " -> " + top_rules["consequents"]
            fig_rules = go.Figure(
                go.Bar(
                    y=top_rules["pair"],
                    x=top_rules["lift"],
                    orientation="h",
                    marker_color=pal["primary"],
                    name="Lift",
                    hovertemplate="Lift: %{x:.2f}x<extra></extra>",
                )
            )
            fig_rules.update_layout(title="Top Pasangan Bundling (Lift)", xaxis_title="Skor Lift")
            fig_rules = apply_kriyatrack_plotly_theme(fig_rules, hovermode="y unified", dark_mode=dark_mode, height=340)
            render_plotly(fig_rules, key=f"kt_rules_{theme_tag}")

    with r_right:
        sku_list = sorted(df_filtered["SKU Induk"].dropna().astype(str).unique().tolist())
        sku_name_map = df_filtered.groupby("SKU Induk")["product_name"].first().to_dict()
        avg_price_map = (
            df_filtered.assign(unit_est=df_filtered["net_product_revenue"] / df_filtered["quantity"].clip(lower=1))
            .groupby("SKU Induk")["unit_est"]
            .mean()
            .to_dict()
        )
        chosen_sku = st.selectbox(
            "Simulator Rekomendasi — Pilih SKU Utama",
            options=sku_list,
            key="chosen_sku_select",
        )

        def _ant_has_sku(val: str, target: str) -> bool:
            tokens = {p.strip().lower() for p in str(val).split(",")}
            return target.strip().lower() in tokens

        recs = rules_filtered[
            rules_filtered["antecedents"].apply(lambda v: _ant_has_sku(v, chosen_sku))
        ].head(5)

        if recs.empty:
            fallback_rules = _cached_rules(df_filtered, ext_rules, min_lift=1.0)
            recs = fallback_rules[
                fallback_rules["antecedents"].apply(lambda v: _ant_has_sku(v, chosen_sku))
            ].head(4)

        if recs.empty:
            st.info(f"Belum ditemukan pasangan bundling kuat untuk {chosen_sku} pada rentang filter ini.")
        else:
            for _, rr in recs.iterrows():
                con = str(rr["consequents"])
                con_parts = [p.strip() for p in con.split(",") if p.strip()]
                con_total = sum(float(avg_price_map.get(p, 0.0)) for p in con_parts)
                est_bundle = (float(avg_price_map.get(chosen_sku, 0.0)) + con_total) * 0.95
                st.markdown(
                    f'<div class="kt-info-card" style="padding:11px 14px;margin-bottom:8px;color:{pal["text"]};">'
                    f'<div style="font-weight:700;font-size:0.88rem;overflow-wrap:anywhere;">{chosen_sku} + {con}</div>'
                    f'<div style="font-size:0.78rem;color:{pal["text_muted"]};">{sku_name_map.get(con, con)}</div>'
                    f'<div style="margin-top:6px;display:flex;flex-wrap:wrap;gap:6px 12px;font-size:0.78rem;">'
                    f'<span>Lift: <b>{rr["lift"]:.2f}x</b></span>'
                    f'<span>Conf: <b>{rr["confidence"]*100:.1f}%</b></span>'
                    f'<span>Est. Bundle (-5%): <b>{fmt_rupiah(est_bundle)}</b></span>'
                    f'</div></div>',
                    unsafe_allow_html=True,
                )

    if not rules_filtered.empty:
        st.dataframe(
            rules_filtered.rename(
                columns={
                    "antecedents": "Produk Pemicu",
                    "consequents": "Rekomendasi Pasangan",
                    "support": "Support",
                    "confidence": "Confidence",
                    "lift": "Lift",
                }
            ),
            use_container_width=True,
            hide_index=True,
        )


# ================= TAB 4: Status PO & Pengiriman ===========================
elif active_tab == TAB_PO:
    render_section_header(
        "Pemantauan DP 50%, Loyalitas Repeat Buyer, & Lead Time PO",
        "Kendali arus kas pre-order, retensi pelanggan, dan ketepatan waktu produksi/pengiriman.",
        icon_name="truck",
        dark_mode=dark_mode,
    )

    total_dp = float(df_filtered["dp_amount"].sum())
    sisa_pelunasan = max(0.0, total_rev - total_dp)
    avg_lead = float(df_filtered["order_lead_time_days"].mean())

    s1, s2, s3 = st.columns(3)
    with s1:
        mark_layout_row("kt-kpi-3-row")
        render_kpi_card("Estimasi DP 50% Terkumpul", fmt_rupiah(total_dp), delta="Pembayaran awal PO", icon_name="wallet", dark_mode=dark_mode)
    with s2:
        render_kpi_card("Estimasi Pelunasan 50%", fmt_rupiah(sisa_pelunasan), delta="Piutang saat kirim", icon_name="clock", dark_mode=dark_mode, delta_positive=False)
    with s3:
        render_kpi_card("Rata-rata Lead Time", f"{avg_lead:.1f} hari", delta="Order hingga kirim", icon_name="truck", dark_mode=dark_mode, delta_positive=avg_lead <= 10.0)

    st.markdown("<div style='height:10px'></div>", unsafe_allow_html=True)

    po_l, po_r = st.columns([1.2, 1])
    with po_l:
        mark_layout_row("kt-chart-pair")
        status_df = (
            df_filtered.groupby("status", as_index=False)
            .agg(orders=("order_id", "nunique"), dp_total=("dp_amount", "sum"), rev_total=("net_product_revenue", "sum"))
            .sort_values("orders", ascending=False)
        )
        fig_status = go.Figure(
            go.Bar(
                x=status_df["status"],
                y=status_df["orders"],
                marker_color=pal["secondary"],
                name="Pesanan",
                hovertemplate="Order: %{y:,}<extra></extra>",
            )
        )
        fig_status.update_layout(title="Distribusi Status Pesanan PO", yaxis_title="Jumlah Order")
        fig_status = apply_kriyatrack_plotly_theme(fig_status, hovermode="x unified", dark_mode=dark_mode, height=340)
        render_plotly(fig_status, key=f"kt_status_{theme_tag}")

    with po_r:
        buyer_orders = df_filtered.groupby(["buyer_id", "is_repeat_buyer"], as_index=False)["order_id"].nunique()
        rep_summary = buyer_orders.groupby("is_repeat_buyer", as_index=False)["buyer_id"].nunique()
        rep_summary["segment"] = rep_summary["is_repeat_buyer"].map({True: "Repeat Buyer", False: "Pembeli Baru"})
        fig_rep = go.Figure(
            go.Pie(
                labels=rep_summary["segment"],
                values=rep_summary["buyer_id"],
                hole=0.58,
                textposition="inside",
                textinfo="percent",
                marker=dict(colors=[pal["primary"], pal["soft"]]),
                hovertemplate="%{label}: %{value} pembeli (%{percent})<extra></extra>",
            )
        )
        fig_rep.update_layout(title="Komposisi Repeat vs New Buyer")
        fig_rep = apply_kriyatrack_plotly_theme(
            fig_rep,
            hovermode="closest",
            dark_mode=dark_mode,
            height=340,
            legend_pos="bottom",
            bottom_margin=72,
        )
        render_plotly(fig_rep, key=f"kt_rep_{theme_tag}")

    lt_l, lt_r = st.columns([1.15, 1])
    with lt_l:
        mark_layout_row("kt-chart-pair")
        fig_lt = go.Figure(
            go.Histogram(
                x=df_filtered["order_lead_time_days"],
                nbinsx=15,
                marker_color=pal["accent"],
                name="Distribusi Lead Time",
                hovertemplate="Hari: %{x}<br>Item: %{y}<extra></extra>",
            )
        )
        fig_lt.update_layout(title="Distribusi Lead Time Pengiriman (Hari)", xaxis_title="Hari", yaxis_title="Frekuensi")
        fig_lt = apply_kriyatrack_plotly_theme(fig_lt, hovermode="x unified", dark_mode=dark_mode, height=340)
        render_plotly(fig_lt, key=f"kt_lt_{theme_tag}")

    with lt_r:
        city_lt = (
            df_filtered.groupby("city", as_index=False)
            .agg(avg_lead=("order_lead_time_days", "mean"), orders=("order_id", "nunique"))
            .sort_values("avg_lead", ascending=True)
            .head(10)
        )
        fig_city = go.Figure(
            go.Bar(
                y=city_lt["city"],
                x=city_lt["avg_lead"],
                orientation="h",
                marker_color=pal["primary"],
                name="Rata-rata Hari",
                hovertemplate="Lead time: %{x:.1f} hari<extra></extra>",
            )
        )
        fig_city.update_layout(title="Rata-rata Lead Time per Kota", xaxis_title="Hari")
        fig_city = apply_kriyatrack_plotly_theme(fig_city, hovermode="y unified", dark_mode=dark_mode, height=340)
        render_plotly(fig_city, key=f"kt_city_{theme_tag}")

    po_recap = (
        df_filtered.groupby("open_po_session", as_index=False)
        .agg(
            orders=("order_id", "nunique"),
            gross_rev=("net_product_revenue", "sum"),
            dp_50=("dp_amount", "sum"),
            avg_lead=("order_lead_time_days", "mean"),
        )
        .sort_values("open_po_session", ascending=False)
    )
    po_recap["sisa_pelunasan"] = (po_recap["gross_rev"] - po_recap["dp_50"]).clip(lower=0.0)
    po_recap["avg_lead"] = po_recap["avg_lead"].round(1)

    st.dataframe(
        po_recap.rename(
            columns={
                "open_po_session": "Sesi Open PO",
                "orders": "Jumlah Order",
                "gross_rev": "Total Nilai (Rp)",
                "dp_50": "DP 50% (Rp)",
                "sisa_pelunasan": "Sisa Pelunasan (Rp)",
                "avg_lead": "Rata-rata Lead Time (Hari)",
            }
        ),
        use_container_width=True,
        hide_index=True,
    )

    st.download_button(
        "Unduh Rekap Sesi PO (CSV)",
        data=po_recap.to_csv(index=False).encode("utf-8"),
        file_name="kriyatrack_rekap_po.csv",
        mime="text/csv",
    )