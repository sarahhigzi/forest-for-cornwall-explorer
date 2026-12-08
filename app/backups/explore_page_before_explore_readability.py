"""
Forest for Cornwall Explorer — Explore planting projects.

Search, filter and inspect recorded projects on an interactive map.

The header artwork is illustrative. The map uses prepared project
data and does not change the underlying records.
"""

from html import escape
from numbers import Number
import hashlib
import json

import pandas as pd
import streamlit as st
from streamlit_folium import st_folium

from home_page import (
    HOME_STYLE,
    NAVIGATION,
    page_link,
    find_image,
    image_tag,
)

from explore_map import (
    COLOURS,
    planting_group,
    point_group,
    available_layers,
    build_map,
    default_view,
)


COLOURS.update({
    "Woodland": "#17664e",
    "Hedgerow": "#36b6af",
    "Agroforestry / parkland": "#91a85d",
    "Orchard": "#d4ad45",
    "Shelterbelt": "#7599ba",
    "Other / not recorded": "#a8aba5",
    "Multiple planting groups": "#ead9b7",
})


# Approximate town centres for navigation, not spatial analysis.
PLACES = {
    "Truro": [50.264, -5.052],
    "Bodmin": [50.471, -4.718],
    "Falmouth": [50.153, -5.071],
    "Penzance": [50.119, -5.537],
    "St Ives": [50.211, -5.480],
    "Newquay": [50.415, -5.074],
    "St Austell": [50.338, -4.790],
    "Camborne": [50.214, -5.299],
    "Redruth": [50.233, -5.227],
    "Helston": [50.102, -5.274],
    "Launceston": [50.637, -4.360],
    "Liskeard": [50.455, -4.465],
    "Saltash": [50.409, -4.211],
    "Bude": [50.829, -4.546],
    "Wadebridge": [50.518, -4.836],
    "Padstow": [50.542, -4.937],
}


STYLE = """
<style>
[data-testid="stMainBlockContainer"] {
    max-width: 1600px !important;
    padding: 0 28px 26px calc(var(--ffc-rail) + 28px) !important;
    margin: 0 auto !important;
}

.ex7-head,
.ex7-head *,
.st-key-explore_v7,
.st-key-explore_v7 * {
    font-family: Arial, Helvetica, sans-serif !important;
    box-sizing: border-box;
}

.ex7-breadcrumb {
    height: 49px;
    display: flex;
    align-items: center;
    gap: 12px;
    border-bottom: 1px solid #dce0d3;
    color: #7b8376;
    font-size: 11px;
}

.ex7-hero {
    display: grid;
    grid-template-columns: 1.25fr 1fr;
    gap: 30px;
    align-items: center;
    padding: 21px 0 13px;
}

.ex7-eyebrow {
    font-size: 9px;
    letter-spacing: .17em;
    font-weight: 600;
    color: #387f78;
    margin-bottom: 11px;
}

.ex7-title {
    font-size: clamp(28px, 3vw, 43px);
    font-weight: 600;
    line-height: 1.13;
    letter-spacing: -.045em;
    color: #153d32;
    margin: 0 0 12px;
}

.ex7-intro {
    font-size: 13px;
    line-height: 1.75;
    color: #6d7767;
    max-width: 540px;
    margin: 0;
}

.ex7-art {
    height: 180px;
}

.ex7-art img {
    width: 100%;
    height: 100%;
    object-fit: contain;
    display: block;
}

.ex7-art-note {
    font-size: 9px;
    color: #89917f;
    text-align: right;
}

.ex7-guide {
    margin: 12px 0 20px;
    padding: 17px 20px 11px;
    background: #eff0e7;
    border: 1px solid #e1e5d7;
    border-radius: 12px;
    overflow: hidden;
}

.ex7-guide-heading {
    font-size: 11px;
    color: #153d32;
    font-weight: 600;
    margin-bottom: 17px;
}

.ex7-steps {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 28px;
}

.ex7-step-top {
    display: flex;
    align-items: center;
    gap: 9px;
    margin-bottom: 7px;
    color: var(--step);
}

.ex7-step-label {
    font-size: 10px;
    font-weight: 600;
    letter-spacing: .1em;
}

.ex7-step svg {
    width: 18px;
    height: 18px;
    fill: none;
    stroke: currentColor;
    stroke-width: 1.5;
    stroke-linecap: round;
    stroke-linejoin: round;
    flex-shrink: 0;
}

.ex7-step p {
    font-size: 11px !important;
    line-height: 1.65 !important;
    font-weight: 400 !important;
    color: #717b68 !important;
    margin: 0 !important;
}

.ex7-route {
    display: block;
    width: 100%;
    height: 27px;
    margin-top: 7px;
}

.st-key-explore_v7 [data-testid="stWidgetLabel"] p {
    font-size: 11px;
    font-weight: 600;
    color: #244b3c;
}

.st-key-explore_v7 [data-baseweb="select"] > div {
    background: #fcfcf8;
    border-color: #d8ded1;
    border-radius: 7px;
}

.st-key-explore_v7 [data-testid="stButton"] button,
.st-key-explore_v7 [data-testid="stPopover"] button,
.st-key-explore_v7 [data-testid="stDownloadButton"] button {
    border-color: #d5ddce;
    border-radius: 7px;
    background: #f9faf4;
    color: #244b3b;
    font-size: 11px;
}

.st-key-explore_v7 [data-testid="stDownloadButton"] button {
    background: #cddd79;
    border-color: #cddd79;
    font-weight: 600;
}

.st-key-explore_v7
[data-testid="stVerticalBlockBorderWrapper"] > div {
    border-color: #dce1d5 !important;
    border-radius: 10px !important;
    background: rgba(255,255,255,.25);
}

.st-key-explore_v7 iframe {
    border-radius: 10px;
}

.ex7-panel-title {
    font-size: 14px;
    font-weight: 600;
    color: #153d32;
    margin: 0 0 12px;
}

.ex7-empty {
    text-align: center;
    padding: 24px 5px 20px;
}

.ex7-empty-title {
    font-size: 14px;
    font-weight: 600;
    color: #244b3b;
    margin-bottom: 8px;
}

.ex7-muted {
    font-size: 11px;
    color: #7b8373;
    line-height: 1.7;
}

.ex7-detail {
    display: grid;
    grid-template-columns: 1fr 1.2fr;
    gap: 12px;
    border-top: 1px solid #e3e6dc;
    padding: 10px 0;
    font-size: 11px;
    line-height: 1.6;
}

.ex7-detail span {
    color: #7a8372;
}

.ex7-detail strong {
    font-weight: 500;
    color: #294d3b;
    overflow-wrap: anywhere;
}

.ex7-legend {
    display: flex;
    flex-wrap: wrap;
    gap: 9px 16px;
    padding: 11px 13px;
    background: #eff1e8;
    border-radius: 0 0 8px 8px;
}

.ex7-legend span {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    color: #606d5e;
    font-size: 10px;
}

.ex7-dot {
    display: inline-block;
    width: 9px;
    height: 9px;
    border-radius: 50%;
    flex-shrink: 0;
}

.ex7-foot {
    display: flex;
    justify-content: space-between;
    flex-wrap: wrap;
    gap: 15px;
    border-top: 1px solid #dce1d4;
    padding: 14px 0;
    margin-top: 15px;
}

.ex7-foot-counts {
    color: #53664f;
    font-size: 11px;
}

.ex7-foot-note {
    color: #818876;
    font-size: 10px;
    max-width: 470px;
    line-height: 1.7;
}

@media (max-width: 850px) {
    .ex7-hero {
        gap: 12px;
    }

    .ex7-art {
        height: 140px;
    }

    .ex7-title {
        font-size: 29px;
    }

    .ex7-steps {
        gap: 15px;
    }
}

@media (max-width: 600px) {
    [data-testid="stMainBlockContainer"] {
        padding: 0 17px 22px !important;
    }

    .ex7-hero {
        grid-template-columns: 1fr;
    }

    .ex7-art {
        height: 150px;
    }

    .ex7-art-note {
        text-align: center;
    }

    .ex7-steps {
        grid-template-columns: 1fr;
        gap: 16px;
    }

    .ex7-route {
        display: none;
    }
}
</style>
"""


def labels(value):
    if isinstance(value, (list, tuple)):
        return [
            str(item).strip()
            for item in value
            if str(item).strip()
        ]

    if value is None or pd.isna(value):
        return []

    return [str(value)]


def shown(value, unit="", decimals=0):
    if value is None or pd.isna(value):
        return "Not recorded"

    if unit or isinstance(value, Number):
        return f"{float(value):,.{decimals}f}{unit}"

    return str(value).strip() or "Not recorded"


def reset_filters():
    for key in list(st.session_state):
        if key.startswith("ex7_"):
            del st.session_state[key]


def reset_view():
    st.session_state["ex7_search"] = None
    st.session_state["ex7_selected"] = None

    st.session_state["ex7_view_revision"] = (
        st.session_state.get("ex7_view_revision", 0) + 1
    )


def sidebar():
    links = []

    for label, page in NAVIGATION:
        active = page == "Explore"

        css_class = (
            "ffc-nav ffc-active"
            if active
            else "ffc-nav"
        )

        current = ' aria-current="page"' if active else ""

        links.append(
            f'<a class="{css_class}" '
            f'href="{page_link(page)}" '
            f'target="_self"{current}>'
            f"{escape(label)}</a>"
        )

    return (
        '<aside id="ffc-sidebar">'
        '<a class="ffc-brand" href="?page=Home" target="_self">'
        '<span class="ffc-brand-mark"></span>'
        "<strong>FOREST FOR<br>CORNWALL</strong>"
        "<small>EXPLORER</small>"
        "</a>"
        '<nav aria-label="Main navigation">'
        + "".join(links)
        + "</nav>"
        '<div class="ffc-sidebar-foot">Research dashboard</div>'
        "</aside>"
    )


def header():
    artwork = image_tag(
        find_image("explore_landscape_layers.png"),
        lazy=False,
    )

    return (
        sidebar()
        + '<div class="ex7-head">'
        '<div class="ex7-breadcrumb">'
        "<span>Forest for Cornwall</span>"
        "<span>›</span>"
        "<span>Explore</span>"
        "</div>"
        '<div class="ex7-hero">'
        "<div>"
        '<div class="ex7-eyebrow">THE PROJECT EXPLORER</div>'
        '<div class="ex7-title" role="heading" aria-level="1">'
        "Explore planting projects."
        "</div>"
        '<p class="ex7-intro">'
        "Find recorded planting projects across Cornwall. "
        "Search a place, compare planting activities and select "
        "a point to explore its recorded details and surroundings."
        "</p>"
        "</div>"
        "<div>"
        '<div class="ex7-art">'
        + artwork
        + "</div>"
        '<div class="ex7-art-note">'
        "Illustrative landscape and map layers"
        "</div>"
        "</div></div></div>"
    )


def instructions():
    steps = [
        (
            "#879b54",
            "01 / SEARCH",
            "M21 21l-5-5M10 18a8 8 0 1 0 0-16"
            " 8 8 0 0 0 0 16",
            "Find a town or project identifier. Choose a "
            "suggestion to move the map.",
        ),
        (
            "#387f78",
            "02 / FILTER",
            "M3 5h18M6 12h12M9 19h6"
            "M8 3v4M16 10v4M12 17v4",
            "Choose years, planting types and funding. "
            "A project can have more than one planting type.",
        ),
        (
            "#b18b4c",
            "03 / EXPLORE",
            "M12 22s8-8 8-14A8 8 0 0 0 4 8"
            "c0 6 8 14 8 14Z"
            "M9 8a3 3 0 1 0 6 0 3 3 0 0 0-6 0",
            "Select a map point to open its details. "
            "Pan and zoom to explore the wider landscape.",
        ),
    ]

    cards = "".join(
        f'<div class="ex7-step" style="--step:{colour}">'
        '<div class="ex7-step-top">'
        '<svg viewBox="0 0 24 24" aria-hidden="true">'
        f'<path d="{path}"/></svg>'
        f'<span class="ex7-step-label">{title}</span>'
        "</div>"
        f"<p>{description}</p>"
        "</div>"
        for colour, title, path, description in steps
    )

    return (
        '<section class="ex7-guide" '
        'aria-label="How to use the map">'
        '<div class="ex7-guide-heading">'
        "How to use this map"
        "</div>"
        '<div class="ex7-steps">'
        + cards
        + "</div>"
        '<svg class="ex7-route" viewBox="0 0 1200 44" '
        'preserveAspectRatio="none" aria-hidden="true">'
        '<path d="M2 32H355V12H400" fill="none" '
        'stroke="#879b54" stroke-width="5" '
        'stroke-linejoin="round"/>'
        '<path d="M400 12H755V32H800" fill="none" '
        'stroke="#387f78" stroke-width="5" '
        'stroke-linejoin="round"/>'
        '<path d="M800 32H1180" fill="none" '
        'stroke="#b18b4c" stroke-width="5"/>'
        '<path d="M1174 23l18 9-18 9Z" fill="#b18b4c"/>'
        "</svg>"
        "</section>"
    )


def detail_rows(rows):
    return "".join(
        '<div class="ex7-detail">'
        f"<span>{escape(label)}</span>"
        f"<strong>{escape(str(value))}</strong>"
        "</div>"
        for label, value in rows
    )


def project_card(project):
    st.markdown(
        '<div class="ex7-panel-title">Project details</div>',
        unsafe_allow_html=True,
    )

    if project is None:
        st.markdown(
            '<div class="ex7-empty">'
            '<div class="ex7-empty-title">Choose a project</div>'
            '<div class="ex7-muted">'
            "Click a point or search for a project identifier "
            "to see its recorded details."
            "</div></div>",
            unsafe_allow_html=True,
        )

        rows = [
            (label, "—")
            for label in (
                "Project ID",
                "Planting year",
                "Planting types",
                "Recorded trees",
                "Gross project area",
                "Hedgerow length",
                "Funding",
            )
        ]

    else:
        year = (
            "Not recorded"
            if pd.isna(project.planting_year)
            else str(int(project.planting_year))
        )

        rows = [
            ("Project ID", project.planting_number),
            ("Planting year", year),
            (
                "Planting types",
                ", ".join(project.planting_types)
                or "Not recorded",
            ),
            (
                "Recorded trees",
                shown(project.get("number_of_trees")),
            ),
            (
                "Gross project area",
                shown(
                    project.get("project_area_ha"),
                    " ha",
                    2,
                ),
            ),
            (
                "Hedgerow length",
                shown(
                    project.get("hedgerow_planted_m"),
                    " m",
                    1,
                ),
            ),
            (
                "Funding",
                ", ".join(project.funding_sources)
                or "Not recorded",
            ),
        ]

    st.markdown(
        detail_rows(rows),
        unsafe_allow_html=True,
    )

    if project is None:
        return

    with st.expander("Landscape context"):
        st.markdown(
            detail_rows([
                (
                    "Distance to NFI woodland",
                    shown(
                        project.get("nearest_nfi_woodland_m"),
                        " m",
                        1,
                    ),
                ),
                (
                    "Priority habitat",
                    shown(project.get("priority_habitat_status")),
                ),
            ]),
            unsafe_allow_html=True,
        )

        st.caption(
            "Straight-line proximity and mapped context do not "
            "establish connectivity, public access or ecological benefit."
        )

    with st.expander("Catchments"):
        st.markdown(
            detail_rows([
                (
                    "Management",
                    shown(project.get("management_name")),
                ),
                (
                    "Operational",
                    shown(project.get("operational_name")),
                ),
            ]),
            unsafe_allow_html=True,
        )

    st.caption(
        "Not recorded means unknown. Recorded zeros are retained. "
        "Project area is not canopy gain."
    )


def apply_filters(
    data,
    year_range,
    include_undated,
    selected_types,
    funding,
    catchment,
    habitat,
):
    keep = pd.Series(False, index=data.index)

    if year_range is not None:
        keep = data.planting_year.between(
            *year_range
        ).fillna(False)

    if include_undated:
        keep = keep | data.planting_year.isna()

    result = data.loc[keep].copy()

    def matches_type(values):
        groups = (
            {planting_group(value) for value in values}
            or {"Other / not recorded"}
        )

        return bool(groups & set(selected_types))

    result = result.loc[
        result.planting_types.map(matches_type)
    ]

    if funding != "All sources":
        result = result.loc[
            result.funding_sources.map(
                lambda values: funding in values
            )
        ]

    if catchment != "All catchments":
        result = result.loc[
            result.management_name.eq(catchment)
        ]

    if habitat != "All habitat contexts":
        result = result.loc[
            result.priority_habitat_status.eq(habitat)
        ]

    return result


def explore(all_projects, mapped):
    st.markdown(
        HOME_STYLE + STYLE + header() + instructions(),
        unsafe_allow_html=True,
    )

    data = mapped.copy()

    required = {
        "planting_number",
        "latitude",
        "longitude",
        "planting_year",
        "planting_types",
        "funding_sources",
    }

    missing = required - set(data.columns)

    if missing:
        st.error(
            "Prepared map data is missing: "
            + ", ".join(sorted(missing))
        )
        return

    for field in ("planting_types", "funding_sources"):
        data[field] = data[field].map(labels)

    data["planting_number"] = (
        data.planting_number.astype(str)
    )

    for field in ("latitude", "longitude", "planting_year"):
        data[field] = pd.to_numeric(
            data[field],
            errors="coerce",
        )

    valid = (
        data.latitude.between(-90, 90)
        & data.longitude.between(-180, 180)
    )

    invalid_coordinates = int((~valid).sum())
    data = data.loc[valid].copy()

    if data.planting_number.duplicated().any():
        st.error(
            "Prepared project identifiers must be unique."
        )
        return

    years = sorted(
        data.planting_year.dropna()
        .astype(int)
        .unique()
        .tolist()
    )

    sources = sorted({
        source
        for values in data.funding_sources
        for source in values
    })

    catchments = (
        sorted(
            data.management_name.dropna()
            .astype(str)
            .unique()
        )
        if "management_name" in data
        else []
    )

    habitats = (
        sorted(
            data.priority_habitat_status.dropna()
            .astype(str)
            .unique()
        )
        if "priority_habitat_status" in data
        else []
    )

    with st.container(key="explore_v7"):
        (
            search_slot,
            mode_slot,
            filter_slot,
            reset_slot,
            download_slot,
        ) = st.columns(
            [3.2, 1.6, 1, 1, 1.3],
            gap="small",
        )

        with filter_slot:
            with st.popover(
                "Filters",
                use_container_width=True,
            ):
                st.markdown("**Filter projects**")

                if len(years) > 1:
                    year_range = st.select_slider(
                        "Year range",
                        options=years,
                        value=(years[0], years[-1]),
                        key="ex7_years",
                    )

                else:
                    year_range = (
                        (years[0], years[0])
                        if years
                        else None
                    )

                    st.caption(
                        "Recorded year: "
                        + (
                            str(years[0])
                            if years
                            else "No dated records"
                        )
                    )

                include_undated = st.checkbox(
                    "Include undated projects",
                    value=True,
                    key="ex7_undated",
                )

                st.markdown("**Planting types**")

                selected_types = [
                    group
                    for index, group in enumerate(
                        list(COLOURS)[:-1]
                    )
                    if st.checkbox(
                        group,
                        value=True,
                        key=f"ex7_type_{index}",
                    )
                ]

                funding = st.selectbox(
                    "Funding source",
                    ["All sources"] + sources,
                    key="ex7_funding",
                )

                catchment = st.selectbox(
                    "Management catchment",
                    ["All catchments"] + catchments,
                    key="ex7_catchment",
                )

                habitat = st.selectbox(
                    "Priority habitat context",
                    ["All habitat contexts"] + habitats,
                    key="ex7_habitat",
                )

                st.caption(
                    "Filters update immediately. Planting "
                    "categories may overlap. The latest year "
                    "may be incomplete."
                )

        with reset_slot:
            st.button(
                "Clear filters",
                on_click=reset_filters,
                key="ex7_clear",
                use_container_width=True,
            )

        filtered = apply_filters(
            data=data,
            year_range=year_range,
            include_undated=include_undated,
            selected_types=selected_types,
            funding=funding,
            catchment=catchment,
            habitat=habitat,
        )

        identifiers = filtered.planting_number.tolist()

        with mode_slot:
            mode = st.radio(
                "Search for",
                ["Projects", "Places"],
                horizontal=True,
                label_visibility="collapsed",
                key="ex7_mode",
            )

        options = (
            identifiers
            if mode == "Projects"
            else sorted(PLACES)
        )

        if st.session_state.get("ex7_search") not in options:
            st.session_state["ex7_search"] = None

        with search_slot:
            choice = st.selectbox(
                "Search",
                options,
                index=None,
                placeholder=(
                    "Type a project identifier…"
                    if mode == "Projects"
                    else "Type a Cornwall town…"
                ),
                label_visibility="collapsed",
                key="ex7_search",
            )

        export = filtered.copy()

        for field in ("planting_types", "funding_sources"):
            export[field] = export[field].map(
                lambda values: " | ".join(values)
            )

        with download_slot:
            st.download_button(
                "Download CSV",
                data=export.to_csv(
                    index=False
                ).encode("utf-8"),
                file_name=(
                    "forest_for_cornwall_filtered_projects.csv"
                ),
                mime="text/csv",
                key="ex7_download",
                use_container_width=True,
            )

        if (
            st.session_state.get("ex7_selected")
            not in identifiers
        ):
            st.session_state["ex7_selected"] = None

        map_column, details_column = st.columns(
            [3.5, 1.15],
            gap="medium",
        )

        with map_column:
            (
                background_slot,
                layers_slot,
                extent_slot,
            ) = st.columns(
                [1.9, 1.1, 1.2],
                gap="small",
            )

            with background_slot:
                basemap = st.radio(
                    "Background",
                    ["Satellite", "Street map"],
                    horizontal=True,
                    label_visibility="collapsed",
                    key="ex7_basemap",
                )

            with layers_slot:
                with st.popover(
                    "Map layers",
                    use_container_width=True,
                ):
                    show_points = st.checkbox(
                        "Planting projects",
                        value=True,
                        key="ex7_points",
                    )

                    overlays = [
                        name
                        for name in available_layers()
                        if st.checkbox(
                            name,
                            key="ex7_layer_" + name,
                        )
                    ]

                    st.caption(
                        "Prepared boundary layers are "
                        "not planting footprints."
                    )

            with extent_slot:
                st.button(
                    "Reset map view",
                    on_click=reset_view,
                    key="ex7_extent",
                    use_container_width=True,
                )

            signature = hashlib.sha256(
                json.dumps([
                    identifiers,
                    mode,
                    choice,
                    basemap,
                    overlays,
                    show_points,
                    st.session_state.get(
                        "ex7_view_revision",
                        0,
                    ),
                ]).encode()
            ).hexdigest()[:12]

            if (
                st.session_state.get("ex7_signature")
                != signature
            ):
                centre, zoom = default_view(filtered)

                if choice and mode == "Places":
                    centre = PLACES[choice]
                    zoom = 12

                elif choice:
                    project = filtered.loc[
                        filtered.planting_number.eq(choice)
                    ].iloc[0]

                    centre = [
                        float(project.latitude),
                        float(project.longitude),
                    ]

                    zoom = 13

                    st.session_state[
                        "ex7_selected"
                    ] = choice

                st.session_state["ex7_centre"] = centre
                st.session_state["ex7_zoom"] = zoom
                st.session_state["ex7_signature"] = signature

            if filtered.empty:
                st.info(
                    "No projects match the filters. Clear "
                    "filters or choose another combination."
                )

            visible_projects = (
                filtered
                if show_points
                else filtered.iloc[:0]
            )

            map_object = build_map(
                projects=visible_projects,
                overlays=overlays,
                basemap=basemap,
                selected=st.session_state.get(
                    "ex7_selected"
                ),
                centre=st.session_state["ex7_centre"],
                zoom=st.session_state["ex7_zoom"],
            )

            response = st_folium(
                map_object,
                height=670,
                use_container_width=True,
                returned_objects=[
                    "last_object_clicked_tooltip",
                    "bounds",
                    "zoom",
                ],
                key="ex7_map_" + signature,
            ) or {}

            bounds = response.get("bounds")

            if (
                bounds
                and bounds.get("_southWest")
                and bounds.get("_northEast")
            ):
                southwest = bounds["_southWest"]
                northeast = bounds["_northEast"]

                numeric_bounds = all(
                    isinstance(
                        point.get(coordinate),
                        Number,
                    )
                    for point in (southwest, northeast)
                    for coordinate in ("lat", "lng")
                )

                if numeric_bounds:
                    st.session_state["ex7_centre"] = [
                        (
                            southwest["lat"]
                            + northeast["lat"]
                        ) / 2,
                        (
                            southwest["lng"]
                            + northeast["lng"]
                        ) / 2,
                    ]

            if response.get("zoom") is not None:
                st.session_state["ex7_zoom"] = (
                    response["zoom"]
                )

            clicked = response.get(
                "last_object_clicked_tooltip"
            )

            if (
                clicked in identifiers
                and clicked
                != st.session_state.get("ex7_selected")
            ):
                st.session_state["ex7_selected"] = clicked
                st.rerun()

            present_groups = (
                {
                    point_group(values)
                    for values in filtered.planting_types
                }
                if show_points
                else set()
            )

            legend = "".join(
                "<span>"
                f'<i class="ex7-dot" '
                f'style="background:{colour}"></i>'
                f"{escape(group)}</span>"
                for group, colour in COLOURS.items()
                if group in present_groups
            )

            st.markdown(
                '<div class="ex7-legend">'
                + legend
                + "</div>",
                unsafe_allow_html=True,
            )

        with details_column:
            with st.container(border=True):
                selected_rows = filtered.loc[
                    filtered.planting_number.eq(
                        st.session_state.get(
                            "ex7_selected"
                        )
                    )
                ]

                project_card(
                    None
                    if selected_rows.empty
                    else selected_rows.iloc[0]
                )

        excluded = max(
            0,
            len(all_projects) - len(data),
        )

        st.markdown(
            '<div class="ex7-foot">'
            '<div class="ex7-foot-counts">'
            f"<b>{len(filtered):,}</b> matching projects · "
            f"<b>{len(data):,}</b> in the usable map dataset · "
            f"<b>{excluded:,}</b> audited records outside it"
            "</div>"
            '<div class="ex7-foot-note">'
            "Points represent recorded locations, not planting "
            "boundaries. Searching moves the map; it does not "
            "restrict results to that town. The mixed-project "
            "colour indicates multiple planting groups."
            "</div></div>",
            unsafe_allow_html=True,
        )

        if invalid_coordinates:
            st.warning(
                f"{invalid_coordinates} prepared map records "
                "have unusable coordinates and were omitted. "
                "Check the preparation outputs."
            )