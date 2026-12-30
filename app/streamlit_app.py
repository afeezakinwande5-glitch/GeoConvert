from __future__ import annotations

import tempfile
from datetime import datetime
from pathlib import Path

import geopandas as gpd
import pandas as pd
import streamlit as st

from geodev_crs.engine import transform_point
from geodev_crs.io_handler import SUPPORTED_FORMATS, transform_file
from geodev_crs.presets import get_crs_list, get_preset, resolve_crs


# ============================================================
# PAGE CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="GeoConvert | Coordinate Transformation",
    page_icon="🌐",
    layout="wide",
    initial_sidebar_state="expanded",
)


# ============================================================
# DESIGN SYSTEM — PREMIUM ENTERPRISE
# ============================================================

st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&family=Space+Grotesk:wght@500;600;700&display=swap');

    :root {
        --gc-bg: #101B2D;
        --gc-panel: #182A42;
        --gc-panel-2: #1D334F;
        --gc-border: #2B405B;
        --gc-blue: #2878E5;
        --gc-teal: #18B6A4;
        --gc-gold: #F0B95A;
        --gc-text: #E8EEF7;
        --gc-muted: #9EADC1;
    }

    html, body, [class*="css"] {
        font-family: 'DM Sans', sans-serif;
    }

    .stApp {
        background: var(--gc-bg);
        color: var(--gc-text);
    }

    [data-testid="stHeader"] {
        background: rgba(16, 27, 45, 0.96);
    }

    [data-testid="stSidebar"] {
        background: #0C1727;
        border-right: 1px solid var(--gc-border);
    }

    [data-testid="stSidebar"] > div:first-child {
        padding-top: 1.25rem;
    }

    [data-testid="stSidebar"] * {
        color: var(--gc-text);
    }

    .gc-brand {
        font-family: 'Space Grotesk', sans-serif;
        font-size: 1.8rem;
        font-weight: 700;
        letter-spacing: -1.2px;
        color: #FFFFFF;
        line-height: 1.1;
    }

    .gc-brand span { color: var(--gc-teal); }

    .gc-brand-sub {
        color: var(--gc-muted);
        font-size: 0.72rem;
        letter-spacing: 1.7px;
        text-transform: uppercase;
        margin-top: 0.35rem;
    }

    .gc-topline {
        display: flex;
        justify-content: space-between;
        align-items: center;
        gap: 1rem;
        padding: 0.25rem 0 1.1rem 0;
        border-bottom: 1px solid var(--gc-border);
        margin-bottom: 1.5rem;
    }

    .gc-eyebrow {
        color: var(--gc-teal);
        font-size: 0.7rem;
        font-weight: 700;
        letter-spacing: 1.8px;
        text-transform: uppercase;
        margin-bottom: 0.35rem;
    }

    .gc-page-title {
        color: #FFFFFF;
        font-family: 'Space Grotesk', sans-serif;
        font-size: 1.65rem;
        font-weight: 700;
        letter-spacing: -0.6px;
        margin: 0;
    }

    .gc-page-subtitle {
        color: var(--gc-muted);
        font-size: 0.9rem;
        margin-top: 0.35rem;
    }

    .gc-hero {
        background: linear-gradient(115deg, #182E4A 0%, #1A4262 100%);
        border: 1px solid #315878;
        border-radius: 18px;
        padding: 2rem 2.1rem;
        margin: 0.4rem 0 1.6rem 0;
        position: relative;
        overflow: hidden;
    }

    .gc-hero:after {
        content: "";
        position: absolute;
        width: 220px;
        height: 220px;
        border: 1px solid rgba(24,182,164,0.18);
        border-radius: 50%;
        right: -65px;
        top: -105px;
        box-shadow: 0 0 0 25px rgba(24,182,164,0.035),
                    0 0 0 50px rgba(24,182,164,0.025);
    }

    .gc-hero-kicker {
        color: #8EDFD5;
        font-size: 0.72rem;
        font-weight: 700;
        letter-spacing: 1.8px;
        text-transform: uppercase;
    }

    .gc-hero h1 {
        color: #FFFFFF;
        font-family: 'Space Grotesk', sans-serif;
        font-size: clamp(1.8rem, 3vw, 2.5rem);
        line-height: 1.15;
        letter-spacing: -1.1px;
        margin: 0.65rem 0 0.7rem 0;
        max-width: 760px;
    }

    .gc-hero p {
        color: #C4D6E8;
        font-size: 0.96rem;
        line-height: 1.65;
        max-width: 760px;
        margin-bottom: 0;
    }

    .gc-section-kicker {
        color: var(--gc-teal);
        font-size: 0.68rem;
        font-weight: 700;
        letter-spacing: 1.6px;
        text-transform: uppercase;
        margin: 0 0 0.3rem 0;
    }

    .gc-section-title {
        color: #F7FAFF;
        font-family: 'Space Grotesk', sans-serif;
        font-size: 1.22rem;
        font-weight: 700;
        margin: 0 0 0.9rem 0;
    }

    .gc-metric {
        background: linear-gradient(145deg, #182A42, #15243A);
        border: 1px solid var(--gc-border);
        border-radius: 14px;
        padding: 1.15rem 1.2rem;
        min-height: 126px;
    }

    .gc-metric-label {
        color: var(--gc-muted);
        font-size: 0.68rem;
        font-weight: 700;
        letter-spacing: 1.15px;
        text-transform: uppercase;
    }

    .gc-metric-value {
        color: #FFFFFF;
        font-family: 'Space Grotesk', sans-serif;
        font-size: 1.9rem;
        font-weight: 700;
        margin-top: 0.35rem;
        line-height: 1.15;
    }

    .gc-metric-note {
        color: var(--gc-muted);
        font-size: 0.76rem;
        margin-top: 0.45rem;
    }

    .gc-tool-card {
        background: #15243A;
        border: 1px solid var(--gc-border);
        border-radius: 14px;
        padding: 1.15rem 1.2rem;
        min-height: 150px;
    }

    .gc-tool-number {
        color: var(--gc-teal);
        font-family: 'Space Grotesk', sans-serif;
        font-size: 0.75rem;
        font-weight: 700;
        letter-spacing: 1.4px;
    }

    .gc-tool-title {
        color: #FFFFFF;
        font-size: 1rem;
        font-weight: 700;
        margin: 0.7rem 0 0.4rem 0;
    }

    .gc-tool-copy {
        color: var(--gc-muted);
        font-size: 0.82rem;
        line-height: 1.55;
    }

    .gc-panel {
        background: #15243A;
        border: 1px solid var(--gc-border);
        border-radius: 15px;
        padding: 1.2rem;
    }

    .gc-panel-label {
        color: var(--gc-muted);
        font-size: 0.68rem;
        font-weight: 700;
        letter-spacing: 1.2px;
        text-transform: uppercase;
    }

    .gc-result {
        background: linear-gradient(145deg, #123A3B, #142F3C);
        border: 1px solid #24766D;
        border-radius: 14px;
        padding: 1.15rem 1.25rem;
        min-height: 116px;
    }

    .gc-result-label {
        color: #8EDFD5;
        font-size: 0.68rem;
        font-weight: 700;
        letter-spacing: 1.1px;
        text-transform: uppercase;
    }

    .gc-result-value {
        color: #FFFFFF;
        font-family: 'Space Grotesk', sans-serif;
        font-size: clamp(1.35rem, 2.2vw, 1.9rem);
        font-weight: 700;
        margin-top: 0.45rem;
        overflow-wrap: anywhere;
    }

    .gc-note {
        background: #192D45;
        border-left: 3px solid var(--gc-blue);
        border-radius: 7px;
        padding: 0.8rem 1rem;
        color: #C5D3E4;
        font-size: 0.82rem;
        line-height: 1.55;
    }

    .gc-status {
        display: inline-block;
        background: rgba(24,182,164,0.12);
        color: #7DDFD2;
        border: 1px solid rgba(24,182,164,0.32);
        border-radius: 999px;
        padding: 0.25rem 0.65rem;
        font-size: 0.68rem;
        font-weight: 700;
        letter-spacing: 0.4px;
    }

    .gc-footer {
        color: #71839B;
        font-size: 0.72rem;
        border-top: 1px solid var(--gc-border);
        padding-top: 1rem;
        margin-top: 2.5rem;
    }

    .stButton > button, .stDownloadButton > button {
        border-radius: 9px;
        min-height: 2.7rem;
        font-weight: 700;
        border: 1px solid #397FD0;
        transition: all 120ms ease-in-out;
    }

    .stButton > button[kind="primary"] {
        background: var(--gc-blue);
        color: white;
    }

    .stButton > button[kind="primary"]:hover {
        background: #3989F0;
        border-color: #3989F0;
        color: white;
    }

    .stDownloadButton > button {
        background: #14564F;
        color: white;
        border: 1px solid #287D72;
    }

    .stDownloadButton > button:hover {
        background: #1B7065;
        color: white;
        border-color: #36A092;
    }

    div[data-baseweb="select"] > div,
    div[data-baseweb="input"] > div,
    div[data-baseweb="textarea"] > div {
        background: #172A42;
        border-color: #344B68;
        border-radius: 9px;
    }

    input, textarea {
        color: #E8EEF7 !important;
    }

    [data-testid="stDataFrame"] {
        border: 1px solid var(--gc-border);
        border-radius: 10px;
        overflow: hidden;
    }

    [data-testid="stMetric"] {
        background: #15243A;
        border: 1px solid var(--gc-border);
        border-radius: 12px;
        padding: 0.8rem;
    }

    .stTabs [data-baseweb="tab-list"] {
        gap: 0.5rem;
    }

    .stTabs [data-baseweb="tab"] {
        background: #15243A;
        border-radius: 8px 8px 0 0;
        padding: 0.55rem 1rem;
    }

    hr {
        border-color: var(--gc-border);
    }

    [data-testid="stCaptionContainer"] {
        color: var(--gc-muted);
    }

    @media (max-width: 900px) {
        .gc-hero { padding: 1.4rem; }
        .gc-page-title { font-size: 1.35rem; }
    }
    </style>
    """,
    unsafe_allow_html=True,
)


# ============================================================
# APPLICATION HELPERS
# ============================================================

try:
    CRS_OPTIONS = get_crs_list()
except Exception as exc:
    st.error(f"Unable to load CRS presets: {exc}")
    st.stop()

if not CRS_OPTIONS:
    st.error("No CRS presets are available. Check the presets module.")
    st.stop()


def crs_code(label: str):
    return resolve_crs(label)


def preferred_crs_index(keyword: str) -> int:
    for index, item in enumerate(CRS_OPTIONS):
        if keyword.lower() in str(item).lower():
            return index
    return 0


def format_number(value: float, decimals: int = 3) -> str:
    return f"{value:,.{decimals}f}"


def page_header(eyebrow: str, title: str, subtitle: str) -> None:
    st.markdown(
        f"""
        <div class="gc-topline">
            <div>
                <div class="gc-eyebrow">{eyebrow}</div>
                <div class="gc-page-title">{title}</div>
                <div class="gc-page-subtitle">{subtitle}</div>
            </div>
            <div><span class="gc-status">GEOCONVERT WORKSPACE</span></div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def section_heading(kicker: str, title: str) -> None:
    st.markdown(
        f'<div class="gc-section-kicker">{kicker}</div>'
        f'<div class="gc-section-title">{title}</div>',
        unsafe_allow_html=True,
    )


def metric_card(label: str, value: str, note: str) -> None:
    st.markdown(
        f"""
        <div class="gc-metric">
            <div class="gc-metric-label">{label}</div>
            <div class="gc-metric-value">{value}</div>
            <div class="gc-metric-note">{note}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def tool_card(number: str, title: str, description: str) -> None:
    st.markdown(
        f"""
        <div class="gc-tool-card">
            <div class="gc-tool-number">WORKFLOW {number}</div>
            <div class="gc-tool-title">{title}</div>
            <div class="gc-tool-copy">{description}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def add_history(entry: dict) -> None:
    history = st.session_state.get("gc_history", [])
    history.insert(0, entry)
    st.session_state.gc_history = history[:10]


def swap_point_crs() -> None:
    source = st.session_state.get("point_source")
    target = st.session_state.get("point_target")
    if source and target:
        st.session_state.point_source = target
        st.session_state.point_target = source


# ============================================================
# SESSION STATE
# ============================================================

if "gc_history" not in st.session_state:
    st.session_state.gc_history = []

if "point_source" not in st.session_state:
    st.session_state.point_source = CRS_OPTIONS[preferred_crs_index("4326")]

if "point_target" not in st.session_state:
    st.session_state.point_target = CRS_OPTIONS[preferred_crs_index("32631")]


# ============================================================
# SIDEBAR
# ============================================================

with st.sidebar:
    st.markdown(
        """
        <div class="gc-brand">Geo<span>Convert</span></div>
        <div class="gc-brand-sub">Geospatial transformation platform</div>
        """,
        unsafe_allow_html=True,
    )
    st.write("")
    st.divider()

    st.caption("NAVIGATION")
    page = st.radio(
        "Workspace navigation",
        [
            "Overview",
            "Coordinate Studio",
            "Dataset Transformation",
            "CRS Library",
            "Activity",
            "Documentation",
        ],
        label_visibility="collapsed",
        key="gc_navigation",
    )

    st.divider()
    st.caption("PLATFORM COMPONENTS")
    st.markdown(
        """
        <div style="font-size:0.82rem; line-height:2.0; color:#A8B7CA;">
        <span style="color:#18B6A4;">●</span> PyProj transformation engine<br>
        <span style="color:#18B6A4;">●</span> GeoPandas processing<br>
        <span style="color:#18B6A4;">●</span> Streamlit interface<br>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.divider()
    st.caption("PROJECT")
    st.markdown("**GeoConvert · v0.1.0**")
    st.caption("Coordinate Reference System transformation.")
    st.caption("Designed for geospatial workflows.")


# ============================================================
# OVERVIEW
# ============================================================

if page == "Overview":
    st.markdown(
        """
        <div class="gc-hero">
            <div class="gc-hero-kicker">GEOSPATIAL WORKSPACE / 01</div>
            <h1>Coordinate intelligence for every workflow.</h1>
            <p>
                Transform individual coordinates and geospatial datasets between
                supported Coordinate Reference Systems. Configure your workflow,
                inspect your data, and export transformation results from one workspace.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    section_heading("PLATFORM OVERVIEW", "Your transformation workspace")

    metric_cols = st.columns(3)
    with metric_cols[0]:
        metric_card(
            "Available CRS presets",
            str(len(CRS_OPTIONS)),
            "Preset definitions currently loaded",
        )
    with metric_cols[1]:
        metric_card(
            "Supported file formats",
            str(len(SUPPORTED_FORMATS)),
            "Tabular and geospatial formats",
        )
    with metric_cols[2]:
        metric_card(
            "Transformation engine",
            "PyProj",
            "Coordinate operations and CRS handling",
        )

    st.write("")
    section_heading("WORKSPACE TOOLS", "Choose a workflow")

    tool_cols = st.columns(2, gap="medium")
    with tool_cols[0]:
        tool_card(
            "01",
            "Coordinate Studio",
            "Convert a single coordinate pair with clear source and target CRS settings.",
        )
    with tool_cols[1]:
        tool_card(
            "02",
            "Dataset Transformation",
            "Inspect and transform coordinate tables or supported geospatial datasets.",
        )

    st.write("")
    tool_cols = st.columns(2, gap="medium")
    with tool_cols[0]:
        tool_card(
            "03",
            "CRS Library",
            "Explore available CRS definitions, coordinate system types, authorities, and units.",
        )
    with tool_cols[1]:
        tool_card(
            "04",
            "Activity",
            "Review recent transformations performed during this application session.",
        )

    st.write("")
    st.markdown(
        """
        <div class="gc-note">
            <strong>Surveying note:</strong> A successful mathematical transformation
            does not by itself establish survey accuracy. Confirm the source CRS,
            datum, area of use, and applicable transformation operation before
            relying on coordinates for professional work.
        </div>
        """,
        unsafe_allow_html=True,
    )


# ============================================================
# COORDINATE STUDIO
# ============================================================

elif page == "Coordinate Studio":
    page_header(
        "TRANSFORMATION WORKSPACE",
        "Coordinate Studio",
        "Convert a coordinate pair between supported coordinate reference systems.",
    )

    section_heading("01 / REFERENCE SYSTEMS", "Configure the transformation")

    source_col, swap_col, target_col = st.columns([5, 1, 5], vertical_alignment="bottom")

    with source_col:
        st.markdown("**SOURCE CRS**")
        source_label = st.selectbox(
            "Input coordinate reference system",
            CRS_OPTIONS,
            key="point_source",
            label_visibility="collapsed",
        )

    with swap_col:
        st.write("")
        st.button(
            "⇄",
            help="Swap source and target CRS",
            use_container_width=True,
            on_click=swap_point_crs,
        )

    with target_col:
        st.markdown("**TARGET CRS**")
        target_label = st.selectbox(
            "Output coordinate reference system",
            CRS_OPTIONS,
            key="point_target",
            label_visibility="collapsed",
        )

    st.write("")
    st.markdown(
        f"""
        <div class="gc-note">
            <strong>Transformation path</strong><br>
            {source_label} &nbsp; <span style="color:#18B6A4;">→</span> &nbsp; {target_label}
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.write("")
    section_heading("02 / COORDINATE INPUT", "Enter the coordinate values")
    st.caption(
        "For geographic coordinates, X is longitude and Y is latitude. "
        "For most projected systems, X is Easting and Y is Northing."
    )

    input_col, help_col = st.columns([2, 1])
    with input_col:
        x_col, y_col = st.columns(2)
        with x_col:
            x_value = st.number_input(
                "X coordinate",
                value=3.9,
                format="%.8f",
                key="point_x",
            )
        with y_col:
            y_value = st.number_input(
                "Y coordinate",
                value=7.5,
                format="%.8f",
                key="point_y",
            )

    with help_col:
        st.markdown(
            """
            <div class="gc-panel">
                <div class="gc-panel-label">INPUT CHECK</div>
                <p style="color:#C5D3E4;font-size:0.82rem;line-height:1.6;margin-top:0.65rem;">
                    Check the coordinate order and confirm that the selected
                    source CRS matches the origin of your values.
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    run_transform = st.button(
        "Run coordinate transformation",
        type="primary",
        use_container_width=True,
    )

    if run_transform:
        try:
            source_crs = crs_code(source_label)
            target_crs = crs_code(target_label)

            with st.spinner("Calculating transformed coordinates..."):
                result = transform_point(
                    x_value,
                    y_value,
                    source_crs,
                    target_crs,
                )

            st.success("Transformation completed.")
            section_heading("03 / TRANSFORMATION OUTPUT", "Result coordinates")

            out_x, out_y = st.columns(2)
            with out_x:
                st.markdown(
                    f"""
                    <div class="gc-result">
                        <div class="gc-result-label">OUTPUT X / EASTING</div>
                        <div class="gc-result-value">{format_number(result["x"])}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
            with out_y:
                st.markdown(
                    f"""
                    <div class="gc-result">
                        <div class="gc-result-label">OUTPUT Y / NORTHING</div>
                        <div class="gc-result-value">{format_number(result["y"])}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

            output_df = pd.DataFrame(
                [{
                    "Input_X": x_value,
                    "Input_Y": y_value,
                    "Output_X": result["x"],
                    "Output_Y": result["y"],
                    "Source_CRS": str(source_label),
                    "Target_CRS": str(target_label),
                }]
            )

            st.write("")
            detail_tab, table_tab = st.tabs(["Transformation details", "Result table"])
            with detail_tab:
                st.json(
                    {
                        "source_crs": str(source_label),
                        "target_crs": str(target_label),
                        "input": {"x": x_value, "y": y_value},
                        "output": {"x": result["x"], "y": result["y"]},
                    }
                )
            with table_tab:
                st.dataframe(output_df, use_container_width=True, hide_index=True)

            st.download_button(
                "Download coordinate result (CSV)",
                output_df.to_csv(index=False).encode("utf-8"),
                file_name="geoconvert_coordinate_result.csv",
                mime="text/csv",
                use_container_width=True,
            )

            add_history(
                {
                    "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "workflow": "Single coordinate",
                    "source": str(source_label),
                    "target": str(target_label),
                    "status": "Completed",
                }
            )

        except Exception as error:
            st.error(f"Transformation failed: {error}")


# ============================================================
# DATASET TRANSFORMATION
# ============================================================

elif page == "Dataset Transformation":
    page_header(
        "DATA PROCESSING WORKSPACE",
        "Dataset Transformation",
        "Inspect an uploaded dataset, configure its CRS, and export transformed data.",
    )

    section_heading("01 / INPUT DATA", "Upload your dataset")

    uploaded_file = st.file_uploader(
        "Choose a supported file",
        type=["csv", "xlsx", "geojson", "gpkg", "zip"],
        help=(
            "Supported uploads: CSV, XLSX, GeoJSON, GeoPackage, "
            "and zipped Shapefile."
        ),
    )

    if uploaded_file is None:
        st.markdown(
            """
            <div class="gc-panel">
                <div class="gc-panel-label">AWAITING DATASET</div>
                <p style="color:#C5D3E4;margin:0.6rem 0 0 0;">
                    Upload a file to begin the inspection and transformation workflow.
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )
    else:
        extension = Path(uploaded_file.name).suffix.lower()
        allowed_extensions = {".csv", ".xlsx", ".geojson", ".gpkg", ".zip"}

        if extension not in allowed_extensions:
            st.error("This file type is not supported by the current upload workflow.")
            st.stop()

        if uploaded_file.size > 50 * 1024 * 1024:
            st.error("The maximum supported upload size is 50 MB.")
            st.stop()

        st.success(
            f"File received: {uploaded_file.name} "
            f"· {uploaded_file.size / 1024:,.1f} KB"
        )

        tabular = extension in {".csv", ".xlsx"}

        with tempfile.TemporaryDirectory() as temp_dir:
            input_path = Path(temp_dir) / uploaded_file.name
            input_path.write_bytes(uploaded_file.getvalue())

            x_column = None
            y_column = None
            source_crs_argument = None
            detected_crs = None
            selected_source_label = None

            section_heading("02 / DATA INSPECTION", "Review dataset structure")

            if tabular:
                try:
                    if extension == ".csv":
                        preview = pd.read_csv(input_path, nrows=10)
                    else:
                        preview = pd.read_excel(input_path, nrows=10)

                    st.caption("First 10 rows")
                    st.dataframe(preview, use_container_width=True, hide_index=True)

                    st.caption(
                        "CSV and Excel files do not normally store CRS metadata. "
                        "You must identify the CRS of the coordinate columns."
                    )

                    section_heading("03 / TRANSFORMATION SETTINGS", "Define coordinate settings")

                    source_col, target_col = st.columns(2)
                    with source_col:
                        selected_source_label = st.selectbox(
                            "Source CRS",
                            CRS_OPTIONS,
                            index=preferred_crs_index("4326"),
                            key="dataset_source_tabular",
                        )
                    with target_col:
                        target_label = st.selectbox(
                            "Target CRS",
                            CRS_OPTIONS,
                            index=preferred_crs_index("32631"),
                            key="dataset_target_tabular",
                        )

                    columns = list(preview.columns)
                    if len(columns) < 2:
                        st.error("The uploaded table must contain at least two columns.")
                        st.stop()

                    x_index = 0
                    y_index = 1
                    for index, column in enumerate(columns):
                        name = str(column).lower()
                        if any(term in name for term in ["longitude", "lon", "easting", "east"]):
                            x_index = index
                        if any(term in name for term in ["latitude", "lat", "northing", "north"]):
                            y_index = index

                    x_select, y_select = st.columns(2)
                    with x_select:
                        selected_x = st.selectbox(
                            "X coordinate column",
                            columns,
                            index=x_index,
                            key="dataset_x_column",
                        )
                    with y_select:
                        selected_y = st.selectbox(
                            "Y coordinate column",
                            columns,
                            index=y_index,
                            key="dataset_y_column",
                        )

                    if selected_x == selected_y:
                        st.error("Select two different columns for X and Y.")
                        st.stop()

                    x_column = selected_x
                    y_column = selected_y
                    source_crs_argument = crs_code(selected_source_label)

                except Exception as error:
                    st.error(f"Could not inspect the tabular file: {error}")
                    st.stop()

            else:
                try:
                    if extension == ".zip":
                        preview_gdf = gpd.read_file(f"zip://{input_path.as_posix()}")
                    else:
                        preview_gdf = gpd.read_file(input_path)

                    detected_crs = preview_gdf.crs

                    preview_attributes = pd.DataFrame(
                        preview_gdf.drop(columns="geometry", errors="ignore")
                    ).head(10)
                    st.caption("First 10 features / attribute records")
                    st.dataframe(
                        preview_attributes,
                        use_container_width=True,
                        hide_index=True,
                    )

                    stat_cols = st.columns(3)
                    with stat_cols[0]:
                        st.metric("Features", f"{len(preview_gdf):,}")
                    with stat_cols[1]:
                        st.metric("Geometry type", ", ".join(
                            sorted(preview_gdf.geom_type.dropna().unique())
                        ) or "Not identified")
                    with stat_cols[2]:
                        st.metric("Source CRS", str(detected_crs) if detected_crs else "Missing")

                    if detected_crs:
                        st.success(f"Source CRS detected: {detected_crs}")
                    else:
                        st.warning(
                            "No CRS metadata was detected. Specify the actual source CRS "
                            "before processing this dataset."
                        )

                    section_heading("03 / TRANSFORMATION SETTINGS", "Choose target CRS")

                    target_label = st.selectbox(
                        "Target CRS",
                        CRS_OPTIONS,
                        index=preferred_crs_index("32631"),
                        key="dataset_target_vector",
                    )

                    if not detected_crs:
                        selected_source_label = st.selectbox(
                            "Specify the actual source CRS",
                            CRS_OPTIONS,
                            index=preferred_crs_index("4326"),
                            key="dataset_source_vector",
                        )
                        source_crs_argument = crs_code(selected_source_label)

                    st.caption(
                        "When geospatial CRS metadata exists, GeoConvert uses that "
                        "metadata as the source CRS. It does not silently replace it."
                    )

                except Exception as error:
                    st.error(f"Could not inspect the geospatial file: {error}")
                    st.stop()

            st.write("")
            section_heading("04 / PROCESSING", "Transform and export")

            if st.button(
                "Start dataset transformation",
                type="primary",
                use_container_width=True,
            ):
                if extension == ".zip":
                    output_name = "geoconvert_transformed_shapefile.zip"
                else:
                    output_name = f"geoconvert_transformed{extension}"

                output_path = Path(temp_dir) / output_name
                progress = st.progress(0, text="Preparing transformation...")

                try:
                    progress.progress(20, text="Reading input dataset...")

                    transform_file(
                        input_path=str(input_path),
                        output_path=str(output_path),
                        target_crs=crs_code(target_label),
                        source_crs=source_crs_argument,
                        x_column=x_column,
                        y_column=y_column,
                    )

                    progress.progress(85, text="Preparing transformed output...")

                    if not output_path.exists():
                        raise FileNotFoundError(
                            "The transformation did not create the expected output file."
                        )

                    output_bytes = output_path.read_bytes()
                    progress.progress(100, text="Transformation completed.")

                    st.success("Dataset transformation completed.")
                    st.download_button(
                        "Download transformed dataset",
                        data=output_bytes,
                        file_name=output_name,
                        mime="application/octet-stream",
                        use_container_width=True,
                    )
                    st.caption(f"Output file size: {len(output_bytes) / 1024:,.1f} KB")

                    try:
                        if tabular and extension == ".csv":
                            output_preview = pd.read_csv(output_path)
                        elif tabular and extension == ".xlsx":
                            output_preview = pd.read_excel(output_path)
                        else:
                            output_gdf = gpd.read_file(output_path)
                            output_preview = pd.DataFrame(
                                output_gdf.drop(columns="geometry", errors="ignore")
                            )

                        section_heading("05 / OUTPUT REVIEW", "Preview transformed data")
                        st.dataframe(
                            output_preview.head(20),
                            use_container_width=True,
                            hide_index=True,
                        )
                    except Exception:
                        st.info(
                            "The output file was created, but an in-app preview "
                            "could not be generated for this format."
                        )

                    add_history(
                        {
                            "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                            "workflow": f"Dataset ({extension})",
                            "source": str(selected_source_label or detected_crs or "Dataset CRS"),
                            "target": str(target_label),
                            "status": "Completed",
                        }
                    )

                except Exception as error:
                    progress.empty()
                    st.error(f"Transformation failed: {error}")


# ============================================================
# CRS LIBRARY
# ============================================================

elif page == "CRS Library":
    page_header(
        "REFERENCE SYSTEMS",
        "CRS Library",
        "Explore the coordinate reference system presets currently available in GeoConvert.",
    )

    section_heading("CRS CATALOGUE", "Select a coordinate reference system")

    selected_crs = st.selectbox("CRS preset", CRS_OPTIONS)

    try:
        crs = crs_code(selected_crs)
        preset = get_preset(selected_crs)

        col_a, col_b = st.columns(2)
        with col_a:
            st.markdown("**IDENTIFICATION**")
            st.markdown(
                f"""
                <div class="gc-panel">
                    <div class="gc-panel-label">SELECTED PRESET</div>
                    <div style="font-size:1.1rem;font-weight:700;color:white;margin-top:0.4rem;">
                        {selected_crs}
                    </div>
                    <div style="color:#9EADC1;font-size:0.8rem;margin-top:0.5rem;">
                        Authority: {crs.to_authority() or "Not identified"}
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        with col_b:
            st.markdown("**COORDINATE SYSTEM CHARACTERISTICS**")
            unit = crs.axis_info[0].unit_name if crs.axis_info else "Not specified"
            system_type = "Geographic" if crs.is_geographic else "Projected"
            st.markdown(
                f"""
                <div class="gc-panel">
                    <div class="gc-panel-label">SYSTEM TYPE</div>
                    <div style="font-size:1.1rem;font-weight:700;color:white;margin-top:0.4rem;">
                        {system_type}
                    </div>
                    <div style="color:#9EADC1;font-size:0.8rem;margin-top:0.5rem;">
                        Axis unit: {unit}
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        st.write("")
        section_heading("DEFINITION", "CRS preset details")
        if isinstance(preset, dict):
            st.json(preset)
        else:
            st.write(preset)

        st.markdown(
            """
            <div class="gc-note">
                <strong>Verification matters:</strong> Availability in the preset library
                is not the same as independent validation against survey control points.
                In particular, do not treat an unverified local grid definition as
                survey-grade until its parameters and control-point performance have
                been checked.
            </div>
            """,
            unsafe_allow_html=True,
        )

    except Exception as error:
        st.error(f"Could not retrieve CRS information: {error}")


# ============================================================
# ACTIVITY
# ============================================================

elif page == "Activity":
    page_header(
        "SESSION MONITOR",
        "Transformation Activity",
        "Review transformations completed during the current application session.",
    )

    history = st.session_state.get("gc_history", [])

    if history:
        section_heading("RECENT OPERATIONS", f"{len(history)} recent transformation(s)")
        history_df = pd.DataFrame(history)
        st.dataframe(
            history_df,
            use_container_width=True,
            hide_index=True,
        )
        if st.button("Clear session activity"):
            st.session_state.gc_history = []
            st.rerun()
    else:
        st.markdown(
            """
            <div class="gc-panel">
                <div class="gc-panel-label">NO ACTIVITY YET</div>
                <p style="color:#C5D3E4;margin:0.6rem 0 0 0;">
                    Completed coordinate and dataset transformations will appear here
                    during this session.
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.caption(
        "Activity is stored in the active Streamlit session only. "
        "It is not a permanent database or cross-session audit log."
    )


# ============================================================
# DOCUMENTATION
# ============================================================

elif page == "Documentation":
    page_header(
        "HELP & GUIDANCE",
        "GeoConvert Documentation",
        "Understand the available workflows and important coordinate considerations.",
    )

    with st.expander("What does GeoConvert do?", expanded=True):
        st.write(
            "GeoConvert is a coordinate reference system transformation application. "
            "It supports conversion of individual coordinate pairs and supported "
            "tabular or geospatial datasets between CRS definitions."
        )

    with st.expander("Supported file formats"):
        st.markdown(
            """
            - CSV
            - XLSX
            - GeoJSON
            - GeoPackage
            - Zipped Shapefile
            """
        )

    with st.expander("How do I transform an individual coordinate?"):
        st.markdown(
            """
            1. Open **Coordinate Studio**.
            2. Select the source CRS that describes your input coordinates.
            3. Select the target CRS required for the output.
            4. Enter X and Y values in the correct coordinate order.
            5. Run the transformation.
            6. Review the output and download the CSV result if required.
            """
        )

    with st.expander("How do I transform a dataset?"):
        st.markdown(
            """
            1. Open **Dataset Transformation**.
            2. Upload a supported file.
            3. Inspect the preview and confirm the coordinate columns or detected CRS.
            4. Select the target CRS.
            5. For tabular files, specify the source CRS and X/Y columns.
            6. Start the transformation and download the output.
            """
        )

    with st.expander("Important coordinate considerations"):
        st.markdown(
            """
            - Geographic coordinates commonly use longitude (X) and latitude (Y).
            - Projected coordinates commonly use Easting (X) and Northing (Y).
            - Always identify the actual source CRS before transformation.
            - Do not assign a CRS merely because the coordinate values look familiar.
            - CRS assignment and coordinate transformation are different operations.
            - A successful transformation does not prove that the source data is accurate.
            """
        )

    with st.expander("Current workflow limitations"):
        st.markdown(
            """
            - CSV and Excel files require the user to specify the source CRS.
            - Shapefiles should be uploaded as ZIP archives containing their companion files.
            - Excel worksheet selection is not currently exposed in this interface.
            - Large datasets may require additional memory and processing time.
            - The activity page stores records only for the active application session.
            - Always independently validate important survey results.
            """
        )

    st.markdown(
        """
        <div class="gc-note">
            <strong>Professional practice:</strong> Before using transformed coordinates
            for engineering or cadastral work, verify the datum, CRS definition,
            area of use, transformation method, and results against suitable control.
        </div>
        """,
        unsafe_allow_html=True,
    )


# ============================================================
# FOOTER
# ============================================================

st.markdown(
    """
    <div class="gc-footer">
        <strong style="color:#AAB9CC;">GEOCONVERT</strong>
        &nbsp; · &nbsp; Coordinate Reference System Transformation
        &nbsp; · &nbsp; Version 0.1.0
    </div>
    """,
    unsafe_allow_html=True,
)
