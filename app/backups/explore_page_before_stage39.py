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


STYLE = '\n<style>\n[data-testid="stMainBlockContainer"] {\n    max-width: 1600px !important;\n    padding: 0 28px 26px calc(var(--ffc-rail) + 28px) !important;\n    margin: 0 auto !important;\n}\n\n.ex7-head,\n.ex7-head *,\n.st-key-explore_v7,\n.st-key-explore_v7 {\n    font-family: Arial, Helvetica, sans-serif !important;\n    box-sizing: border-box;\n}\n\n.ex7-breadcrumb {\n    height: 49px;\n    display: flex;\n    align-items: center;\n    gap: 12px;\n    border-bottom: 1px solid #dce0d3;\n    color: #7b8376;\n    font-size: 11px;\n}\n\n.ex7-hero {\n    display: grid;\n    grid-template-columns: 1.25fr 1fr;\n    gap: 30px;\n    align-items: center;\n    padding: 21px 0 13px;\n}\n\n.ex7-eyebrow {\n    font-size: 9px;\n    letter-spacing: .17em;\n    font-weight: 600;\n    color: #387f78;\n    margin-bottom: 11px;\n}\n\n.ex7-title {\n    font-size: clamp(28px, 3vw, 43px);\n    font-weight: 600;\n    line-height: 1.13;\n    letter-spacing: -.045em;\n    color: #153d32;\n    margin: 0 0 12px;\n}\n\n.ex7-intro {\n    font-size: 13px;\n    line-height: 1.75;\n    color: #6d7767;\n    max-width: 540px;\n    margin: 0;\n}\n\n.ex7-art {\n    height: 180px;\n}\n\n.ex7-art img {\n    width: 100%;\n    height: 100%;\n    object-fit: contain;\n    display: block;\n}\n\n.ex7-art-note {\n    font-size: 9px;\n    color: #89917f;\n    text-align: right;\n}\n\n.ex7-guide {\n    margin: 12px 0 20px;\n    padding: 17px 20px 11px;\n    background: #eff0e7;\n    border: 1px solid #e1e5d7;\n    border-radius: 12px;\n    overflow: hidden;\n}\n\n.ex7-guide-heading {\n    font-size: 11px;\n    color: #153d32;\n    font-weight: 600;\n    margin-bottom: 17px;\n}\n\n.ex7-steps {\n    display: grid;\n    grid-template-columns: repeat(3, minmax(0, 1fr));\n    gap: 28px;\n}\n\n.ex7-step-top {\n    display: flex;\n    align-items: center;\n    gap: 9px;\n    margin-bottom: 7px;\n    color: var(--step);\n}\n\n.ex7-step-label {\n    font-size: 10px;\n    font-weight: 600;\n    letter-spacing: .1em;\n}\n\n.ex7-step svg {\n    width: 18px;\n    height: 18px;\n    fill: none;\n    stroke: currentColor;\n    stroke-width: 1.5;\n    stroke-linecap: round;\n    stroke-linejoin: round;\n    flex-shrink: 0;\n}\n\n.ex7-step p {\n    font-size: 11px !important;\n    line-height: 1.65 !important;\n    font-weight: 400 !important;\n    color: #717b68 !important;\n    margin: 0 !important;\n}\n\n.ex7-route {\n    display: block;\n    width: 100%;\n    height: 27px;\n    margin-top: 7px;\n}\n\n.st-key-explore_v7 [data-testid="stWidgetLabel"] p {\n    font-size: 11px;\n    font-weight: 600;\n    color: #244b3c;\n}\n\n.st-key-explore_v7 [data-baseweb="select"] > div {\n    background: #fcfcf8;\n    border-color: #d8ded1;\n    border-radius: 7px;\n}\n\n.st-key-explore_v7 [data-testid="stButton"] button,\n.st-key-explore_v7 [data-testid="stPopover"] button,\n.st-key-explore_v7 [data-testid="stDownloadButton"] button {\n    border-color: #d5ddce;\n    border-radius: 7px;\n    background: #f9faf4;\n    color: #244b3b;\n    font-size: 11px;\n}\n\n.st-key-explore_v7 [data-testid="stDownloadButton"] button {\n    background: #cddd79;\n    border-color: #cddd79;\n    font-weight: 600;\n}\n\n.st-key-explore_v7\n[data-testid="stVerticalBlockBorderWrapper"] > div {\n    border-color: #dce1d5 !important;\n    border-radius: 10px !important;\n    background: rgba(255,255,255,.25);\n}\n\n.st-key-explore_v7 iframe {\n    border-radius: 10px;\n}\n\n.ex7-panel-title {\n    font-size: 14px;\n    font-weight: 600;\n    color: #153d32;\n    margin: 0 0 12px;\n}\n\n.ex7-empty {\n    text-align: center;\n    padding: 24px 5px 20px;\n}\n\n.ex7-empty-title {\n    font-size: 14px;\n    font-weight: 600;\n    color: #244b3b;\n    margin-bottom: 8px;\n}\n\n.ex7-muted {\n    font-size: 11px;\n    color: #7b8373;\n    line-height: 1.7;\n}\n\n.ex7-detail {\n    display: grid;\n    grid-template-columns: 1fr 1.2fr;\n    gap: 12px;\n    border-top: 1px solid #e3e6dc;\n    padding: 10px 0;\n    font-size: 11px;\n    line-height: 1.6;\n}\n\n.ex7-detail span {\n    color: #7a8372;\n}\n\n.ex7-detail strong {\n    font-weight: 500;\n    color: #294d3b;\n    overflow-wrap: anywhere;\n}\n\n.ex7-legend {\n    display: flex;\n    flex-wrap: wrap;\n    gap: 9px 16px;\n    padding: 11px 13px;\n    background: #eff1e8;\n    border-radius: 0 0 8px 8px;\n}\n\n.ex7-legend span {\n    display: inline-flex;\n    align-items: center;\n    gap: 6px;\n    color: #606d5e;\n    font-size: 10px;\n}\n\n.ex7-dot {\n    display: inline-block;\n    width: 9px;\n    height: 9px;\n    border-radius: 50%;\n    flex-shrink: 0;\n}\n\n.ex7-foot {\n    display: flex;\n    justify-content: space-between;\n    flex-wrap: wrap;\n    gap: 15px;\n    border-top: 1px solid #dce1d4;\n    padding: 14px 0;\n    margin-top: 15px;\n}\n\n.ex7-foot-counts {\n    color: #53664f;\n    font-size: 11px;\n}\n\n.ex7-foot-note {\n    color: #818876;\n    font-size: 10px;\n    max-width: 470px;\n    line-height: 1.7;\n}\n\n@media (max-width: 850px) {\n    .ex7-hero {\n        gap: 12px;\n    }\n\n    .ex7-art {\n        height: 140px;\n    }\n\n    .ex7-title {\n        font-size: 29px;\n    }\n\n    .ex7-steps {\n        gap: 15px;\n    }\n}\n\n@media (max-width: 600px) {\n    [data-testid="stMainBlockContainer"] {\n        padding: 0 17px 22px !important;\n    }\n\n    .ex7-hero {\n        grid-template-columns: 1fr;\n    }\n\n    .ex7-art {\n        height: 150px;\n    }\n\n    .ex7-art-note {\n        text-align: center;\n    }\n\n    .ex7-steps {\n        grid-template-columns: 1fr;\n        gap: 16px;\n    }\n\n    .ex7-route {\n        display: none;\n    }\n}\n</style>\n'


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
    from explore_map import LAYERS

    guidance = instructions().replace(
        '<div class="ex7-guide-heading">How to use this map</div>',
        '<div class="ex7-guide-heading" role="heading" '
        'aria-level="2">How to use this map</div>'
        '<p class="ex8-short">'
        'Search for a project or place, adjust the filters, '
        'then select a point.</p>',
    )

    st.markdown(
        HOME_STYLE + STYLE + EXTRA_STYLE + header() + guidance,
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

    data["planting_number"] = data.planting_number.astype(str)

    for field in ("latitude", "longitude", "planting_year"):
        data[field] = pd.to_numeric(data[field], errors="coerce")

    valid = (
        data.latitude.between(-90, 90)
        & data.longitude.between(-180, 180)
    )

    invalid_coordinates = int((~valid).sum())
    data = data.loc[valid].copy()

    if data.planting_number.duplicated().any():
        st.error("Prepared project identifiers must be unique.")
        return

    years = sorted(
        data.planting_year.dropna().astype(int).unique().tolist()
    )

    sources = sorted({
        value
        for values in data.funding_sources
        for value in values
    })

    catchments = (
        sorted(
            data.management_name.dropna().astype(str).unique()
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
            filter_slot,
            background_slot,
            clear_slot,
            extent_slot,
        ) = st.columns(
            [1.25, 1.4, 1.15, 1.3],
            gap="medium",
        )

        with filter_slot:
            with st.popover(
                "Project filters",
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
                    "Filters update immediately. Planting types "
                    "can overlap. The latest year may be incomplete."
                )

        with background_slot:
            basemap = st.selectbox(
                "Map background",
                ["Satellite", "Street map"],
                label_visibility="collapsed",
                key="ex7_basemap",
            )

        with clear_slot:
            st.button(
                "Clear filters",
                on_click=reset_filters,
                key="ex7_clear",
                use_container_width=True,
            )

        with extent_slot:
            st.button(
                "Reset map view",
                on_click=reset_view,
                key="ex7_extent",
                use_container_width=True,
            )

        filtered = apply_filters(
            data,
            year_range,
            include_undated,
            selected_types,
            funding,
            catchment,
            habitat,
        )

        identifiers = filtered.planting_number.tolist()

        mode_slot, search_slot = st.columns(
            [1, 3],
            gap="medium",
        )

        with mode_slot:
            mode = st.selectbox(
                "Search for",
                ["Projects", "Places"],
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
                "Search a project or town",
                options,
                index=None,
                placeholder=(
                    "Start typing, then choose a suggestion…"
                ),
                key="ex7_search",
            )

        st.markdown(
            '<div class="ex8-result">'
            f'Showing <strong>{len(filtered):,}</strong> of '
            f'<strong>{len(data):,}</strong> mappable projects'
            '</div>',
            unsafe_allow_html=True,
        )

        if filtered.empty:
            st.info("No projects match these filters")

            st.button(
                "Reset filters",
                on_click=reset_filters,
                key="ex7_empty_reset",
            )

        if (
            st.session_state.get("ex7_selected")
            not in identifiers
        ):
            st.session_state["ex7_selected"] = None

        map_column, details_column = st.columns(
            [3.3, 1.25],
            gap="medium",
        )

        with details_column:
            with st.container(border=True):
                st.markdown(
                    '<div class="ex7-panel-title">'
                    'Map layers and key</div>',
                    unsafe_allow_html=True,
                )

                show_points = st.checkbox(
                    "Planting projects",
                    value=True,
                    key="ex7_points",
                )

                st.caption(
                    "Point colours show planting groups. "
                    "The full point key is beneath the map."
                )

                ready = available_layers()
                overlays = []

                for name, specification in LAYERS.items():
                    filename, colour = specification
                    enabled = name in ready

                    checked = st.checkbox(
                        name,
                        key="ex7_layer_" + name,
                        disabled=not enabled,
                    )

                    if checked and enabled:
                        overlays.append(name)

                    description = {
                        "Existing woodland": (
                            "NFI England 2024 woodland polygons"
                        ),
                        "Priority habitats": (
                            "Priority Habitats Inventory polygons; "
                            "not Nature Recovery opportunity areas"
                        ),
                        "LSOA boundaries": (
                            "Statistical-area outlines; "
                            "no deprivation shading"
                        ),
                    }.get(
                        name,
                        "Catchment boundary outlines",
                    )

                    if not enabled:
                        description = (
                            "Display file unavailable: run the "
                            "context-layer preparation script."
                        )

                    st.markdown(
                        '<div class="ex8-key">'
                        '<span class="ex8-swatch" '
                        f'style="color:{colour}"></span>'
                        f'{escape(description)}'
                        '</div>',
                        unsafe_allow_html=True,
                    )

                st.caption(
                    "Layers provide context. They do not show "
                    "planting footprints or public access."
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
                st.session_state["ex7_selected"] = choice

            st.session_state["ex7_centre"] = centre
            st.session_state["ex7_zoom"] = zoom
            st.session_state["ex7_signature"] = signature

        with map_column:
            visible_projects = (
                filtered
                if show_points
                else filtered.iloc[:0]
            )

            map_object = build_map(
                visible_projects,
                overlays,
                basemap,
                st.session_state.get("ex7_selected"),
                st.session_state["ex7_centre"],
                st.session_state["ex7_zoom"],
            )

            response = st_folium(
                map_object,
                height=700,
                use_container_width=True,
                returned_objects=[
                    "last_object_clicked_tooltip",
                    "bounds",
                    "zoom",
                ],
                key="ex8_map_" + signature,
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
                st.session_state["ex7_zoom"] = response["zoom"]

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

            present = (
                {
                    point_group(values)
                    for values in filtered.planting_types
                }
                if show_points
                else set()
            )

            legend = "".join(
                '<span>'
                '<i class="ex7-dot" '
                f'style="background:{colour}"></i>'
                f'{escape(group)}</span>'
                for group, colour in COLOURS.items()
                if group in present
            )

            st.markdown(
                '<div class="ex7-legend">'
                + legend
                + '</div>',
                unsafe_allow_html=True,
            )

            st.caption(
                "The mixed-project colour indicates multiple "
                "planting groups. Select a point to see its "
                "full planting labels."
            )

        with details_column:
            with st.container(border=True):
                selected = filtered.loc[
                    filtered.planting_number.eq(
                        st.session_state.get(
                            "ex7_selected"
                        )
                    )
                ]

                project_card(
                    None
                    if selected.empty
                    else selected.iloc[0]
                )

        st.markdown("**Download these results**")

        st.caption(
            f"The CSV contains all {len(filtered):,} matching "
            "mappable project records, including points outside "
            "the current map view. It excludes audited records "
            "without usable map locations. Searching a town moves "
            "the map and does not change the download selection."
        )

        export = filtered.copy()

        for field in ("planting_types", "funding_sources"):
            export[field] = export[field].map(
                lambda values: " | ".join(values)
            )

        st.download_button(
            "Download matching mapped records",
            export.to_csv(index=False).encode("utf-8"),
            "forest_for_cornwall_matching_mapped_projects.csv",
            "text/csv",
            key="ex7_download",
        )

        excluded = max(
            0,
            len(all_projects) - len(data),
        )

        st.caption(
            f"Map coverage: {len(data):,} mappable projects; "
            f"{excluded:,} audited records outside the usable "
            "map dataset. Points are recorded locations, not "
            "planting boundaries. Nearby planting does not "
            "establish public access or measured benefit."
        )

        if invalid_coordinates:
            st.warning(
                f"{invalid_coordinates} prepared map records "
                "have unusable coordinates and were omitted. "
                "Check the preparation outputs."
            )

EXTRA_STYLE = '\n<style>\n.ex7-guide-heading {\n    font-size: 21px !important;\n    line-height: 1.3;\n    font-weight: 600;\n    margin: 0 0 7px;\n    letter-spacing: -.03em;\n}\n\n.ex8-short {\n    font-size: 12px;\n    color: #6c7865;\n    line-height: 1.7;\n    margin: 0 0 20px;\n}\n\n.ex8-result {\n    font-size: 13px;\n    color: #264b38;\n    padding: 12px 0 10px;\n}\n\n.ex8-result strong {\n    font-weight: 600;\n}\n\n.ex8-key {\n    display: flex;\n    align-items: flex-start;\n    gap: 8px;\n    font-size: 10px;\n    color: #74806c;\n    line-height: 1.6;\n    margin: 0 0 11px 25px;\n}\n\n.ex8-swatch {\n    width: 14px;\n    height: 10px;\n    flex-shrink: 0;\n    border: 1px solid currentColor;\n    background: currentColor;\n    opacity: .65;\n    margin-top: 3px;\n}\n\n.st-key-explore_v7 button {\n    min-height: 39px !important;\n    height: auto !important;\n    white-space: normal !important;\n}\n\n.st-key-explore_v7 button p {\n    font-family: Arial, Helvetica, sans-serif !important;\n    font-size: 12px !important;\n    line-height: 1.35 !important;\n}\n\n.st-key-explore_v7 [data-testid="stWidgetLabel"] p {\n    font-size: 12px !important;\n    line-height: 1.5 !important;\n}\n\n.st-key-explore_v7 [data-testid="stCaptionContainer"] p {\n    font-size: 11px !important;\n    line-height: 1.65 !important;\n}\n\n.st-key-explore_v7 [data-testid="stDownloadButton"] {\n    margin-top: 10px;\n}\n</style>\n'
