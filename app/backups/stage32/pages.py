"""
Forest for Cornwall Explorer — page content.

Display recorded planting delivery alongside landscape,
catchment and community context.

Water tables use HTML to avoid the pandas-to-PyArrow conversion
that crashed the app. Missing numeric measurements remain missing.
"""

from html import escape
from urllib.parse import quote

import pandas as pd
import plotly.express as px
import streamlit as st
from streamlit_folium import st_folium

from data import load_layer, load_table
from map_view import make_map, LAYERS
from ui import (
    GREEN,
    BLUE,
    GOLD,
    bar,
    card,
    chart_style,
    detail,
    heading,
    metrics,
    note,
)


pd.options.future.infer_string = False


def display_html_table(data, download_name, key):
    """
    Display a read-only table without passing it through PyArrow.

    Missing values receive a display label. The downloadable CSV
    retains the original missing numeric values.
    """
    if data.empty:
        st.info("No records are available for this table.")
        return

    table_html = data.to_html(
        index=False,
        escape=True,
        border=0,
        classes="ffc-evidence-table",
        na_rep="Not recorded",
        float_format=lambda value: f"{value:,.2f}",
    )

    css = (
        "<style>"
        ".ffc-table-scroll{"
        "width:100%;max-height:440px;overflow:auto;"
        "margin:16px 0 12px;border:1px solid #DCE5DA;"
        "border-radius:7px;background:#FFFDF8;}"
        ".ffc-evidence-table{"
        "width:100%;border-collapse:collapse;"
        "font-family:inherit;font-size:14px;color:#26332D;}"
        ".ffc-evidence-table th{"
        "position:sticky;top:0;z-index:1;"
        "background:#E5EDE4;color:#16382C;"
        "padding:12px 14px;text-align:left!important;"
        "border-bottom:1px solid #CAD8CB;white-space:nowrap;}"
        ".ffc-evidence-table td{"
        "padding:10px 14px;text-align:left;"
        "border-bottom:1px solid #E5EBE1;}"
        ".ffc-evidence-table tbody tr:nth-child(even){"
        "background:#F4F1E8;}"
        ".ffc-evidence-table tbody tr:last-child td{"
        "border-bottom:none;}"
        "</style>"
    )

    # Single-line HTML prevents Markdown treating indentation as code.
    compact_table = "".join(
        line.strip() for line in table_html.splitlines()
    )

    st.markdown(
        css
        + '<div class="ffc-table-scroll" '
        + 'role="region" aria-label="Evidence table" tabindex="0">'
        + compact_table
        + "</div>",
        unsafe_allow_html=True,
    )

    st.download_button(
        "Download this table",
        data=data.to_csv(index=False).encode("utf-8"),
        file_name=download_name,
        mime="text/csv",
        key=key,
    )


def home(all_projects, mapped):
    st.markdown(
        '<section class="hero">'
        '<div class="hero-copy">'
        '<span class="hero-rule"></span>'
        '<h1>Growing a more<br>connected Cornwall</h1>'
        '<p>Explore tree planting across Cornwall and understand '
        'its relationship with catchments, habitats and nature '
        'recovery priorities.</p>'
        '<a href="?page=Explore" class="hero-button">'
        'EXPLORE THE MAP →</a>'
        '</div></section>',
        unsafe_allow_html=True,
    )

    metrics(all_projects)

    note(
        f"{len(mapped):,} of {len(all_projects):,} projects have "
        "usable map coordinates. Delivery totals include the "
        "projects without usable coordinates."
    )

    heading(
        "The explorer",
        "Explore the evidence",
        "Each section connects recorded delivery to environmental "
        "and community context.",
    )

    tiles = [
        (
            "Explore the map",
            "Explore",
            "Filter planting points and switch on catchment or LSOA layers.",
        ),
        (
            "Track progress",
            "Progress",
            "Compare recorded trees, area, hedgerows, planting types and years.",
        ),
        (
            "People and places",
            "People & Access",
            "Examine project distribution across Cornwall's LSOAs.",
        ),
    ]

    for column, (title, page, description) in zip(
        st.columns(3), tiles
    ):
        with column:
            st.markdown(
                '<div class="link-card">'
                f"<h3>{escape(title)}</h3>"
                f"<p>{escape(description)}</p>"
                f'<a href="?page={quote(page)}">'
                "Open section →</a></div>",
                unsafe_allow_html=True,
            )


def explore(all_projects, mapped):
    heading(
        "Explore",
        "Explore the planting map",
        "Filter recorded project points and inspect their landscape "
        "and catchment context.",
    )

    left, middle, right = st.columns(
        [1.1, 3.3, 1.25], gap="small"
    )

    with left:
        st.markdown(
            '<div class="column-heading">Filters</div>',
            unsafe_allow_html=True,
        )

        years = sorted(
            int(value)
            for value in mapped.planting_year.dropna().unique()
        )

        if len(years) > 1:
            year_range = st.slider(
                "Planting year",
                min(years),
                max(years),
                (min(years), max(years)),
            )
        elif years:
            year_range = (years[0], years[0])
            st.caption(f"Recorded planting year: {years[0]}")
        else:
            year_range = None
            st.caption("No planting years recorded.")

        include_unknown = st.checkbox(
            "Include undated projects", value=True
        )

        types = sorted({
            item
            for values in mapped.planting_types
            for item in values
        })
        selected_types = st.multiselect(
            "Planting type", types, default=types
        )

        sources = sorted({
            item
            for values in mapped.funding_sources
            for item in values
        })
        selected_funding = st.selectbox(
            "Funding source", ["All"] + sources
        )

        catchments = sorted(
            mapped.management_name.dropna().astype(str).unique()
        )
        selected_catchment = st.selectbox(
            "Management catchment", ["All"] + catchments
        )

        habitat = st.selectbox(
            "Priority habitat status",
            [
                "All",
                "Inside mapped priority habitat",
                "Outside mapped priority habitat",
            ],
        )
        query = st.text_input("Search project ID")
        overlay = st.selectbox(
            "Map layer", ["None"] + list(LAYERS)
        )

    filtered = mapped.copy()

    if year_range is not None:
        valid_year = filtered.planting_year.between(
            *year_range
        ).fillna(False)
    else:
        valid_year = pd.Series(False, index=filtered.index)

    filtered = filtered[
        valid_year
        | (filtered.planting_year.isna() & include_unknown)
    ]

    if selected_types:
        selected_set = set(selected_types)
        filtered = filtered[
            filtered.planting_types.apply(
                lambda values: bool(set(values) & selected_set)
            )
        ]
    else:
        filtered = filtered.iloc[0:0]

    if selected_funding != "All":
        filtered = filtered[
            filtered.funding_sources.apply(
                lambda values: selected_funding in values
            )
        ]

    if selected_catchment != "All":
        filtered = filtered[
            filtered.management_name.eq(selected_catchment)
        ]

    if habitat != "All":
        filtered = filtered[
            filtered.priority_habitat_status.eq(habitat)
        ]

    if query.strip():
        filtered = filtered[
            filtered.planting_number.astype(str).str.contains(
                query.strip(), case=False, regex=False
            )
        ]

    options = filtered.planting_number.astype(str).tolist()

    with middle:
        st.markdown(
            '<div class="map-heading">'
            f'{len(filtered):,} projects shown '
            '<span>Geographic layers move with the map</span>'
            '</div>',
            unsafe_allow_html=True,
        )

        previous = st.session_state.get("chosen_project")
        result = st_folium(
            make_map(filtered, overlay, previous),
            height=610,
            width=850,
            returned_objects=["last_object_clicked_tooltip"],
            key="explore_folium",
        )

        clicked = (result or {}).get(
            "last_object_clicked_tooltip"
        )
        if clicked in options:
            st.session_state["chosen_project"] = clicked

    with right:
        st.markdown(
            '<div class="column-heading">'
            'Project information</div>',
            unsafe_allow_html=True,
        )

        if options:
            preferred = st.session_state.get("chosen_project")
            index = (
                options.index(preferred)
                if preferred in options else 0
            )
            chosen = st.selectbox(
                "Choose a project", options, index=index
            )
            st.session_state["chosen_project"] = chosen

            project = filtered.loc[
                filtered.planting_number.astype(str).eq(chosen)
            ].iloc[0]

            detail("Planting year", project.year_label)
            detail("Planting type", project.planting_types)
            detail("Trees", project.number_of_trees)
            detail("Area (ha)", project.project_area_ha)
            detail("Hedgerow (m)", project.hedgerow_planted_m)
            detail("Funding", project.funding_sources)
            detail("Management catchment", project.management_name)
            detail("Operational catchment", project.operational_name)
            detail("River waterbody", project.river_waterbody_name)
            detail(
                "Nearest NFI woodland (m)",
                project.nearest_nfi_woodland_m,
            )
            detail(
                "Nearest priority habitat (m)",
                project.nearest_priority_habitat_m,
            )
            detail("School involvement", project.school_involvement)
            detail(
                "Community involvement",
                project.community_involvement,
            )
        else:
            st.info("No projects match these filters.")

    note(
        "Markers are recorded project locations, not planted-area "
        "boundaries. Catchment and LSOA polygons are geographic "
        "display layers."
    )

    export = filtered.copy()
    for field in ("planting_types", "funding_sources"):
        export[field] = export[field].apply(
            lambda values: " | ".join(values)
        )

    st.download_button(
        "Download filtered project data",
        export.to_csv(index=False),
        "filtered_projects.csv",
        "text/csv",
    )


def progress(all_projects, mapped):
    heading(
        "Delivery",
        "Tree planting through time",
        "Projects, trees, area, hedgerows, planting types and "
        "funding recorded by Forest for Cornwall.",
    )
    metrics(all_projects)

    yearly = load_table("progress_analysis/by_year_cumulative.csv")
    yearly = yearly[
        pd.to_numeric(
            yearly["Planting Year"], errors="coerce"
        ).notna()
    ].copy()
    yearly["Planting Year"] = (
        yearly["Planting Year"].astype(int).astype(str)
    )

    charts = [
        ("Projects by year", "projects", GREEN, "bar"),
        ("Trees planted by year", "trees_recorded", BLUE, "bar"),
        (
            "Cumulative recorded trees",
            "cumulative_recorded_trees",
            GREEN,
            "line",
        ),
    ]

    for column, (title, value, colour, kind) in zip(
        st.columns(3), charts
    ):
        with column:
            if kind == "bar":
                fig = px.bar(
                    yearly,
                    x="Planting Year",
                    y=value,
                    title=title,
                    color_discrete_sequence=[colour],
                )
            else:
                fig = px.line(
                    yearly,
                    x="Planting Year",
                    y=value,
                    title=title,
                    markers=True,
                )
                fig.update_traces(
                    line=dict(color=colour, width=3)
                )

            st.plotly_chart(
                chart_style(fig, 285),
                width="stretch",
                theme=None,
            )

    left, right = st.columns([1.25, 1], gap="medium")

    with left:
        types = load_table(
            "progress_analysis/planting_type_by_year.csv"
        )
        types = types[
            types.year_label.ne("Date not recorded")
        ]

        fig = px.bar(
            types,
            x="year_label",
            y="projects_listing_label",
            color="planting_type",
            title="Planting type through time",
            color_discrete_sequence=[
                GREEN, BLUE, GOLD,
                "#92a87e", "#a48198", "#d0d3c9",
            ],
        )
        fig.update_layout(
            barmode="stack",
            legend=dict(
                title=None, orientation="h", y=-0.35
            ),
        )
        st.plotly_chart(
            chart_style(fig, 350, True),
            width="stretch",
            theme=None,
        )

    with right:
        funding = load_table(
            "progress_analysis/funding_overall.csv"
        ).sort_values(
            "projects_listing_source", ascending=False
        )

        fig = px.pie(
            funding,
            names="funding_source",
            values="projects_listing_source",
            hole=0.62,
            title="Funding labels on projects",
            color_discrete_sequence=[
                GREEN, GOLD, BLUE,
                "#ac7c92", "#9cab8f", "#d6d8cf",
            ],
        )
        fig.update_layout(
            legend=dict(title=None, orientation="v")
        )
        st.plotly_chart(
            chart_style(fig, 350, True),
            width="stretch",
            theme=None,
        )

    note(
        "Nine projects have no usable planting year. Planting-type "
        "and funding labels can overlap because some projects list "
        "several. The current year may be incomplete."
    )


def landscape(all_projects, mapped):
    heading(
        "Landscape",
        "Woodland and habitat context",
        "Distances from planting points to existing NFI woodland "
        "and mapped priority habitat.",
    )

    a, b, c = st.columns(3)
    with a:
        card("Mapped projects", f"{len(mapped):,}")
    with b:
        card(
            "Median to NFI woodland",
            f"{mapped.nearest_nfi_woodland_m.median():,.0f} m",
        )
    with c:
        near_both = (
            mapped.nearest_nfi_woodland_m.le(500)
            & mapped.nearest_priority_habitat_m.le(500)
        ).sum()
        card("Within 500 m of both", f"{near_both:,}")

    bands = load_table(
        "landscape_context/landscape_proximity_overall.csv"
    )
    left, right = st.columns([1.7, 1], gap="medium")
    with left:
        st_folium(
            make_map(mapped),
            height=480,
            width=850,
            returned_objects=[],
            key="landscape_map",
        )
    with right:
        bar(
            bands,
            "landscape_proximity_500m",
            "project_points",
            "Projects by 500 m context",
        )

    note(
        "Straight-line distances describe context. They do not "
        "measure ecological connectivity, habitat improvement "
        "or public access."
    )


def water(all_projects, mapped):
    heading(
        "Water",
        "Catchment Explorer",
        "Explore project locations within management, operational "
        "and river waterbody catchments.",
    )

    level = st.selectbox(
        "Catchment level",
        ["Management", "Operational", "River waterbody"],
    )

    id_field, name_field = {
        "Management": ("management_id", "management_name"),
        "Operational": ("operational_id", "operational_name"),
        "River waterbody": (
            "river_waterbody_id",
            "river_waterbody_name",
        ),
    }[level]

    source = mapped.copy()

    # Text labels are for the catchment summary only.
    source["catchment_id"] = (
        source[id_field]
        .astype("string")
        .str.strip()
        .replace("", pd.NA)
        .fillna("Unassigned")
    )
    source["catchment_name"] = (
        source[name_field]
        .astype("string")
        .str.strip()
        .replace("", pd.NA)
        .fillna("Name not recorded")
    )

    source["recorded_tree_measurement"] = pd.to_numeric(
        source["number_of_trees"], errors="coerce"
    )

    grouped = (
        source.groupby(
            ["catchment_id", "catchment_name"],
            dropna=False,
        )
        .agg(
            projects=("planting_number", "nunique"),
            trees=(
                "recorded_tree_measurement",
                lambda values: values.sum(min_count=1),
            ),
            projects_with_tree_measurement=(
                "recorded_tree_measurement", "count"
            ),
        )
        .reset_index()
        .sort_values("projects", ascending=False)
    )

    overlay = {
        "Management": "Management catchments",
        "Operational": "Operational catchments",
        "River waterbody": "River waterbody catchments",
    }[level]

    left, right = st.columns([1.7, 1], gap="medium")
    with left:
        st_folium(
            make_map(mapped, overlay),
            height=460,
            width=850,
            returned_objects=[],
            key=f"water_map_{level}",
        )
    with right:
        bar(
            grouped.head(12),
            "catchment_name",
            "projects",
            f"Projects by {level.lower()} catchment",
        )

    table = grouped.rename(columns={
        "catchment_id": "Catchment ID",
        "catchment_name": "Catchment name",
        "projects": "Projects",
        "trees": "Recorded trees",
        "projects_with_tree_measurement":
            "Projects with tree measurements",
    })

    file_label = level.lower().replace(" ", "_")

    display_html_table(
        table,
        download_name=f"{file_label}_project_summary.csv",
        key=f"download_water_summary_{file_label}",
    )

    st.caption(
        "Tree totals sum recorded measurements. Where some "
        "measurements are missing, the total covers only the "
        "projects with measurements. A missing total means no "
        "tree measurement was recorded for that catchment."
    )

    if level == "River waterbody":
        st.markdown("#### 2022 classification coverage")

        statuses = (
            mapped["waterbody_classification_status"]
            .astype("string")
            .str.strip()
            .replace("", pd.NA)
            .fillna("Classification status not recorded")
        )
        counts = statuses.value_counts()

        coverage = (
            counts.rename_axis("Source status")
            .reset_index(name="Projects")
        )

        display_html_table(
            coverage,
            download_name="waterbody_classification_coverage.csv",
            key="download_waterbody_classification_coverage",
        )

        matched = int(counts.get(
            "Matched to 2022 classification row", 0
        ))
        missing_year = int(counts.get(
            "Source waterbody has no 2022 classification row", 0
        ))
        unassigned = int(counts.get(
            "No river waterbody assignment", 0
        ))

        note(
            f"{matched:,} projects have a 2022 classification row; "
            f"{missing_year:,} projects are assigned to source "
            "waterbodies without a 2022 row; "
            f"{unassigned:,} projects have no river waterbody "
            "assignment. Classification does not measure "
            "planting effects."
        )
    else:
        note(
            "Catchment counts describe project locations and do "
            "not establish water-quality or flood-reduction effects."
        )


def nature(all_projects, mapped):
    heading(
        "Nature Recovery",
        "Priority habitat context",
        "Where recorded project points sit in relation to mapped "
        "Priority Habitats Inventory polygons.",
    )

    inside = mapped.priority_habitat_status.eq(
        "Inside mapped priority habitat"
    ).sum()

    a, b, c = st.columns(3)
    with a:
        card("Inside mapped habitat", f"{inside:,}")
    with b:
        card(
            "Within 500 m, including inside",
            f"{mapped.nearest_priority_habitat_m.le(500).sum():,}",
        )
    with c:
        card(
            "Median distance",
            f"{mapped.nearest_priority_habitat_m.median():,.0f} m",
        )

    habitats = load_table(
        "priority_habitats/priority_habitat_by_description.csv"
    )
    left, right = st.columns([1.7, 1], gap="medium")
    with left:
        st_folium(
            make_map(mapped, colour_by="habitat"),
            height=460,
            width=850,
            returned_objects=[],
            key="habitat_map",
        )
    with right:
        if not habitats.empty:
            bar(
                habitats.sort_values(
                    "project_points", ascending=False
                ),
                "habitat_description",
                "project_points",
                "Points inside mapped habitat",
            )

    note(
        "Point intersections and proximity are mapped context, "
        "not evidence of restoration. A separate nature recovery "
        "priority-area layer has not been prepared."
    )


def people(all_projects, mapped):
    heading(
        "People & Access",
        "People and places",
        "Compare project distribution and population across all "
        "Cornwall LSOAs, including places without a recorded project.",
    )

    areas = load_layer(
        "cornwall_lsoa_context.geojson"
    )["features"]

    a, b, c = st.columns(3)
    with a:
        card(
            "Projects assigned to LSOA",
            f"{sum(f['properties']['project_count'] for f in areas):,}",
        )
    with b:
        card(
            "LSOAs with projects",
            f"{sum(f['properties']['project_count'] > 0 for f in areas):,}",
        )
    with c:
        card(
            "LSOAs without projects",
            f"{sum(f['properties']['project_count'] == 0 for f in areas):,}",
        )

    left, right = st.columns([1.5, 1], gap="medium")
    with left:
        st_folium(
            make_map(mapped, "LSOA deprivation"),
            height=460,
            width=850,
            returned_objects=[],
            key="lsoa_map",
        )
    with right:
        deciles = load_table(
            "landscape_communities/"
            "landscape_context_by_imd_decile.csv"
        )
        deciles = deciles[
            deciles.imd_decile.notna()
        ].copy()
        deciles["imd_decile"] = (
            deciles.imd_decile.astype(int).astype(str)
        )
        bar(
            deciles,
            "imd_decile",
            "projects_per_10k_residents",
            "Recorded projects per 10,000 residents",
        )

    note(
        "IMD and population describe areas, not people who "
        "participated or gained access. Public Rights of Way and "
        "accessible greenspace spatial data are not yet available."
    )


def climate(all_projects, mapped):
    heading(
        "Climate",
        "Climate action and resilience",
        "Recorded planting delivery in the context of Cornwall's "
        "climate goals.",
    )
    metrics(all_projects)
    note(
        "These are recorded delivery measures. Carbon sequestration, "
        "flood reduction, urban cooling and health impacts have not "
        "been estimated from this dataset."
    )


def community(all_projects, mapped):
    heading(
        "Community",
        "Community and schools",
        "What the planting workbook records about school and "
        "community involvement.",
    )

    comparisons = [
        ("School Involvement?", "School involvement"),
        ("Community Involvement?", "Community involvement"),
    ]

    for column, (field, title) in zip(
        st.columns(2), comparisons
    ):
        with column:
            answers = (
                all_projects[field]
                .fillna("Not recorded")
                .astype(str)
                .str.strip()
                .replace("", "Not recorded")
            )
            counts = (
                answers.value_counts()
                .rename_axis("Recorded answer")
                .reset_index(name="Projects")
            )
            bar(
                counts,
                "Recorded answer",
                "Projects",
                title,
            )

    note(
        "Not recorded is not No. These answers do not measure "
        "the quality of participation or provide public "
        "consultation evidence."
    )


def opportunities(all_projects, mapped):
    heading(
        "Opportunities",
        "Multiple-benefit explorer",
        "Explore where existing evidence overlaps to guide "
        "further investigation.",
    )

    near = (
        mapped.nearest_nfi_woodland_m.le(500)
        & mapped.nearest_priority_habitat_m.le(500)
    ).sum()

    zero_areas = sum(
        feature["properties"]["project_count"] == 0
        for feature in load_layer(
            "cornwall_lsoa_context.geojson"
        )["features"]
    )

    a, b = st.columns(2)
    with a:
        card(
            "Projects near both mapped features",
            f"{near:,}",
            "Within 500 m of each",
        )
    with b:
        card(
            "LSOAs without a recorded project",
            f"{zero_areas:,}",
            "Area-level context",
        )

    note(
        "There is no opportunity score or ranked planting map. "
        "Future criteria need agreed priorities, verified access "
        "and recovery data, and sensitivity checks.",
        pending=True,
    )


def about(all_projects, mapped):
    heading(
        "About & Methods",
        "About Forest for Cornwall Explorer",
        "Sources, definitions and limitations behind the maps "
        "and indicators.",
    )

    st.markdown(
        """
**Research question**

How can spatial data analysis and interactive visualisation evaluate
the environmental and social distribution of Forest for Cornwall
tree-planting projects and support evidence-based decisions for future
nature recovery and community benefit?

**Sources used**

Forest for Cornwall planting workbook; Environment Agency Water
Framework Directive Cycle 3 catchments and 2022 classifications;
Forestry Commission National Forest Inventory England 2024;
Natural England Priority Habitats Inventory; English Indices of
Deprivation 2025; ONS 2024 LSOA population estimates; 2021 LSOA
boundaries and rural/urban classification.

**What the maps show**

Project markers are recorded points, not planting footprints.
Catchment and LSOA map polygons are simplified for display; spatial
assignments used the original data. Missing measurements remain
missing, categorical blanks display as Not recorded, and recorded
zero measurements stay zero.

**Limits**

Woodland and habitat distances are straight-line proximity, not
ecological connectivity or public access. Catchment location and
waterbody classification do not show a planting effect on water.
IMD and population describe LSOAs, not individuals. Funding labels
do not state monetary investment. Public Rights of Way, accessible
greenspace, hedgerow geometry and nature recovery priority-area
overlays need verified spatial sources before these analyses can
be shown.
"""
    )


PAGES = {
    "Home": home,
    "Explore": explore,
    "Progress": progress,
    "Landscape": landscape,
    "Water": water,
    "Nature Recovery": nature,
    "People & Access": people,
    "Climate": climate,
    "Community": community,
    "Opportunities": opportunities,
    "About & Methods": about,
}

# Use the separate Water page.
from water_page import water as water_page
PAGES["Water"] = water_page


from nature_page import nature as nature_recovery_page
PAGES["Nature Recovery"] = nature_recovery_page


from people_page import people as people_access_page
PAGES["People & Access"] = people_access_page
