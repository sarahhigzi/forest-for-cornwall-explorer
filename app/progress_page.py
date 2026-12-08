# This file builds the Progress page. It shows what Forest for
# Cornwall has recorded over time, including trees planted, area
# planted and hedgerow length, and helps compare different years.

from pathlib import Path
from html import escape
import base64

import numpy as np
import pandas as pd

# PROGRESS_TEXT_STORAGE_48
pd.set_option("mode.string_storage", "python")
import plotly.graph_objects as go
import streamlit as st


IMAGE_DIR = Path(__file__).resolve().parent / "assets" / "images"

# Change this only when the source's reporting coverage is confirmed.
PARTIAL_YEARS = {2026}

MEASURES = {
    "Trees": ("Number of Trees", "Recorded trees", 1),
    "Project area": ("Gross Area (Ha)", "Gross project area (ha)", 1),
    "Hedgerow": ("Hedgerow Planted (m)", "Recorded hedgerow (km)", 1000),
    "Projects": (None, "Recorded projects", 1),
}

COLOURS = [
    "#387f78",
    "#879b54",
    "#b18b4c",
    "#657c8a",
    "#986e72",
    "#a29a73",
    "#707a65",
    "#aca99e",
]


PROGRESS_STYLE = """
<style>
[data-testid="stMainBlockContainer"] {
    max-width: 1600px !important;
    padding: 28px 32px 40px calc(var(--ffc-rail, 210px) + 32px) !important;
}

.pg-hero,
.pg-totals,
.pg-footer,
.pg-heading,
.pg-coverage {
    font-family: Arial, Helvetica, sans-serif;
}

.pg-crumb {
    font-size: 13px;
    color: #687363;
    border-bottom: 1px solid #dce0d3;
    padding: 0 0 16px;
    margin-bottom: 12px;
}

.pg-hero {
    position: relative;
    isolation: isolate;
    min-height: 360px;
    display: flex;
    align-items: center;
    margin-bottom: 22px;
}

.pg-hero img {
    position: absolute;
    right: 0;
    top: 0;
    width: 77%;
    height: 100%;
    object-fit: cover;
    object-position: 65% center;
    z-index: -2;
}

.pg-hero::after {
    content: "";
    position: absolute;
    inset: 0;
    z-index: -1;
    background:
        linear-gradient(
            90deg,
            #f7f6f0 0%,
            #f7f6f0 28%,
            rgba(247, 246, 240, .93) 38%,
            rgba(247, 246, 240, 0) 72%
        ),
        linear-gradient(
            0deg,
            #f7f6f0,
            transparent 24%
        );
}

.pg-copy {
    width: 62%;
    padding: 24px 0;
}

.pg-kicker {
    color: #387f78;
    font-size: 11px;
    font-weight: 700;
    letter-spacing: .19em;
    text-transform: uppercase;
    margin-bottom: 16px;
}

.pg-copy h1 {
    font-family: Arial, Helvetica, sans-serif !important;
    font-size: clamp(42px, 5vw, 76px) !important;
    line-height: 1.02 !important;
    letter-spacing: -.055em;
    color: #153d32;
    margin: 0 0 20px !important;
}

.pg-copy h1 span {
    color: #b6c963;
}

.pg-copy p {
    font-size: 17px;
    line-height: 1.65;
    color: #60695c;
    max-width: 390px;
    margin: 0;
}

.pg-totals {
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 20px;
    margin: 8px 0 30px;
}

.pg-stat {
    border-right: 1px solid #dce0d3;
    padding: 0 18px 0 4px;
}

.pg-stat:last-child {
    border: 0;
}

.pg-stat strong {
    display: block;
    font-size: clamp(24px, 2.5vw, 36px);
    line-height: 1.2;
    letter-spacing: -.04em;
    color: #153d32;
}

.pg-stat span {
    display: block;
    font-size: 14px;
    color: #687363;
    margin-top: 7px;
}

.pg-heading {
    color: #153d32;
    font-size: 21px;
    font-weight: 700;
    margin: 0 0 6px;
}

.pg-sub {
    font-family: Arial, Helvetica, sans-serif;
    color: #687363;
    font-size: 14px;
    line-height: 1.6;
    margin-bottom: 14px;
}

.st-key-pg_annual,
.st-key-pg_cumulative {
    background: #efeee7;
    border: 1px solid #e5e5db;
    border-radius: 20px;
    padding: 22px 24px;
    margin-bottom: 18px;
}

.st-key-pg_mix,
.st-key-pg_coverage {
    border: 1px solid #dce0d3;
    border-radius: 20px;
    padding: 20px;
    height: 100%;
}

.pg-coverage {
    display: flex;
    gap: 8px;
    align-items: flex-end;
    min-height: 150px;
    margin: 20px 0 12px;
}

.pg-year {
    flex: 1;
    text-align: center;
    font-size: 11px;
    color: #60695c;
    min-width: 0;
}

.pg-year b {
    display: block;
    margin-bottom: 8px;
    color: #153d32;
}

.pg-year i {
    display: block;
    border-radius: 6px;
    background: #387f78;
    margin-bottom: 8px;
}

.pg-year.partial i {
    background: repeating-linear-gradient(
        135deg,
        #387f78 0,
        #387f78 2px,
        #d9e6df 2px,
        #d9e6df 6px
    );
}

.pg-footer {
    position: relative;
    min-height: 170px;
    border-radius: 18px;
    overflow: hidden;
    margin: 26px 0 12px;
    display: flex;
    align-items: center;
    padding: 30px;
    isolation: isolate;
}

.pg-footer img {
    position: absolute;
    inset: 0;
    width: 100%;
    height: 100%;
    object-fit: cover;
    object-position: center 52%;
    z-index: -2;
}

.pg-footer::after {
    content: "";
    position: absolute;
    inset: 0;
    background: linear-gradient(
        90deg,
        rgba(15, 48, 40, .85),
        rgba(15, 48, 40, .1)
    );
    z-index: -1;
}

.pg-footer strong {
    font-size: 25px;
    line-height: 1.3;
    max-width: 400px;
    color: #fff;
}

@media (max-width: 900px) {
    .pg-totals {
        grid-template-columns: repeat(2, 1fr);
    }

    .pg-copy {
        width: 85%;
    }

    .pg-hero img {
        width: 100%;
        opacity: .65;
    }

    .pg-copy h1 {
        font-size: 48px !important;
    }
}

@media (max-width: 600px) {
    [data-testid="stMainBlockContainer"] {
        padding: 18px !important;
    }

    .pg-copy {
        width: 100%;
    }

    .pg-copy p {
        max-width: 90%;
    }

    .pg-copy h1 {
        font-size: 42px !important;
    }

    .pg-hero {
        min-height: 340px;
    }

    .pg-totals {
        gap: 20px 10px;
    }

    .pg-stat {
        padding-right: 8px;
    }

    .pg-year {
        font-size: 9px;
    }

    .pg-coverage {
        gap: 4px;
    }

    .st-key-pg_annual,
    .st-key-pg_cumulative {
        padding: 16px 12px;
    }
}
</style>
"""


@st.cache_data(show_spinner=False, max_entries=12)
def _progress_image(path_text, modified_ns):
    encoded = base64.b64encode(
        Path(path_text).read_bytes()
    ).decode("ascii")

    return (
        '<img alt="Illustrative Cornish coastal landscape" '
        f'src="data:image/png;base64,{encoded}">'
    )


def image_html(name):
    path = IMAGE_DIR / name

    if not path.is_file():
        return ""

    return _progress_image(
        str(path),
        path.stat().st_mtime_ns,
    )



def prepare(data):
    required = [
        "Planting Number",
        "Planting Year",
        "Number of Trees",
        "Gross Area (Ha)",
        "Hedgerow Planted (m)",
        "Woodland Type",
    ]

    absent = [field for field in required if field not in data]

    if absent:
        raise ValueError(
            "Progress needs the audited project data. Missing columns: "
            + ", ".join(absent)
        )

    result = data.copy()
    ids = result["Planting Number"].astype(pd.StringDtype(storage="python")).str.strip()

    if ids.isna().any() or ids.eq("").any() or ids.duplicated().any():
        raise ValueError(
            "Project identifiers must be present and unique; "
            "totals were not calculated."
        )

    numeric_fields = [
        "Planting Year",
        "Number of Trees",
        "Gross Area (Ha)",
        "Hedgerow Planted (m)",
    ]

    for field in numeric_fields:
        original = result[field]
        numeric = pd.to_numeric(original, errors="coerce")

        present = (
            original.notna()
            & original.astype(pd.StringDtype(storage="python")).str.strip().ne("").fillna(False)
        )

        if (
            (present & numeric.isna()).any()
            or np.isinf(numeric.dropna()).any()
        ):
            raise ValueError(
                f"Unexpected non-numeric value in {field}; "
                "check the prepared source."
            )

        if field == "Planting Year":
            invalid_year = (
                (numeric.dropna() % 1 != 0).any()
                or not numeric.dropna().between(1900, 2100).all()
            )

            if invalid_year:
                raise ValueError("Planting years contain invalid values.")

        elif numeric.dropna().lt(0).any():
            raise ValueError(f"Negative measurements found in {field}.")

        result[field] = numeric

    return result


def annual_series(data, measure, include_partial):
    column, label, divisor = MEASURES[measure]

    dated = data.loc[
        data["Planting Year"].notna()
    ].copy()

    if not include_partial:
        dated = dated.loc[
            ~dated["Planting Year"].isin(PARTIAL_YEARS)
        ]

    if dated.empty:
        return pd.DataFrame(
            columns=["year", "value", "missing"]
        )

    rows = []

    first = int(dated["Planting Year"].min())
    last = int(dated["Planting Year"].max())

    for year in range(first, last + 1):
        if not include_partial and year in PARTIAL_YEARS:
            continue

        group = dated.loc[
            dated["Planting Year"].eq(year)
        ]

        if column is None:
            value = len(group)
            missing = 0

        elif group.empty:
            # No records means no recorded delivery that year.
            # It does not prove that no planting occurred.
            value = 0.0
            missing = 0

        else:
            # Missing measurements on existing records stay missing.
            value = group[column].sum(min_count=1) / divisor
            missing = int(group[column].isna().sum())

        rows.append({
            "year": year,
            "value": value,
            "missing": missing,
        })

    return pd.DataFrame(rows)



def chart(series, measure, cumulative=False):
    values = series["value"].copy()

    # After an entirely unmeasured year, the running total is unknown.
    if cumulative:
        values = values.cumsum(skipna=False)

    partial = series["year"].isin(PARTIAL_YEARS)

    labels = [
        str(year) + (" · partial" if year in PARTIAL_YEARS else "")
        for year in series["year"]
    ]

    fig = go.Figure()

    if cumulative:
        fig.add_trace(
            go.Scatter(
                x=labels,
                y=values.tolist(),
                mode="lines+markers",
                fill="tozeroy",
                line={
                    "color": "#387f78",
                    "width": 2.5,
                },
                fillcolor="rgba(56,127,120,.17)",
                marker={
                    "size": 8,
                    "color": "#387f78",
                    "line": {
                        "color": "#f7f6f0",
                        "width": 1.5,
                    },
                },
                hovertemplate=(
                    "%{x}<br>"
                    "Running recorded subtotal: %{y:,.2f}"
                    "<extra></extra>"
                ),
            )
        )

    else:
        fig.add_trace(
            go.Bar(
                x=labels,
                y=values.tolist(),
                width=.62,
                marker={
                    "color": [
                        "#93b1a3" if flag else "#527f70"
                        for flag in partial
                    ],
                    "pattern": {
                        "shape": [
                            "/" if flag else ""
                            for flag in partial
                        ]
                    },
                },
                hovertemplate=(
                    "%{x}<br>"
                    "Recorded total: %{y:,.2f}"
                    "<extra></extra>"
                ),
            )
        )

    fig.update_layout(
        template="none",
        height=320,
        margin={"l": 80, "r": 28, "t": 28, "b": 60},
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        showlegend=False,
        font={
            "family": "Arial, Helvetica, sans-serif",
            "size": 12,
            "color": "#687363",
        },
        xaxis={
            "type": "category",
            "title": None,
            "showgrid": False,
            "fixedrange": True, "automargin": True,
        },
        yaxis={
            "title": MEASURES[measure][1],
            "rangemode": "tozero",
            "gridcolor": "#dcded5",
            "zeroline": False,
            "fixedrange": True, "automargin": True,
        },
    )

    return fig


def sidebar():
    from home_page import NAVIGATION, page_link

    links = []

    for label, destination in NAVIGATION:
        active = destination == "Progress"

        css = (
            "ffc-nav ffc-active"
            if active
            else "ffc-nav"
        )

        current = (
            ' aria-current="page"'
            if active
            else ""
        )

        href = escape(
            page_link(destination),
            quote=True,
        )

        links.append(
            f'<a class="{css}" href="{href}" '
            f'target="_self"{current}>'
            f'{escape(label)}</a>'
        )

    st.markdown(
        '<aside id="ffc-sidebar">'
        '<a class="ffc-brand" href="?page=Home" target="_self">'
        '<span class="ffc-brand-mark" aria-hidden="true"></span>'
        '<strong>FOREST FOR<br>CORNWALL</strong>'
        '<small>EXPLORER</small>'
        '</a>'
        '<nav aria-label="Main navigation">'
        + ''.join(links)
        + '</nav>'
        '<div class="ffc-sidebar-foot">'
        'Explore the planting record.<br>'
        'Understand the wider context.'
        '</div>'
        '</aside>',
        unsafe_allow_html=True,
    )



def progress(all_projects, mapped=None):
    from home_page import HOME_STYLE

    st.markdown(
        HOME_STYLE + PROGRESS_STYLE,
        unsafe_allow_html=True,
    )

    sidebar()

    try:
        data = prepare(all_projects)
    except ValueError as exc:
        st.error(str(exc))
        return

    st.markdown(
        '<div class="pg-crumb">'
        'Forest for Cornwall &nbsp; / &nbsp; Progress'
        '</div>',
        unsafe_allow_html=True,
    )

    st.markdown(
        '<section class="pg-hero">'
        + image_html("progress_coastal_hero.png")
        + '<div class="pg-copy"><div class="pg-kicker">Trees. People. Thriving places</div><div class="pg-title" role="heading" aria-level="1">Delivery,<br>season by<br>season<span class="pg-dot"></span></div><p>Explore recorded planting over time. Compare annual delivery and running totals, keeping trees, project area and hedgerow length separate.</p></div></section>',
        unsafe_allow_html=True,
    )

    stats = []

    for measure in MEASURES:
        column, label, divisor = MEASURES[measure]

        value = (
            len(data)
            if column is None
            else data[column].sum(min_count=1) / divisor
        )

        if pd.isna(value):
            text = "Not recorded"

        elif measure in {"Trees", "Projects"}:
            text = f"{value:,.0f}"

        else:
            suffix = " ha" if measure == "Project area" else " km"
            text = f"{value:,.1f}{suffix}"

        stats.append(
            '<div class="pg-stat">'
            f'<strong>{text}</strong>'
            f'<span>{escape(label)}</span>'
            '</div>'
        )

    st.markdown(
        '<div class="pg-totals">'
        + "".join(stats)
        + '</div>',
        unsafe_allow_html=True,
    )

    undated = int(data["Planting Year"].isna().sum())
    dated = len(data) - undated

    with st.container(key="pg_annual"):
        st.markdown(
            '<div class="pg-kicker">Annual delivery</div><div class="pg-heading">What was recorded each year</div><div class="pg-sub">Switch measures to compare delivery in its original units.</div>',
            unsafe_allow_html=True,
        )

        measure = st.radio(
            "Annual measure",
            list(MEASURES),
            horizontal=True,
            label_visibility="collapsed",
            key="pg_annual_measure",
        )

        include = st.toggle(
            "Include partial year (2026)",
            value=True,
            key="pg_include_partial",
        )

        series = annual_series(data, measure, include)

        if series.empty:
            st.info("No dated projects are available for this selection.")

        else:
            progress_plot52(
                chart(series, measure),
                width="stretch", theme=None,
                config={"displayModeBar": False},
                key="pg_annual_chart",
            )

        st.caption(
            f"{dated:,} projects have a recorded year; "
            f"{undated:,} are undated. "
            "Headline totals include undated projects. "
            "This annual chart follows its partial-year switch; "
            "headline totals stay unchanged. "
            "2026 is not automatically annualised."
        )

        column = MEASURES[measure][0]

        if column and data[column].isna().any():
            st.caption(
                f"{int(data[column].isna().sum()):,} projects lack "
                "this measurement. Totals sum recorded values only; "
                "an entirely unmeasured year is shown as a gap."
            )

    with st.container(key="pg_cumulative"):
        st.markdown(
            '<div class="pg-kicker">Cumulative delivery</div><div class="pg-heading">How has the recorded total grown</div><div class="pg-sub">Each point adds that year’s recorded delivery to the earlier years shown.</div>',
            unsafe_allow_html=True,
        )

        measure2 = st.radio(
            "Cumulative measure",
            list(MEASURES),
            horizontal=True,
            label_visibility="collapsed",
            key="pg_cumulative_measure",
        )


        include_cumulative = st.toggle(
            "Include partial year (2026)",
            value=True,
            key="pg_cumulative_include_partial",
        )

        series2 = annual_series(
            data,
            measure2,
            include_cumulative,
        )

        if not series2.empty:
            progress_plot52(
                chart(series2, measure2, cumulative=True),
                width="stretch", theme=None,
                config={"displayModeBar": False},
                key="pg_cumulative_chart",
            )

        st.caption(
            "Running totals use dated records only. Years without project records "
            "add zero recorded delivery; missing measurements are not filled. "
            "These describe recorded delivery, rather than tree survival, "
            "established canopy or carbon removal."
        )

    left, right = st.columns(2, gap="large")

    with left, st.container(key="pg_mix"):
        render_planting_cards(data)


    with right, st.container(key="pg_coverage"):
        st.markdown(
            '<div class="pg-kicker">Year coverage</div>'
            '<div class="pg-heading">'
            'The records behind the charts'
            '</div>',
            unsafe_allow_html=True,
        )

        coverage = (
            data["Planting Year"]
            .dropna()
            .astype(int)
            .value_counts()
            .sort_index()
        )

        blocks = []

        for year, count in coverage.items():
            height = 28 + 75 * count / coverage.max()

            css_class = (
                "pg-year partial"
                if year in PARTIAL_YEARS
                else "pg-year"
            )

            blocks.append(
                f'<div class="{css_class}">'
                f'<b>{year}</b>'
                f'<i style="height:{height:.1f}px"></i>'
                f'{count:,}'
                '</div>'
            )

        st.markdown(
            '<div class="pg-coverage">'
            + "".join(blocks)
            + '</div>',
            unsafe_allow_html=True,
        )

        st.caption(
            "Numbers are projects with a recorded year. "
            f"{undated:,} undated projects are shown in the headline "
            "totals. Stripes identify the partial 2026 reporting year. "
            "Shorter bars mean fewer records, not necessarily "
            "poorer data completeness."
        )


    render_project_scale(data)

    render_delivery_analysis52(data)

    st.markdown(
        '<section class="pg-footer">' 
        + image_html("progress_coastal_footer.png")
        + '<strong>'
        'Cornwall’s planting story,<br>one season at a time.'
        '</strong>'
        '</section>',
        unsafe_allow_html=True,
    )

    st.caption(
        "Source: prepared Forest for Cornwall project records. "
        "Years follow the prepared Planting Year field. "
        "Gross project area is not a verified net woodland area. "
        "Coastal images are AI-generated illustrations."
    )
# PROGRESS_REPAIR_47

@st.cache_data(show_spinner=False, max_entries=2)
def _progress_csv_rows(
    path_text,
    modified_ns,
    file_size,
):
    import csv

    with Path(path_text).open(
        newline="",
        encoding="utf-8-sig",
    ) as handle:
        reader = csv.DictReader(handle)

        if (
            not reader.fieldnames
            or len(set(reader.fieldnames))
            != len(reader.fieldnames)
        ):
            raise ValueError(
                "The audited CSV needs unique column headings."
            )

        rows = list(reader)

        malformed = any(
            None in row
            or any(
                value is None
                for value in row.values()
            )
            for row in rows
        )

        if malformed:
            raise ValueError(
                "The audited CSV contains a row with "
                "an unexpected number of cells."
            )

        return rows


def load_progress_records():
    path = (
        Path(__file__).resolve().parents[1]
        / "data"
        / "processed"
        / "planting_all_audited.csv"
    )

    if not path.is_file():
        raise FileNotFoundError(
            f"Prepared planting file not found: {path}"
        )

    info = path.stat()

    rows = _progress_csv_rows(
        str(path),
        info.st_mtime_ns,
        info.st_size,
    )

    if not rows:
        raise ValueError(
            "The prepared planting file contains no records."
        )

    # Read through Python's CSV reader.
    # prepare() still checks identifiers and measurements.
    return pd.DataFrame(rows, dtype=object)

# PROGRESS_REFINEMENT_49

def planting_card_counts(data):
    labels = (
        data["Woodland Type"]
        .astype(pd.StringDtype(storage="python"))
        .str.strip()
        .fillna("Not recorded")
        .replace("", "Not recorded")
    )

    counts = {
        "Woodland": 0,
        "Hedgerow": 0,
        "Orchard": 0,
        "Other recorded labels": 0,
        "Not recorded": 0,
    }

    exact_labels = {
        "woodland": "Woodland",
        "hedgerow": "Hedgerow",
        "orchard": "Orchard",
    }

    for label in labels.tolist():
        normal = label.casefold()

        if normal == "not recorded":
            key = "Not recorded"

        elif normal in exact_labels:
            key = exact_labels[normal]

        else:
            # Combined entries stay together.
            # A project is never counted twice.
            key = "Other recorded labels"

        counts[key] += 1

    if sum(counts.values()) != len(data):
        raise ValueError(
            "Planting card counts do not match the project total."
        )

    return counts


def render_planting_cards(data):
    counts = planting_card_counts(data)

    cards = [
        (
            "Woodland",
            "woodland",
            "progress_mix_woodland.png",
        ),
        (
            "Hedgerow",
            "hedgerow",
            "progress_mix_hedgerow.png",
        ),
        (
            "Orchard",
            "orchard",
            "progress_mix_orchard.png",
        ),
        (
            "Other recorded labels",
            "other",
            "progress_coastal_footer.png",
        ),
    ]

    blocks = []

    for label, css, filename in cards:
        blocks.append(
            f'<div class="pg-photo-card pg-photo-{css}">'
            + image_html(filename)
            + '<div class="pg-photo-copy">'
            + f'<strong>{escape("Other" if css == "other" else label)}</strong>'
            + f'<b>{counts[label]:,}</b>'
            + '<span>projects</span>'
            + '</div></div>'
        )

    known = len(data) - counts["Not recorded"]

    percentage = (
        100 * known / len(data)
        if len(data)
        else 0
    )

    st.html(
        '<div class="pg-kicker">Planting mix</div>'
        '<div class="pg-heading">'
        'Different ways to plant'
        '</div>'
        '<div class="pg-sub">'
        'Project counts by recorded planting label.'
        '</div>'
        '<div class="pg-photo-grid">'
        + ''.join(blocks)
        + '</div>'
        '<div class="pg-label-coverage">'
        + f'<strong>{known:,} labelled</strong>'
        + f'<span>{counts["Not recorded"]:,} not recorded</span>'
        + '</div>'
        '<div class="pg-label-track">'
        + f'<i style="width:{percentage:.3f}%"></i>'
        + '</div>'
    )

    st.caption(
        "Card sizes are for layout, not proportions. "
        "Each project is counted once. Other recorded labels "
        "include agroforestry, copse/field corner, shelterbelt "
        "and combined entries. Unknown labels are shown "
        "separately. Images are decorative illustrations, "
        "not photographs of these projects."
    )

PROGRESS_STYLE += """
<style>
.pg-copy .pg-title,
.pg-copy .pg-title span {
    font-family: Arial, Helvetica, sans-serif !important;
    color: #153d32 !important;
    -webkit-text-fill-color: #153d32 !important;
    background: transparent !important;
    text-shadow: none !important;
}

.pg-copy .pg-title {
    font-size: clamp(44px, 5.1vw, 78px) !important;
    font-weight: 700 !important;
    line-height: 1.02 !important;
    letter-spacing: -.065em !important;
    margin: 0 0 24px !important;
    padding: 0 !important;
}

.pg-copy .pg-title .pg-dot {
    color: #aabd64 !important;
    -webkit-text-fill-color: #aabd64 !important;
}

.pg-copy p {
    font-family: Arial, Helvetica, sans-serif !important;
    font-weight: 400 !important;
}

.pg-photo-grid {
    display: grid;
    grid-template-columns: 1.05fr 1fr 1fr;
    grid-template-rows: 160px 145px;
    gap: 6px;
    margin: 12px 0 18px;
}

.pg-photo-card {
    position: relative;
    isolation: isolate;
    overflow: hidden;
    border-radius: 10px;
    background: #567365;
    font-family: Arial, Helvetica, sans-serif;
}

.pg-photo-card img {
    position: absolute;
    inset: 0;
    width: 100%;
    height: 100%;
    object-fit: cover;
    z-index: -2;
}

.pg-photo-card::after {
    content: "";
    position: absolute;
    inset: 0;
    z-index: -1;
    background: linear-gradient(
        0deg,
        rgba(15, 38, 30, .82),
        rgba(15, 38, 30, .12)
    );
}

.pg-photo-woodland {
    grid-row: 1 / 3;
    grid-column: 1;
}

.pg-photo-hedgerow {
    grid-column: 2 / 4;
}

.pg-photo-orchard {
    grid-column: 2;
}

.pg-photo-other {
    grid-column: 3;
}

.pg-photo-copy {
    position: absolute;
    left: 14px;
    right: 10px;
    bottom: 14px;
    color: white;
}

.pg-photo-copy strong {
    display: block;
    font-size: clamp(14px, 1.4vw, 21px);
    line-height: 1.2;
}

.pg-photo-copy b {
    display: block;
    font-size: clamp(22px, 2.2vw, 32px);
    margin: 7px 0 2px;
}

.pg-photo-copy span {
    font-size: 12px;
    color: #e8ede5;
}

.pg-label-coverage {
    display: flex;
    justify-content: space-between;
    gap: 12px;
    color: #687363;
    font-family: Arial, Helvetica, sans-serif;
    font-size: 13px;
}

.pg-label-coverage strong {
    color: #153d32;
}

.pg-label-track {
    height: 6px;
    background: #deded3;
    border-radius: 10px;
    overflow: hidden;
    margin-top: 10px;
}

.pg-label-track i {
    display: block;
    height: 100%;
    background: #879b54;
}

@media (max-width: 600px) {
    .pg-copy .pg-title {
        font-size: 44px !important;
    }

    .pg-photo-grid {
        grid-template-rows: 145px 140px;
    }
}
</style>
"""

# PROGRESS_LAYOUT_50

def size_distribution(values):
    positive = values.dropna().loc[
        lambda series: series.gt(0)
    ]

    if positive.empty:
        return [], [], [], []

    low = float(positive.min())
    high = float(positive.max())

    if low == high:
        edges = np.array([
            low * .8,
            high * 1.2,
        ])

    else:
        edges = np.geomspace(low, high, 11)

        # Include the minimum and maximum despite rounding.
        edges[0] = np.nextafter(low, 0)
        edges[-1] = np.nextafter(high, np.inf)

    counts, edges = np.histogram(
        positive.to_numpy(dtype=float),
        bins=edges,
    )

    centres = np.sqrt(
        edges[:-1] * edges[1:]
    )

    intervals = [
        [float(a), float(b)]
        for a, b in zip(
            edges[:-1],
            edges[1:],
        )
    ]

    return (
        centres.tolist(),
        counts.tolist(),
        np.diff(edges).tolist(),
        intervals,
    )


def yearly_project_size(data, column, divisor):
    rows = []

    dated = data.loc[
        data["Planting Year"].notna()
    ]

    for year, group in dated.groupby(
        "Planting Year",
        sort=True,
    ):
        values = group[column].dropna() / divisor

        if values.empty:
            low = median = high = float("nan")

        else:
            low, median, high = [
                float(values.quantile(q))
                for q in (.25, .5, .75)
            ]

        rows.append({
            "year": int(year),
            "low": low,
            "median": median,
            "high": high,
        })

    return rows


def scale_style(fig, y_title):
    fig.update_layout(
        template="none",
        height=290,
        margin={
            "l": 65,
            "r": 20,
            "t": 20,
            "b": 65,
        },
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font={
            "family": "Arial, Helvetica, sans-serif",
            "size": 12,
            "color": "#687363",
        },
        showlegend=False,
        xaxis={
            "fixedrange": True,
            "automargin": True,
            "showgrid": False,
        },
        yaxis={
            "title": y_title,
            "fixedrange": True,
            "automargin": True,
            "rangemode": "tozero",
            "gridcolor": "#dcded5",
            "zeroline": False,
        },
    )

    return fig


def render_project_scale(data):
    render_project_scale51(data)


PROGRESS_STYLE += """
<style>
.pg-photo-other .pg-photo-copy {
    inset: 0;
    display: flex;
    flex-direction: column;
    justify-content: center;
    align-items: center;
    text-align: center;
    padding: 12px;
}

.pg-photo-other .pg-photo-copy strong {
    white-space: nowrap;
}

.st-key-pg_project_scale {
    margin: 24px 0 0;
    padding: 24px;
    background: #efeee7;
    border: 1px solid #e1e3d7;
    border-radius: 20px;
}

.pg-heading.pg-small-heading {
    font-size: 17px;
    margin-top: 18px;
}

@media (max-width: 600px) {
    .st-key-pg_project_scale {
        padding: 18px 12px;
    }
}
</style>
"""

# PROJECT_SIZE_CLARITY_51

SIZE_MEASURES51 = {
    "Trees": (
        "Number of Trees",
        "Trees per project",
        1,
        [0, 10, 50, 100, 500, 1000, 5000, float("inf")],
    ),
    "Project area": (
        "Gross Area (Ha)",
        "Gross project area per project (ha)",
        1,
        [0, .1, .5, 1, 5, 10, 50, float("inf")],
    ),
    "Hedgerow": (
        "Hedgerow Planted (m)",
        "Hedgerow length per project (m)",
        1,
        [0, 50, 100, 250, 500, 1000, 2500, float("inf")],
    ),
}


def size_band_counts51(values, edges):
    positive = values.dropna().loc[
        lambda series: series.gt(0)
    ]

    whole_numbers = (
        all(
            float(value).is_integer()
            for value in positive.tolist()
        )
        and all(
            float(edge).is_integer()
            for edge in edges
            if np.isfinite(edge)
        )
    )

    def label_number(value):
        return (
            f"{value:,.3f}"
            .rstrip("0")
            .rstrip(".")
        )

    labels = []
    counts = []

    for low, high in zip(edges[:-1], edges[1:]):
        if low == 0:
            label = f"Below {label_number(high)}"

        elif np.isinf(high):
            label = f"{label_number(low)}+"

        elif whole_numbers:
            label = (
                f"{label_number(low)}–"
                f"{label_number(high - 1)}"
            )

        else:
            label = (
                f"{label_number(low)}–"
                f"{label_number(high)}"
            )

        labels.append(label)

        counts.append(
            int(
                (
                    positive.ge(low)
                    & positive.lt(high)
                ).sum()
            )
        )

    if sum(counts) != len(positive):
        raise ValueError(
            "Size bands do not sum to positive project quantities."
        )

    return labels, counts



def yearly_sizes51(data, column, include_zeros):
    rows = []

    dated = data.loc[
        data["Planting Year"].notna()
    ]

    for year, group in dated.groupby(
        "Planting Year",
        sort=True,
    ):
        values = group[column].dropna()

        if not include_zeros:
            values = values.loc[values.gt(0)]

        if values.empty:
            continue

        rows.append({
            "year": int(year),
            "n": len(values),
            "median": float(values.median()),
            "low": float(values.quantile(.25)),
            "high": float(values.quantile(.75)),
        })

    return rows


def render_project_scale51(data):
    with st.container(key="pg_project_scale"):
        st.markdown(
            '<div class="pg-kicker">Behind the totals</div><div class="pg-heading">How large are the recorded projects</div><div class="pg-sub">Compare clearly labelled size bands and the typical recorded quantity each year. Hedgerow lengths are shown in metres.</div>',
            unsafe_allow_html=True,
        )

        measure = st.radio(
            "Project-size measure",
            list(SIZE_MEASURES51),
            horizontal=True,
            label_visibility="collapsed",
            key="pg_scale_measure",
        )

        include = st.toggle(
            "Include partial year (2026)",
            value=True,
            key="pg_scale_include_partial",
        )

        selected = (
            data
            if include
            else data.loc[
                ~data["Planting Year"].isin(
                    PARTIAL_YEARS
                )
            ]
        )

        column, axis_label, divisor, edges = (
            SIZE_MEASURES51[measure]
        )

        values = selected[column] / divisor

        positive = int(values.gt(0).sum())
        zeros = int(values.eq(0).sum())
        missing = int(values.isna().sum())

        st.markdown(
            '<div class="pg-size-counts51">'
            + f'<span><b>{positive:,}</b> positive quantities</span>'
            + f'<span><b>{zeros:,}</b> recorded zeros</span>'
            + f'<span><b>{missing:,}</b> missing measurements</span>'
            + '</div>',
            unsafe_allow_html=True,
        )

        left, right = st.columns(
            2,
            gap="large",
        )

        with left:
            st.markdown(
                '<div class="pg-heading pg-small-heading">'
                'Projects by size band'
                '</div>',
                unsafe_allow_html=True,
            )

            if not positive:
                st.info(
                    "No positive recorded quantities are "
                    "available for this selection."
                )

            else:
                labels, counts = size_band_counts51(
                    values,
                    edges,
                )

                st.caption(axis_label)

                shares = [
                    100 * count / positive
                    for count in counts
                ]

                fig = go.Figure(
                    go.Bar(
                        x=counts,
                        y=labels,
                        orientation="h",
                        text=counts,
                        textposition="outside",
                        cliponaxis=False,
                        customdata=shares,
                        marker={
                            "color": "#879b54"
                        },
                        hovertemplate=(
                            "%{y}<br>"
                            "%{x:,} projects"
                            "<br>%{customdata:.2f}% "
                            "of positive quantities"
                            "<extra></extra>"
                        ),
                    )
                )

                scale_style(fig, None)

                fig.update_layout(
                    height=335,
                    margin={
                        "l": 130,
                        "r": 45,
                        "t": 15,
                        "b": 50,
                    },
                    bargap=.30,
                )

                fig.update_yaxes(
                    autorange="reversed",
                    type="category",
                    showgrid=False,
                )

                fig.update_xaxes(
                    title="Projects",
                    type="linear",
                    showgrid=True,
                    gridcolor="#dcded5",
                    rangemode="tozero",
                    range=[
                        0,
                        max(counts) * 1.18,
                    ],
                )

                progress_plot52(
                    fig,
                    width="stretch",
                    theme=None,
                    config={
                        "displayModeBar": False
                    },
                    key="pg_size_bands51",
                )

            st.caption(
                f"Size bands use {positive:,} positive "
                "recorded quantities. Zeros and missing "
                "measurements are counted above, outside "
                "the bars. Undated projects remain included "
                "here. Where quantities contain decimals, ranges include the lower limit and stop before the upper limit. Bands are display choices, not "
                "policy thresholds."
            )

        with right:
            st.markdown(
                '<div class="pg-heading pg-small-heading">'
                'Typical quantity by planting year'
                '</div>',
                unsafe_allow_html=True,
            )

            include_zeros = st.toggle(
                "Include recorded zeros in yearly comparison",
                value=False,
                key="pg_size_include_zeros51",
            )

            rows = yearly_sizes51(
                selected,
                column,
                include_zeros,
            )

            if not rows:
                st.info(
                    "No dated quantities match this comparison."
                )

            else:
                years = [
                    row["year"]
                    for row in rows
                ]

                medians = [
                    row["median"]
                    for row in rows
                ]

                context = [
                    [
                        row["n"],
                        row["low"],
                        row["high"],
                        (
                            "Partial year"
                            if row["year"] in PARTIAL_YEARS
                            else ""
                        ),
                    ]
                    for row in rows
                ]

                fig = go.Figure(
                    go.Scatter(
                        x=years,
                        y=medians,
                        mode="markers",
                        customdata=context,
                        marker={
                            "size": 10,
                            "color": "#387f78",
                            "line": {
                                "color": "#f7f6f0",
                                "width": 1.5,
                            },
                        },
                        error_y={
                            "type": "data",
                            "symmetric": False,
                            "array": [
                                max(
                                    0,
                                    row["high"] - row["median"],
                                )
                                for row in rows
                            ],
                            "arrayminus": [
                                max(
                                    0,
                                    row["median"] - row["low"],
                                )
                                for row in rows
                            ],
                            "color": "#8eafa1",
                            "thickness": 2,
                            "width": 5,
                        },
                        hovertemplate=(
                            "%{x:.0f} %{customdata[3]}"
                            "<br>Median: %{y:,.2f}"
                            "<br>Middle 50%: "
                            "%{customdata[1]:,.2f}–"
                            "%{customdata[2]:,.2f}"
                            "<br>Projects measured: "
                            "%{customdata[0]:,}"
                            "<extra></extra>"
                        ),
                    )
                )

                scale_style(fig, axis_label)

                ticks = (
                    years
                    if len(years) <= 8
                    else sorted(
                        set(
                            years[::2]
                            + [years[-1]]
                        )
                    )
                )

                fig.update_layout(
                    height=290,
                    margin={
                        "l": 75,
                        "r": 20,
                        "t": 15,
                        "b": 65,
                    },
                )

                fig.update_xaxes(
                    type="linear",
                    tickmode="array",
                    tickvals=ticks,
                    ticktext=[
                        str(year)
                        + (
                            "*"
                            if year in PARTIAL_YEARS
                            else ""
                        )
                        for year in ticks
                    ],
                    tickangle=0,
                    range=[
                        min(years) - .5,
                        max(years) + .5,
                    ],
                )

                fig.update_yaxes(
                    tickformat=(
                        ",.0f"
                        if measure != "Project area"
                        else ",.2f"
                    )
                )

                progress_plot52(
                    fig,
                    width="stretch",
                    theme=None,
                    config={
                        "displayModeBar": False
                    },
                    key="pg_year_size51",
                )

                small = [
                    str(row["year"])
                    for row in rows
                    if row["n"] < 5
                ]

                if small:
                    st.caption(
                        "Fewer than five measurements in: "
                        + ", ".join(small)
                        + ". Interpret these years cautiously."
                    )

            basis = (
                "all non-missing recorded quantities, "
                "including zeros"
                if include_zeros
                else "positive recorded quantities only"
            )

            st.caption(
                "Dots show the median; vertical lines show "
                f"the middle 50% of {basis}. "
                "Hover for the number of projects. "
                "Undated projects and missing measurements "
                "are excluded. Years without qualifying "
                "values have no dot. * marks a partial year. "
                "These lines describe variation, not "
                "confidence intervals."
            )

            if include_zeros:
                st.caption(
                    "A zero median can occur when at least "
                    "half the recorded quantities are zero. "
                    "Zeros remain unchanged in the source data."
                )

PROGRESS_STYLE += """
<style>
.pg-size-counts51 {
    display: flex;
    flex-wrap: wrap;
    gap: 10px 24px;
    margin: 12px 0 8px;
    font-family: Arial, Helvetica, sans-serif;
    font-size: 13px;
    color: #687363;
}

.pg-size-counts51 b {
    color: #153d32;
    font-size: 18px;
    margin-right: 5px;
}
</style>
"""

# PROGRESS_ANALYSIS_52

def progress_plot52(fig, **kwargs):
    return polished_plot54(fig, **kwargs)


def annual_changes52(data, measure, include_partial):
    series = annual_series(
        data,
        measure,
        include_partial,
    )

    rows = []

    for index in range(1, len(series)):
        previous = series.iloc[index - 1]
        current = series.iloc[index]

        consecutive = (
            int(current["year"])
            == int(previous["year"]) + 1
        )

        if not consecutive:
            continue

        if previous["missing"] or current["missing"]:
            continue

        before = previous["value"]
        after = current["value"]

        if (
            pd.isna(before)
            or pd.isna(after)
            or before <= 0
        ):
            continue

        rows.append({
            "year": int(current["year"]),
            "change": (
                100 * (after - before) / before
            ),
        })

    return rows


def concentration52(values):
    import math

    known = sorted(
        (
            float(value)
            for value in values.dropna().tolist()
        ),
        reverse=True,
    )

    if any(
        value < 0 or not math.isfinite(value)
        for value in known
    ):
        raise ValueError(
            "Concentration needs finite, "
            "non-negative recorded quantities."
        )

    total = math.fsum(known)

    if not known or total <= 0:
        return None

    x = [0.0]
    y = [0.0]
    ranks = [0]

    running = 0.0

    for rank, value in enumerate(known, 1):
        running += value

        ranks.append(rank)
        x.append(100 * rank / len(known))
        y.append(
            min(
                100.0,
                100 * running / total,
            )
        )

    y[-1] = 100.0

    k = max(
        1,
        math.ceil(.1 * len(known)),
    )

    return {
        "x": x,
        "y": y,
        "ranks": ranks,
        "n": len(known),
        "k": k,
        "top_share": (
            100
            * math.fsum(known[:k])
            / total
        ),
    }


def render_delivery_analysis52(data):
    with st.container(key="pg_analysis52"):
        st.markdown(
            '<div class="pg-kicker">Reading the pattern</div><div class="pg-heading">What sits behind changes in delivery</div><div class="pg-sub">Compare annual change and see how strongly larger projects contribute to the recorded total.</div>',
            unsafe_allow_html=True,
        )

        measure = st.radio(
            "Analysis measure",
            ["Trees", "Project area", "Hedgerow"],
            horizontal=True,
            label_visibility="collapsed",
            key="pg_analysis_measure52",
        )

        include = st.toggle(
            "Include partial year (2026)",
            value=False,
            key="pg_analysis_partial52",
        )

        if include:
            st.caption(
                "2026 is partial: comparison with a full "
                "year is not like-for-like. "
                "It is not annualised."
            )

        selected = (
            data
            if include
            else data.loc[
                ~data["Planting Year"].isin(
                    PARTIAL_YEARS
                )
            ]
        )

        column, unit, divisor = MEASURES[measure]

        left, right = st.columns(
            2,
            gap="large",
        )

        with left:
            st.markdown(
                '<div class="pg-heading pg-small-heading">'
                'Change from the previous year'
                '</div>',
                unsafe_allow_html=True,
            )

            include_early = st.toggle(
                "Include pre-2019 records (dates need review)",
                value=False,
                key="pg_include_early54",
            )

            early_count = int(
                data["Planting Year"].lt(2019).sum()
            )

            change_data = (
                data
                if include_early
                else data.loc[
                    ~data["Planting Year"].lt(2019)
                ]
            )

            if early_count:
                st.caption(
                    f"{early_count:,} records are dated before 2019. "
                    "They remain in the dataset but are excluded "
                    "from this year-on-year chart by default until "
                    "their dates and programme attribution are checked. "
                    "Other sections keep their stated coverage."
                )

            rows = annual_changes52(
                change_data,
                measure,
                include,
            )

            if not rows:
                st.info(
                    "No eligible consecutive-year "
                    "comparison is available."
                )

            else:
                labels = [
                    str(row["year"])
                    + (
                        "*"
                        if row["year"] in PARTIAL_YEARS
                        else ""
                    )
                    for row in rows
                ]

                values = [
                    row["change"]
                    for row in rows
                ]

                fig = go.Figure(
                    go.Bar(
                        x=labels,
                        y=values,
                        marker={
                            "color": [
                                "#387f78"
                                if value >= 0
                                else "#b18b4c"
                                for value in values
                            ],
                            "pattern": {
                                "shape": [
                                    "/"
                                    if row["year"]
                                    in PARTIAL_YEARS
                                    else ""
                                    for row in rows
                                ]
                            },
                        },
                        hovertemplate=(
                            "%{x}<br>"
                            "%{y:+.2f}% from previous year"
                            "<extra></extra>"
                        ),
                    )
                )

                scale_style(
                    fig,
                    "Change (%)",
                )

                fig.update_xaxes(
                    type="category",
                    tickangle=0,
                )

                fig.update_yaxes(
                    ticksuffix="%",
                    zeroline=True,
                    zerolinecolor="#aeb9a6",
                )

                progress_plot52(
                    fig,
                    width="stretch",
                    config={
                        "displayModeBar": False
                    },
                    key="pg_change52",
                )

                st.caption(
                    'Forest green shows an increase; ochre shows a decrease. * identifies a partial year.'
                )

            st.caption(
                "Only consecutive dated years are compared. "
                "Percentage change is omitted when the "
                "earlier total is zero or either year has "
                "missing measurements. A change in recorded "
                "delivery does not measure ecological impact."
            )

        with right:
            st.markdown(
                '<div class="pg-heading pg-small-heading">How much comes from larger projects</div>',
                unsafe_allow_html=True,
            )

            values = selected[column] / divisor
            result = concentration52(values)

            if result is None:
                st.info(
                    "A positive recorded total is needed "
                    "for this comparison."
                )

            else:
                fig = go.Figure()

                fig.add_trace(
                    go.Scatter(
                        x=[0, 100],
                        y=[0, 100],
                        mode="lines",
                        line={
                            "color": "#c4cbbd",
                            "width": 1,
                            "dash": "dot",
                        },
                        hoverinfo="skip",
                        name="Equal quantities per project",
                    )
                )

                fig.add_trace(
                    go.Scatter(
                        x=result["x"],
                        y=result["y"],
                        mode="lines",
                        customdata=result["ranks"],
                        line={
                            "color": "#387f78",
                            "width": 2.5,
                        },
                        fill="tozeroy",
                        fillcolor=(
                            "rgba(56,127,120,.12)"
                        ),
                        hovertemplate=(
                            "Largest %{customdata:,} "
                            "projects (%{x:.2f}%)"
                            "<br>%{y:.2f}% of "
                            "recorded delivery"
                            "<extra></extra>"
                        ),
                    )
                )

                scale_style(
                    fig,
                    "Share of recorded delivery (%)",
                )

                fig.update_xaxes(
                    title=(
                        "Projects ranked largest first (%)"
                    ),
                    range=[0, 100],
                )

                fig.update_yaxes(
                    range=[0, 102]
                )

                progress_plot52(
                    fig,
                    width="stretch",
                    config={
                        "displayModeBar": False
                    },
                    key="pg_concentration52",
                )

                share_of_projects = (
                    100
                    * result["k"]
                    / result["n"]
                )

                render_concentration_text54(result, values)

    render_progress_methods54()

PROGRESS_STYLE += """
<style>
.st-key-pg_analysis52,
.st-key-pg_methods52 {
    margin-top: 24px;
    padding: 24px;
    border: 1px solid #dce0d3;
    border-radius: 20px;
    background: #f3f2eb;
}

.st-key-pg_methods52 {
    background: transparent;
}

.pg-insight52 {
    font-family: Arial, Helvetica, sans-serif;
    font-size: 15px;
    line-height: 1.65;
    color: #506354;
    margin: 10px 0;
}

.pg-insight52 strong {
    color: #153d32;
}

@media (max-width: 600px) {
    .st-key-pg_analysis52,
    .st-key-pg_methods52 {
        padding: 18px 12px;
    }
}
</style>
"""

# PROGRESS_POLISH_54

def polished_plot54(fig, **kwargs):
    family = "Arial, Helvetica, sans-serif"

    fig.update_layout(
        font={
            "family": family,
            "size": 14,
            "color": "#153d32",
        },
        hoverlabel={
            "font": {
                "family": family,
                "size": 14,
            }
        },
        legend={
            "font": {
                "family": family,
                "size": 13,
            }
        },
    )

    fig.update_xaxes(
        tickfont={
            "family": family,
            "size": 14,
            "color": "#506354",
        },
        title_font={
            "family": family,
            "size": 14,
            "color": "#153d32",
        },
        title_standoff=24,
        automargin=True,
        ticks="outside",
        ticklen=9,
        tickcolor="rgba(0,0,0,0)",
    )

    fig.update_yaxes(
        tickfont={
            "family": family,
            "size": 14,
            "color": "#506354",
        },
        title_font={
            "family": family,
            "size": 14,
            "color": "#153d32",
        },
        title_standoff=28,
        automargin=True,
        ticks="outside",
        ticklen=9,
        tickcolor="rgba(0,0,0,0)",
    )

    # Leave room for the axis titles and tick labels.
    margin = fig.layout.margin.to_plotly_json()

    margin["l"] = max(
        margin.get("l", 0) or 0,
        115,
    )

    margin["b"] = max(
        margin.get("b", 0) or 0,
        75,
    )

    margin["r"] = max(
        margin.get("r", 0) or 0,
        28,
    )

    fig.update_layout(margin=margin)

    fig.update_traces(
        textfont={
            "family": family,
            "size": 14,
            "color": "#153d32",
        },
        selector={"type": "bar"},
    )

    key = kwargs.get("key")

    if key == "pg_change52":
        fig.update_yaxes(
            tickformat=",.2f",
            ticksuffix="%",
        )

        for trace in fig.data:
            if trace.type == "bar":
                trace.update(
                    customdata=[
                        f"{float(value):+,.2f}%"
                        for value in trace.y
                    ],
                    hovertemplate=(
                        "%{x}<br>"
                        "%{customdata} from previous year"
                        "<extra></extra>"
                    ),
                )

    elif key == "pg_concentration52":
        fig.update_xaxes(
            tickformat=",.2f",
            ticksuffix="%",
            dtick=20,
        )

        fig.update_yaxes(
            tickformat=",.2f",
            ticksuffix="%",
        )

        for trace in fig.data:
            if trace.customdata is not None:
                trace.update(
                    customdata=[
                        [
                            rank,
                            f"{float(x):.2f}%",
                            f"{float(y):.2f}%",
                        ]
                        for rank, x, y in zip(
                            trace.customdata,
                            trace.x,
                            trace.y,
                        )
                    ],
                    hovertemplate=(
                        "Largest %{customdata[0]} "
                        "projects (%{customdata[1]})"
                        "<br>%{customdata[2]} "
                        "of recorded delivery"
                        "<extra></extra>"
                    ),
                )

    elif key == "pg_size_bands51":
        for trace in fig.data:
            if (
                trace.type == "bar"
                and trace.customdata is not None
            ):
                trace.update(
                    customdata=[
                        f"{float(value):.2f}%"
                        for value in trace.customdata
                    ],
                    hovertemplate=(
                        "%{y}<br>"
                        "%{x:,} projects"
                        "<br>%{customdata} "
                        "of positive quantities"
                        "<extra></extra>"
                    ),
                )

    kwargs["theme"] = None

    return st.plotly_chart(fig, **kwargs)

PROGRESS_STYLE += """
<style>
/* Use the same text style for the concentration summary and notes. */
.st-key-pg_analysis52 .pg-insight52,
.st-key-pg_analysis52 [data-testid="stCaptionContainer"],
.st-key-pg_analysis52 [data-testid="stCaptionContainer"] p {
    font-family: Arial, Helvetica, sans-serif !important;
    font-size: 14px !important;
    line-height: 1.75 !important;
    color: #687363 !important;
}

.st-key-pg_analysis52 .pg-insight52 strong {
    font-family: inherit !important;
    font-size: inherit !important;
    color: inherit !important;
}

/* Give the final methods explanation its own breathing space. */
.pg-method-notes54 {
    margin-top: 30px;
    padding-top: 22px;
    border-top: 1px solid #dce0d3;

    font-family: Arial, Helvetica, sans-serif;
    font-size: 14px;
    color: #687363;
    line-height: 1.8;
}

.pg-method-notes54 p {
    font-family: inherit !important;
    font-size: inherit !important;
    color: inherit !important;
    line-height: inherit !important;
    margin: 0 0 16px !important;
}

.pg-method-notes54 p:last-child {
    margin-bottom: 0 !important;
}
</style>
"""


# SIZE_BAND_AXIS_SPACING_55

def band_axis_spacing55(fig):
    import math

    bars = next(
        (
            trace
            for trace in fig.data
            if trace.type == "bar"
        ),
        None,
    )

    if (
        bars is None
        or bars.x is None
        or len(bars.x) == 0
    ):
        return fig

    maximum = max(
        float(value)
        for value in bars.x
    )

    limit = max(1.2, maximum * 1.18)
    target = limit / 5

    magnitude = 10 ** math.floor(
        math.log10(target)
    )

    step = max(
        1,
        next(
            value * magnitude
            for value in (1, 2, 2.5, 5, 10)
            if value * magnitude >= target
        ),
    )

    ticks = [
        index * step
        for index in range(
            int(limit / step) + 1
        )
    ]

    fig.update_layout(
        height=390,
        margin={
            "l": 175,
            "r": 45,
            "t": 20,
            "b": 105,
        },
    )

    # Position the labels ourselves instead of using native ticks.
    fig.update_yaxes(
        showticklabels=False,
        ticks="",
        showline=False,
        title_text=None,
        showgrid=False,
        automargin=True,
    )

    fig.update_xaxes(
        showticklabels=False,
        ticks="",
        showline=False,
        title_text=None,
        tickmode="array",
        tickvals=ticks,
        range=[0, limit],
        gridcolor="#dcded5",
        automargin=True,
    )

    # Keep a fixed gap between each band label and the plot.
    for label in bars.y:
        fig.add_annotation(
            x=0,
            xref="paper",
            xshift=-22,
            y=label,
            yref="y",
            xanchor="right",
            yanchor="middle",
            text=str(label),
            showarrow=False,
            font={
                "family": "Arial, Helvetica, sans-serif",
                "size": 14,
                "color": "#506354",
            },
        )

    # Put project-count numbers clearly below the plot.
    for value in ticks:
        fig.add_annotation(
            x=value,
            xref="x",
            y=0,
            yref="paper",
            yshift=-23,
            xanchor="center",
            yanchor="top",
            text=f"{value:,.0f}",
            showarrow=False,
            font={
                "family": "Arial, Helvetica, sans-serif",
                "size": 14,
                "color": "#506354",
            },
        )

    # Give the axis title its own line beneath the numbers.
    fig.add_annotation(
        x=.5,
        xref="paper",
        y=0,
        yref="paper",
        yshift=-66,
        xanchor="center",
        yanchor="top",
        text="Projects",
        showarrow=False,
        font={
            "family": "Arial, Helvetica, sans-serif",
            "size": 14,
            "color": "#153d32",
        },
    )

    return fig


_plot_before_spacing55 = polished_plot54


def polished_plot54(fig, **kwargs):
    if kwargs.get("key") == "pg_size_bands51":
        band_axis_spacing55(fig)

    return _plot_before_spacing55(fig, **kwargs)

# PROGRESS_TEXT_FLOW_54

def render_concentration_text54(result, values):
    share = (
        100 * result["k"] / result["n"]
    )

    st.html(
        '<div class="pg-copy54 pg-concentration-copy54">'

        + '<p>The largest '
        + f'<strong>{result["k"]:,} projects</strong> '
        + f'({share:.2f}% of records with this measurement) '
        + 'account for '
        + f'<strong>{result["top_share"]:.2f}%</strong> '
        + 'of its recorded total.</p>'

        + f'<p>{result["n"]:,} non-missing quantities '
        + 'are included, including zeros. '
        + f'{int(values.isna().sum()):,} missing measurements '
        + 'are excluded. Undated projects remain included.</p>'

        + '<p>The dotted diagonal represents equal quantities '
        + 'per project; it is a reference, not a target. '
        + 'Concentration in larger projects is not itself '
        + 'a judgement about fairness or project quality.</p>'

        + '</div>'
    )


def render_progress_methods54():
    cards = [
        (
            "Annual delivery",
            r"A_t = \sum_{i \in D_t} q_i",
            "Add the recorded quantity q for projects with "
            "a recorded year t. Missing measurements are "
            "excluded, not replaced with zero.",
        ),
        (
            "Cumulative delivery",
            r"C_t = \sum_{u\leq t} A_u",
            "Add annual delivery over the years shown. "
            "Undated projects remain outside this time series. "
            "A year without records adds zero recorded delivery; "
            "an entirely missing measurement total remains unknown.",
        ),
        (
            "Change from the previous year",
            r"g_t = \frac{A_t-A_{t-1}}{A_{t-1}}\times100\%",
            "Compare consecutive annual totals. "
            "The earlier total must be positive, and both years "
            "must have complete measurements. Partial-year "
            "comparisons remain explicitly labelled.",
        ),
        (
            "Share delivered by the largest projects",
            r"S_k = \frac{\sum_{i=1}^{k}q_{(i)}}"
            r"{\sum_{i=1}^{n}q_{(i)}}\times100\%",
            "Order non-missing quantities from largest to smallest. "
            "Divide the total from the largest k projects by the "
            "recorded total. For the highlighted figure, k is "
            "10% of eligible records, rounded up.",
        ),
    ]

    with st.container(key="pg_methods52"):
        st.markdown(
            '<div class="pg-kicker">'
            'The calculations'
            '</div>'
            '<div class="pg-heading">'
            'From project records to these figures'
            '</div>',
            unsafe_allow_html=True,
        )

        # Separate rows keep the next pair of headings aligned.
        for start in (0, 2):
            columns = st.columns(
                2,
                gap="large",
            )

            for column, card in zip(
                columns,
                cards[start:start + 2],
            ):
                title, equation, explanation = card

                with column:
                    st.markdown(f"**{title}**")
                    st.latex(equation)

                    st.html(
                        '<div class="pg-copy54"><p>'
                        + escape(explanation)
                        + '</p></div>'
                    )

        st.html(
            '<div class="pg-copy54 pg-method-divider54">'

            '<p>Typical project size uses the median '
            '(50th percentile). The variation lines span '
            'the 25th to 75th percentiles: the middle 50% '
            'of recorded quantities.</p>'

            '<p>The zero-inclusion switch changes that yearly '
            'comparison only. Recorded zeros remain unchanged '
            'in the source data.</p>'

            '<p>Gross project area is not a measure of net '
            'new woodland or canopy gain.</p>'

            '</div>'
        )

PROGRESS_STYLE += """
<style>
/* One text style for summaries, explanations and methods notes. */
html body .pg-copy54,
html body .pg-copy54 p,
html body .pg-copy54 strong {
    font-family: Arial, Helvetica, sans-serif !important;
    font-size: 14px !important;
    line-height: 1.65 !important;
    color: #687363 !important;
    opacity: 1 !important;
}

html body .pg-copy54 {
    margin: 0 !important;
    padding: 0 !important;
    font-weight: 400 !important;
}

html body .pg-copy54 p {
    margin: 0 0 8px !important;
    padding: 0 !important;
    font-weight: 400 !important;
}

html body .pg-copy54 p:last-child {
    margin-bottom: 0 !important;
}

html body .pg-copy54 strong {
    font-weight: 700 !important;
}

html body .pg-concentration-copy54 {
    margin-top: 8px !important;
}

/* Keep the separator, with tighter spacing above and below. */
html body .pg-method-divider54 {
    margin-top: 12px !important;
    padding-top: 12px !important;
    border-top: 1px solid #dce0d3;
}

.st-key-pg_methods52 [data-testid="stVerticalBlock"] {
    gap: 12px;
}
</style>
"""


# SHARED_CHART_PALETTE_45
COLOURS = [
    '#24664f',
    '#527fa5',
    '#8765a3',
    '#b48732',
    '#b26e52',
    '#3f9294',
    '#91b269',
]


def year_colour45(label, index=0):
    text = str(label)
    if text[:4].isdigit():
        position = int(text[:4]) - 2016
    else:
        position = index
    return COLOURS[position % len(COLOURS)]


_plot_before_palette45 = polished_plot54


def polished_plot54(fig, **kwargs):
    key = kwargs.get('key')
    fig.update_layout(colorway=COLOURS)

    for trace in fig.data:
        if trace.type == 'bar':
            if key == 'pg_change52':
                # Preserve increase/decrease meaning.
                trace.marker.color = [
                    '#24664f'
                    if y is not None and float(y) >= 0
                    else '#b48732'
                    for y in trace.y
                ]

            elif key == 'pg_annual_chart':
                trace.marker.color = [
                    year_colour45(x, i)
                    for i, x in enumerate(trace.x)
                ]

            elif key == 'pg_size_bands51':
                trace.marker.color = [
                    COLOURS[i % len(COLOURS)]
                    for i in range(len(trace.x))
                ]

        elif trace.type == 'scatter':
            if key == 'pg_cumulative_chart':
                trace.line.color = '#24664f'
                trace.marker.color = '#24664f'
                trace.fillcolor = (
                    'rgba(36,102,79,.13)'
                )

            elif key == 'pg_year_size51':
                trace.marker.color = [
                    year_colour45(x, i)
                    for i, x in enumerate(trace.x)
                ]
                trace.error_y.color = '#3f9294'

            elif key == 'pg_concentration52':
                if trace.fill == 'tozeroy':
                    trace.line.color = '#527fa5'
                    trace.fillcolor = (
                        'rgba(82,127,165,.13)'
                    )
                else:
                    trace.line.color = '#8765a3'

    # Keep the existing fonts, axis spacing,
    # percentage formatting and hover information.
    return _plot_before_palette45(
        fig, **kwargs
    )
