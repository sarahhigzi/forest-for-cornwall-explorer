"""Forest for Cornwall Explorer — Progress.

Compare recorded delivery by year, the running total and planting labels.
Keep missing measurements and undated projects visible in the explanations.
The coastal images are illustrations, rather than evidence of planting sites.
"""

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


@st.cache_data(show_spinner=False, max_entries=4)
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

    dated = data.loc[data["Planting Year"].notna()].copy()

    if not include_partial:
        dated = dated.loc[
            ~dated["Planting Year"].isin(PARTIAL_YEARS)
        ]

    if dated.empty:
        return pd.DataFrame(columns=["year", "value", "missing"])

    years = range(
        int(dated["Planting Year"].min()),
        int(dated["Planting Year"].max()) + 1,
    )

    rows = []

    for year in years:
        if not include_partial and year in PARTIAL_YEARS:
            continue

        group = dated.loc[dated["Planting Year"].eq(year)]

        if column is None:
            value = len(group)
            missing = 0
        else:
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
                y=values,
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
                y=values,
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
        height=295,
        margin={"l": 12, "r": 12, "t": 24, "b": 12},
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
            "fixedrange": True,
        },
        yaxis={
            "title": MEASURES[measure][1],
            "rangemode": "tozero",
            "gridcolor": "#dcded5",
            "zeroline": False,
            "fixedrange": True,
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
        + '<div class="pg-copy">'
        '<div class="pg-kicker">'
        'Trees. People. Thriving places.'
        '</div>'
        '<h1>Delivery,<br>season by season<span>.</span></h1>'
        '<p>'
        'Explore recorded planting over time. Compare annual delivery '
        'and running totals, keeping trees, project area and '
        'hedgerow length separate.'
        '</p>'
        '</div>'
        '</section>',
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
            '<div class="pg-kicker">Annual delivery</div>'
            '<div class="pg-heading">'
            'What was recorded each year?'
            '</div>'
            '<div class="pg-sub">'
            'Switch measures to compare delivery in its original units.'
            '</div>',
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
            st.plotly_chart(
                chart(series, measure),
                width="stretch",
                config={"displayModeBar": False},
                key="pg_annual_chart",
            )

        st.caption(
            f"{dated:,} projects have a recorded year; "
            f"{undated:,} are undated. "
            "Headline totals include undated projects. "
            "The charts follow the partial-year switch; "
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
            '<div class="pg-kicker">Cumulative delivery</div>'
            '<div class="pg-heading">'
            'How has the recorded total grown?'
            '</div>'
            '<div class="pg-sub">'
            'Each point adds that year’s recorded delivery '
            'to the earlier years shown.'
            '</div>',
            unsafe_allow_html=True,
        )

        measure2 = st.radio(
            "Cumulative measure",
            list(MEASURES),
            horizontal=True,
            label_visibility="collapsed",
            key="pg_cumulative_measure",
        )

        series2 = annual_series(data, measure2, include)

        if not series2.empty:
            st.plotly_chart(
                chart(series2, measure2, cumulative=True),
                width="stretch",
                config={"displayModeBar": False},
                key="pg_cumulative_chart",
            )

        st.caption(
            "Running totals use dated records only. "
            "These describe recorded delivery, rather than tree survival, "
            "established canopy or carbon removal."
        )

    left, right = st.columns(2, gap="large")

    with left, st.container(key="pg_mix"):
        st.markdown(
            '<div class="pg-kicker">Planting mix</div>'
            '<div class="pg-heading">'
            'How projects are described'
            '</div>',
            unsafe_allow_html=True,
        )

        labels = (
            data["Woodland Type"]
            .astype(pd.StringDtype(storage="python"))
            .str.strip()
            .fillna("Not recorded")
            .replace("", "Not recorded")
        )

        counts = labels.value_counts()

        if len(counts) > 8:
            counts = pd.concat([
                counts.iloc[:7],
                pd.Series({
                    "Remaining recorded labels": counts.iloc[7:].sum()
                }),
            ])

        mix = go.Figure(
            go.Treemap(
                labels=counts.index.tolist(),
                parents=[""] * len(counts),
                values=counts.tolist(),
                marker={
                    "colors": COLOURS[:len(counts)],
                    "line": {
                        "color": "#f7f6f0",
                        "width": 4,
                    },
                },
                textinfo="label+value",
                textfont={
                    "family": "Arial",
                    "size": 14,
                    "color": "white",
                },
                hovertemplate=(
                    "%{label}<br>"
                    "%{value:,} projects"
                    "<extra></extra>"
                ),
            )
        )

        mix.update_layout(
            template="none",
            height=245,
            margin={"l": 0, "r": 0, "t": 0, "b": 0},
            paper_bgcolor="rgba(0,0,0,0)",
        )

        st.plotly_chart(
            mix,
            width="stretch",
            config={"displayModeBar": False},
            key="pg_mix_chart",
        )

        st.caption(
            "Box size shows project counts by the recorded Woodland Type "
            "entry. Combined labels stay together, so each project "
            "appears once. This is not a breakdown of trees or hectares "
            "between planting types."
        )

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
