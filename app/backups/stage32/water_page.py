"""
Forest for Cornwall Explorer — Water page.

Explore recorded planting across catchments and planting years.

Unknown planting types are shown separately from real planting types.
Missing catchment names remain identifiable by their source IDs.

Catchment context does not measure changes in water quality,
flood resilience or other planting effects.
"""

from collections import Counter
from html import escape
from math import isfinite

import pandas as pd
import streamlit as st
from streamlit_folium import st_folium

from map_view import make_map


LEVELS = {
    "Management": ("management_id", "management_name"),
    "Operational": ("operational_id", "operational_name"),
    "River waterbody": (
        "river_waterbody_id",
        "river_waterbody_name",
    ),
}

OVERLAYS = {
    "Management": "Management catchments",
    "Operational": "Operational catchments",
    "River waterbody": "River waterbody catchments",
}

VIEWS = ("Overview", "Catchment Explorer")

UNKNOWN = {
    "",
    "not recorded",
    "not supplied",
    "not known",
    "unknown",
    "n/a",
    "na",
    "null",
    "none",
    "nan",
}

TYPE_COLOURS = {
    "Woodland": "#397A57",
    "Hedgerow": "#4D8FA8",
    "Agroforestry": "#C49A45",
    "Orchard": "#8B7D95",
    "Shelterbelt": "#91B79B",
    "Copse/Field Corner": "#637D59",
}

DESIGN_VERSION = "water-verified-coastal-labels-4"


def html(content):
    """Avoid Markdown interpreting indented HTML as code."""
    st.markdown(
        "".join(line.strip() for line in content.splitlines()),
        unsafe_allow_html=True,
    )


def style():
    html("""
<style>
.water-heading {
    font-family: Georgia, "Times New Roman", serif;
    font-size: clamp(23px, 2vw, 29px);
    font-weight: 700;
    line-height: 1.25;
    color: #16382C;
    margin-bottom: 7px;
}
.water-copy {
    color: #63756B;
    font-size: 14px;
    line-height: 1.5;
    margin-bottom: 18px;
}
.water-side-heading {
    font-family: Georgia, "Times New Roman", serif;
    color: #16382C;
    font-size: 18px;
    font-weight: 700;
    margin-bottom: 9px;
}
div[class*="st-key-water_nav_"] button {
    justify-content: flex-start;
    text-align: left;
    min-height: 45px;
    padding: 11px 12px;
    border-radius: 6px;
}
div[class*="st-key-water_nav_"] button[kind="secondary"] {
    background: transparent;
    border-color: transparent;
    color: #294D3D;
}
div[class*="st-key-water_nav_"] button[kind="primary"] {
    background: #E0ECE3;
    border-color: #E0ECE3;
    border-left: 3px solid #397A57;
    color: #16382C;
}
div[class*="st-key-water_level_"] button {
    min-height: 40px;
    border-radius: 11px;
    font-weight: 600;
    padding: 8px 12px;
    box-shadow: none;
}
div[class*="st-key-water_level_"] button[kind="secondary"] {
    background: #E8EBE2;
    border: 1px solid #DAE0D4;
    color: #294D3D;
}
div[class*="st-key-water_level_"] button[kind="primary"] {
    background: #397A57;
    border: 1px solid #397A57;
    color: #FFFFFF;
}
.water-stat {
    background: #F0EFE7;
    border: 1px solid #E2E3D8;
    border-radius: 8px;
    padding: 13px 8px;
    text-align: center;
    margin: 4px 0 17px;
}
.water-stat strong {
    display: block;
    color: #16382C;
    font-size: clamp(25px, 2.2vw, 33px);
    font-weight: 700;
    line-height: 1.15;
    margin-bottom: 6px;
}
.water-stat span {
    color: #52665B;
    font-size: 13px;
    line-height: 1.35;
}
.water-chart-heading {
    font-family: Georgia, "Times New Roman", serif;
    color: #16382C;
    font-size: 18px;
    font-weight: 700;
    margin-bottom: 7px;
}
.water-chart-copy {
    color: #63756B;
    font-size: 13px;
    line-height: 1.5;
    margin-bottom: 15px;
}
.water-mix-row {
    margin-bottom: 13px;
}
.water-mix-label {
    display: flex;
    justify-content: space-between;
    align-items: baseline;
    gap: 12px;
    color: #405B4D;
    font-size: 13px;
    line-height: 1.4;
    margin-bottom: 5px;
}
.water-mix-label strong {
    white-space: nowrap;
    color: #16382C;
}
.water-track {
    height: 9px;
    background: #E1E7DB;
    border-radius: 5px;
    overflow: hidden;
}
.water-fill {
    height: 100%;
    border-radius: 5px;
}
.water-years {
    display: grid;
    gap: 8px;
    align-items: end;
    height: 160px;
    border-bottom: 1px solid #CFD9CB;
    padding-bottom: 1px;
}
.water-year-column {
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: flex-end;
    height: 100%;
    min-width: 0;
}
.water-year-count {
    color: #16382C;
    font-size: 12px;
    font-weight: 700;
    margin-bottom: 5px;
}
.water-year-bar {
    width: 72%;
    max-width: 36px;
    border-radius: 4px 4px 0 0;
}
.water-year-labels {
    display: grid;
    gap: 8px;
    margin-top: 7px;
}
.water-year-labels span {
    text-align: center;
    color: #52665B;
    font-size: 11px;
}
.water-insight {
    color: #405B4D;
    font-size: 13px;
    line-height: 1.55;
    margin: 13px 0 22px;
}
.water-missing {
    color: #63756B;
    font-size: 13px;
    line-height: 1.5;
    border-top: 1px solid #DCE5DA;
    padding-top: 10px;
    margin: 12px 0 20px;
}
.water-note {
    background: #E8EFE6;
    border-left: 3px solid #397A57;
    border-radius: 5px;
    padding: 13px 16px;
    margin-top: 20px;
    color: #405B4D;
    font-size: 13px;
    line-height: 1.6;
}
</style>
""")


def change_view(value):
    st.session_state["water_view"] = value


def change_level(value):
    st.session_state["water_level"] = value


def source_label(value, missing):
    if pd.isna(value):
        return missing

    text = str(value).strip()
    if text.casefold() in UNKNOWN:
        return missing

    return text


def missing_name(value):
    text = str(value).strip().casefold()

    return (
        text in UNKNOWN
        or text.startswith("name not supplied")
        or text.startswith("name not recorded")
        or text.startswith("name unavailable")
    )


def display_name(catchment_id, name, level=None):
    if catchment_id == "Unassigned":
        return "Unassigned projects"

    if level == "River waterbody":
        from pathlib import Path

        path = (
            Path(__file__).resolve().parents[1]
            / "data/processed/app/waterbody_display_labels.csv"
        )

        if path.is_file():
            labels = _load_waterbody_display_labels(
                str(path), path.stat().st_mtime_ns
            )

            key = str(catchment_id).strip()

            if key.endswith(".0") and key[:-2].isdigit():
                key = key[:-2]

            if key in labels:
                return labels[key]

    if missing_name(name):
        return f"Catchment {catchment_id}"

    return name


def measure(data, field):
    """Keep finite, non-negative recorded measurements."""
    if field not in data.columns:
        return pd.Series(float("nan"), index=data.index)

    values = pd.to_numeric(data[field], errors="coerce")
    valid = values.apply(
        lambda value: (
            pd.notna(value)
            and isfinite(float(value))
            and value >= 0
        )
    )
    return values.where(valid)


def total(data, field):
    return measure(data, field).sum(min_count=1)


def formatted(value, decimals=0, divisor=1, suffix=""):
    if pd.isna(value):
        return "Not recorded"

    return f"{value / divisor:,.{decimals}f}{suffix}"


def prepare(mapped, level):
    id_field, name_field = LEVELS[level]
    projects = mapped.copy()

    projects["_id"] = projects[id_field].apply(
        lambda value: source_label(value, "Unassigned")
    )
    projects["_source_name"] = projects[name_field].apply(
        lambda value: source_label(value, "Name not recorded")
    )

    projects["_display_name"] = [
        display_name(catchment_id, name, level)
        for catchment_id, name in zip(
            projects["_id"],
            projects["_source_name"],
        )
    ]

    for field in (
        "number_of_trees",
        "project_area_ha",
        "hedgerow_planted_m",
    ):
        projects[field] = measure(projects, field)

    summary = (
        projects.groupby(
            ["_id", "_source_name", "_display_name"],
            dropna=False,
        )
        .agg(
            projects=("planting_number", "nunique"),
            trees=(
                "number_of_trees",
                lambda values: values.sum(min_count=1),
            ),
            area=(
                "project_area_ha",
                lambda values: values.sum(min_count=1),
            ),
            hedgerow=(
                "hedgerow_planted_m",
                lambda values: values.sum(min_count=1),
            ),
        )
        .reset_index()
        .sort_values("projects", ascending=False)
    )

    return projects, summary


def stats(projects):
    values = [
        ("Projects", f"{projects.planting_number.nunique():,}"),
        (
            "Recorded trees",
            formatted(total(projects, "number_of_trees")),
        ),
        (
            "Project area",
            formatted(
                total(projects, "project_area_ha"),
                decimals=1,
                suffix=" ha",
            ),
        ),
        (
            "Hedgerow",
            formatted(
                total(projects, "hedgerow_planted_m"),
                decimals=1,
                divisor=1000,
                suffix=" km",
            ),
        ),
    ]

    for column, (title, value) in zip(
        st.columns(4, gap="small"), values
    ):
        with column:
            html(
                '<div class="water-stat">'
                f'<strong>{escape(value)}</strong>'
                f'<span>{escape(title)}</span>'
                '</div>'
            )


def actual_types(value):
    """Exclude unknown labels without excluding their projects."""
    if isinstance(value, str):
        items = [value]
    elif isinstance(value, (list, tuple, set)):
        items = value
    else:
        items = []

    return {
        str(item).strip()
        for item in items
        if item is not None
        and str(item).strip().casefold() not in UNKNOWN
    }


def type_colour(name):
    if name in TYPE_COLOURS:
        return TYPE_COLOURS[name]

    text = name.casefold()

    if "hedge" in text:
        return "#4D8FA8"
    if "agroforest" in text:
        return "#C49A45"
    if "orchard" in text:
        return "#8B7D95"
    if "shelter" in text:
        return "#91B79B"
    if "wood" in text or "copse" in text:
        return "#397A57"

    return "#8F9B84"


def share_rows(rows, denominator, planting=False):
    for name, count in rows:
        share = 100 * count / denominator if denominator else 0
        colour = type_colour(str(name)) if planting else "#397A57"

        html(
            '<div class="water-mix-row">'
            '<div class="water-mix-label">'
            f'<span>{escape(str(name))}</span>'
            f'<strong>{count:,} · {share:.1f}%</strong>'
            '</div>'
            '<div class="water-track">'
            '<div class="water-fill" '
            f'style="width:{share:.3f}%;background:{colour};">'
            '</div></div></div>'
        )


def mix(projects):
    html(
        '<div class="water-chart-heading">Planting mix</div>'
        '<div class="water-chart-copy">'
        'Recorded planting types · share of all shown projects'
        '</div>'
    )

    counts = Counter()
    without_type = 0

    for value in projects["planting_types"]:
        labels = actual_types(value)
        counts.update(labels)

        if not labels:
            without_type += 1

    if counts:
        ordered = sorted(
            counts.items(),
            key=lambda item: (-item[1], item[0]),
        )
        share_rows(ordered, len(projects), planting=True)

        top_count = ordered[0][1]
        leaders = [
            name for name, count in ordered
            if count == top_count
        ]
        leader_text = ", ".join(leaders)

        html(
            '<div class="water-insight">'
            'Most frequently recorded '
            f'{"type" if len(leaders) == 1 else "types"}: '
            f'<b>{escape(leader_text)}</b> '
            f'({top_count:,} projects'
            f'{" each" if len(leaders) > 1 else ""}). '
            'Projects can list several types, so percentages '
            'may total more than 100%.'
            '</div>'
        )
    else:
        st.caption(
            "No actual planting types are recorded for this view."
        )

    html(
        '<div class="water-missing">'
        f'Planting type not recorded: <b>{without_type:,}</b> '
        f'of <b>{len(projects):,}</b> shown projects. '
        'These projects remain in the totals and on the map.'
        '</div>'
    )


def yearly(projects):
    html(
        '<div class="water-chart-heading">Delivery over time</div>'
        '<div class="water-chart-copy">'
        'Number of recorded projects by planting year</div>'
    )

    years = measure(projects, "planting_year")
    dated = projects.loc[years.notna()].copy()

    if dated.empty:
        st.caption("No planting years are recorded for this view.")
        return

    dated["_year"] = years.loc[dated.index].astype(int)
    counts = dated.groupby("_year").planting_number.nunique()
    counts = counts.sort_index()

    first = int(counts.index.min())
    last = int(counts.index.max())

    if last - first <= 20:
        counts = counts.reindex(
            range(first, last + 1), fill_value=0
        )

    maximum = int(counts.max())
    columns = len(counts)
    peak_years = [
        int(year)
        for year, count in counts.items()
        if count == maximum
    ]

    bars = []
    labels = []

    for year, count in counts.items():
        count = int(count)
        height = 120 * count / maximum if maximum else 0
        colour = (
            "#C49A45" if year in peak_years else "#397A57"
        )

        bars.append(
            '<div class="water-year-column" '
            f'title="Year: {year}; Projects: {count:,}">'
            f'<div class="water-year-count">{count:,}</div>'
            '<div class="water-year-bar" '
            f'style="height:{height:.1f}px;background:{colour};">'
            '</div></div>'
        )
        labels.append(f"<span>{year}</span>")

    html(
        '<div class="water-years" '
        f'style="grid-template-columns:repeat({columns},1fr);">'
        + "".join(bars)
        + '</div><div class="water-year-labels" '
        + f'style="grid-template-columns:repeat({columns},1fr);">'
        + "".join(labels)
        + "</div>"
    )

    undated = int(years.isna().sum())
    peaks = ", ".join(str(year) for year in peak_years)

    html(
        '<div class="water-insight">'
        f'Highest recorded annual count: <b>{maximum:,}</b> '
        f'projects in <b>{peaks}</b>. '
        'The latest year may be incomplete. '
        f'Undated projects excluded: <b>{undated:,}</b>.'
        '</div>'
    )


def overview_chart(summary, project_count):
    html(
        '<div class="water-chart-heading">'
        'Where projects are recorded</div>'
        '<div class="water-chart-copy">'
        'Share of all mappable projects by catchment</div>'
    )

    rows = [
        (str(row["_display_name"]), int(row["projects"]))
        for _, row in summary.head(8).iterrows()
    ]
    share_rows(rows, project_count)

    if len(summary) > 8:
        st.caption(
            "The eight catchments with the most projects are shown. "
            "The download includes every catchment."
        )


def classification(projects):
    html(
        '<div class="water-chart-heading">'
        '2022 classification coverage</div>'
        '<div class="water-chart-copy">'
        'Availability of classification rows in the source data</div>'
    )

    field = "waterbody_classification_status"
    if field not in projects.columns:
        st.info("Classification coverage has not been prepared.")
        return

    answers = projects[field].apply(
        lambda value: source_label(value, "Status not recorded")
    )
    counts = answers.value_counts()

    share_rows(
        [
            (str(name), int(count))
            for name, count in counts.items()
        ],
        len(projects),
    )

    st.caption(
        "A missing classification row is not a water-quality rating. "
        "Some polygons in this source represent coastal drainage."
    )

    export = counts.rename_axis("Source status").reset_index(
        name="Projects"
    )
    st.download_button(
        "Download classification coverage",
        export.to_csv(index=False).encode("utf-8"),
        "classification_coverage.csv",
        "text/csv",
        key="water_coverage_export",
    )


def download_summary(summary, level):
    export = summary.rename(columns={
        "_id": "Catchment ID",
        "_source_name": "Source catchment name",
        "_display_name": "Display label",
        "projects": "Projects",
        "trees": "Recorded trees",
        "area": "Recorded project area (ha)",
        "hedgerow": "Recorded hedgerow (m)",
    })

    st.download_button(
        "Download catchment data",
        export.to_csv(index=False).encode("utf-8"),
        level.lower().replace(" ", "_") + "_catchment_data.csv",
        "text/csv",
        key="water_catchment_export",
    )


def water(all_projects, mapped):
    style()

    # Start the revised page at Overview once, then preserve choices.
    if st.session_state.get("water_design_version") != DESIGN_VERSION:
        st.session_state["water_design_version"] = DESIGN_VERSION
        st.session_state["water_view"] = "Overview"
        st.session_state["water_level"] = "Management"

    if st.session_state.get("water_view") not in VIEWS:
        st.session_state["water_view"] = "Overview"

    if st.session_state.get("water_level") not in LEVELS:
        st.session_state["water_level"] = "Management"

    view = st.session_state["water_view"]

    sidebar, main = st.columns([0.8, 3.8], gap="medium")

    with sidebar:
        with st.container(border=True):
            html(
                '<div class="water-side-heading">Explore water</div>'
                '<div class="water-copy">'
                'Explore delivery across catchments, then choose '
                'a catchment to inspect its projects.</div>'
            )

            for index, name in enumerate(VIEWS):
                st.button(
                    name,
                    type="primary" if name == view else "secondary",
                    width="stretch",
                    on_click=change_view,
                    args=(name,),
                    key=f"water_nav_{index}",
                )

    with main:
        if view == "Classification coverage":
            level = "River waterbody"
            st.caption("River and coastal catchment source coverage")
        else:
            controls = st.columns(
                [1, 1, 1.2, 1.5], gap="small"
            )

            for index, name in enumerate(LEVELS):
                with controls[index]:
                    st.button(
                        name,
                        type=(
                            "primary"
                            if name == st.session_state["water_level"]
                            else "secondary"
                        ),
                        width="stretch",
                        on_click=change_level,
                        args=(name,),
                        key=f"water_level_{index}",
                    )

            level = st.session_state["water_level"]

        projects, summary = prepare(mapped, level)

        if projects.empty:
            st.info("No mappable projects are available.")
            return

        title_column, selector_column = st.columns(
            [2.3, 1], gap="medium"
        )

        selected = None

        with selector_column:
            if view != "Overview":
                ordered = summary.sort_values(
                    ["_display_name", "_id"]
                )
                choices = [
                    (
                        str(row["_id"]),
                        str(row["_source_name"]),
                        str(row["_display_name"]),
                    )
                    for _, row in ordered.iterrows()
                ]

                selected = st.selectbox(
                    "Select catchment",
                    choices,
                    format_func=lambda item: (
                        item[2]
                        if item[2].startswith("Catchment ")
                        or item[0] == "Unassigned"
                        else f"{item[2]} · {item[0]}"
                    ),
                    key=f"water_select_{level}_{view}",
                )

        if selected is None:
            shown = projects
            selected_summary = summary
            title = "Planting across catchments"
        else:
            catchment_id, source_name, display = selected
            mask = (
                projects["_id"].eq(catchment_id)
                & projects["_source_name"].eq(source_name)
            )
            shown = projects.loc[mask]
            selected_summary = summary.loc[
                summary["_id"].eq(catchment_id)
                & summary["_source_name"].eq(source_name)
            ]
            title = display

        with title_column:
            html(
                '<div class="water-heading">'
                f'{escape(title)}</div>'
                '<div class="water-copy">'
                f'{escape(level)} catchment context · '
                'recorded planting delivery</div>'
            )

            if selected is not None:
                if selected[0] == "Unassigned":
                    st.caption(
                        "These projects have no assignment at this "
                        "catchment level."
                    )
                elif missing_name(selected[1]):
                    st.caption(
                        "The source supplies an ID but no name. "
                        "For coastal drainage, the area label uses "
                        "the operational catchments of recorded "
                        "projects; it is not an official name."
                    )

        stats(shown)

        map_column, charts = st.columns(
            [1.65, 1], gap="medium"
        )

        with map_column:
            map_obj = make_map(
                shown,
                OVERLAYS[level],
                cluster=False,
            )

            coordinates = shown[
                ["latitude", "longitude"]
            ].apply(pd.to_numeric, errors="coerce").dropna()

            if selected is not None and not coordinates.empty:
                map_obj.fit_bounds(
                    [
                        [
                            float(coordinates.latitude.min()),
                            float(coordinates.longitude.min()),
                        ],
                        [
                            float(coordinates.latitude.max()),
                            float(coordinates.longitude.max()),
                        ],
                    ],
                    padding=(25, 25),
                    max_zoom=12,
                )

            st_folium(
                map_obj,
                height=560,
                use_container_width=True,
                returned_objects=[],
                key=f"water_map_{view}_{level}_{selected}",
            )

            st.caption(
                f"{len(shown):,} recorded project points. "
                "Surrounding catchment boundaries are also shown. "
                "Points are project locations, not planting footprints."
            )

        with charts:
            if view == "Overview":
                overview_chart(summary, len(projects))
            elif view == "Classification coverage":
                classification(shown)
            else:
                mix(shown)

            yearly(shown)

        # Keep the evidence downloadable without a long on-page list.
        download_summary(selected_summary, level)

        with st.expander("Data completeness and interpretation"):
            for field, name in (
                ("number_of_trees", "Trees"),
                ("project_area_ha", "Project area"),
                ("hedgerow_planted_m", "Hedgerow length"),
            ):
                recorded = int(measure(shown, field).notna().sum())
                st.write(
                    f"{name}: recorded for {recorded:,} "
                    f"of {len(shown):,} shown projects."
                )

            unnamed = projects["_source_name"].apply(
                missing_name
            )
            unnamed_assigned = unnamed & projects["_id"].ne(
                "Unassigned"
            )

            st.write(
                "Projects assigned to catchments without a "
                f"supplied name: {int(unnamed_assigned.sum()):,} "
                "across this catchment level."
            )
            st.write(
                "The Environment Agency source contains both "
                "river waterbody and coastal drainage catchments. "
                "Missing names must be checked against the source "
                "category, rather than filled with guessed names."
            )

        html(
            '<div class="water-note">'
            'Totals include projects with usable map coordinates '
            'and sum available measurements. Missing measurements '
            'are not filled with zero. Unknown planting types '
            'remain in the data but are excluded from the type bars. '
            'Catchment location and classification coverage do not '
            'establish planting effects on water quality or flooding.'
            '</div>'
        )

@st.cache_data(show_spinner=False)
def _load_waterbody_display_labels(path, modified_time):
    import csv

    with open(path, encoding="utf-8", newline="") as handle:
        return {
            row["water_body_id"]: row["display_label"]
            for row in csv.DictReader(handle)
        }
