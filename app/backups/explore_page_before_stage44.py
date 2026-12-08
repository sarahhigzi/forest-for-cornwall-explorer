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
from home_page import HOME_STYLE, NAVIGATION, page_link, find_image, image_tag
from explore_map import COLOURS, planting_group, point_group, available_layers, build_map, default_view
COLOURS.update({'Woodland': '#00A66C', 'Hedgerow': '#00BFE5', 'Agroforestry / parkland': '#F58232', 'Orchard': '#F3CC39', 'Shelterbelt': '#9463E8', 'Other / not recorded': '#647482', 'Multiple planting groups': '#E45B91'})
PLACES = {'Truro': [50.264, -5.052], 'Bodmin': [50.471, -4.718], 'Falmouth': [50.153, -5.071], 'Penzance': [50.119, -5.537], 'St Ives': [50.211, -5.48], 'Newquay': [50.415, -5.074], 'St Austell': [50.338, -4.79], 'Camborne': [50.214, -5.299], 'Redruth': [50.233, -5.227], 'Helston': [50.102, -5.274], 'Launceston': [50.637, -4.36], 'Liskeard': [50.455, -4.465], 'Saltash': [50.409, -4.211], 'Bude': [50.829, -4.546], 'Wadebridge': [50.518, -4.836], 'Padstow': [50.542, -4.937]}
STYLE = '\n<style>\n[data-testid="stMainBlockContainer"] {\n    max-width: 1600px !important;\n    padding: 0 28px 26px calc(var(--ffc-rail) + 28px) !important;\n    margin: 0 auto !important;\n}\n\n.ex7-head,\n.ex7-head *,\n.st-key-explore_v7,\n.st-key-explore_v7 {\n    font-family: Arial, Helvetica, sans-serif !important;\n    box-sizing: border-box;\n}\n\n.ex7-breadcrumb {\n    height: 49px;\n    display: flex;\n    align-items: center;\n    gap: 12px;\n    border-bottom: 1px solid #dce0d3;\n    color: #7b8376;\n    font-size: 11px;\n}\n\n.ex7-hero {\n    display: grid;\n    grid-template-columns: 1.25fr 1fr;\n    gap: 30px;\n    align-items: center;\n    padding: 21px 0 13px;\n}\n\n.ex7-eyebrow {\n    font-size: 9px;\n    letter-spacing: .17em;\n    font-weight: 600;\n    color: #387f78;\n    margin-bottom: 11px;\n}\n\n.ex7-title {\n    font-size: clamp(28px, 3vw, 43px);\n    font-weight: 600;\n    line-height: 1.13;\n    letter-spacing: -.045em;\n    color: #153d32;\n    margin: 0 0 12px;\n}\n\n.ex7-intro {\n    font-size: 13px;\n    line-height: 1.75;\n    color: #6d7767;\n    max-width: 540px;\n    margin: 0;\n}\n\n.ex7-art {\n    height: 180px;\n}\n\n.ex7-art img {\n    width: 100%;\n    height: 100%;\n    object-fit: contain;\n    display: block;\n}\n\n.ex7-art-note {\n    font-size: 9px;\n    color: #89917f;\n    text-align: right;\n}\n\n.ex7-guide {\n    margin: 12px 0 20px;\n    padding: 17px 20px 11px;\n    background: #eff0e7;\n    border: 1px solid #e1e5d7;\n    border-radius: 12px;\n    overflow: hidden;\n}\n\n.ex7-guide-heading {\n    font-size: 11px;\n    color: #153d32;\n    font-weight: 600;\n    margin-bottom: 17px;\n}\n\n.ex7-steps {\n    display: grid;\n    grid-template-columns: repeat(3, minmax(0, 1fr));\n    gap: 28px;\n}\n\n.ex7-step-top {\n    display: flex;\n    align-items: center;\n    gap: 9px;\n    margin-bottom: 7px;\n    color: var(--step);\n}\n\n.ex7-step-label {\n    font-size: 10px;\n    font-weight: 600;\n    letter-spacing: .1em;\n}\n\n.ex7-step svg {\n    width: 18px;\n    height: 18px;\n    fill: none;\n    stroke: currentColor;\n    stroke-width: 1.5;\n    stroke-linecap: round;\n    stroke-linejoin: round;\n    flex-shrink: 0;\n}\n\n.ex7-step p {\n    font-size: 11px !important;\n    line-height: 1.65 !important;\n    font-weight: 400 !important;\n    color: #717b68 !important;\n    margin: 0 !important;\n}\n\n.ex7-route {\n    display: block;\n    width: 100%;\n    height: 27px;\n    margin-top: 7px;\n}\n\n.st-key-explore_v7 [data-testid="stWidgetLabel"] p {\n    font-size: 11px;\n    font-weight: 600;\n    color: #244b3c;\n}\n\n.st-key-explore_v7 [data-baseweb="select"] > div {\n    background: #fcfcf8;\n    border-color: #d8ded1;\n    border-radius: 7px;\n}\n\n.st-key-explore_v7 [data-testid="stButton"] button,\n.st-key-explore_v7 [data-testid="stPopover"] button,\n.st-key-explore_v7 [data-testid="stDownloadButton"] button {\n    border-color: #d5ddce;\n    border-radius: 7px;\n    background: #f9faf4;\n    color: #244b3b;\n    font-size: 11px;\n}\n\n.st-key-explore_v7 [data-testid="stDownloadButton"] button {\n    background: #cddd79;\n    border-color: #cddd79;\n    font-weight: 600;\n}\n\n.st-key-explore_v7\n[data-testid="stVerticalBlockBorderWrapper"] > div {\n    border-color: #dce1d5 !important;\n    border-radius: 10px !important;\n    background: rgba(255,255,255,.25);\n}\n\n.st-key-explore_v7 iframe {\n    border-radius: 10px;\n}\n\n.ex7-panel-title {\n    font-size: 14px;\n    font-weight: 600;\n    color: #153d32;\n    margin: 0 0 12px;\n}\n\n.ex7-empty {\n    text-align: center;\n    padding: 24px 5px 20px;\n}\n\n.ex7-empty-title {\n    font-size: 14px;\n    font-weight: 600;\n    color: #244b3b;\n    margin-bottom: 8px;\n}\n\n.ex7-muted {\n    font-size: 11px;\n    color: #7b8373;\n    line-height: 1.7;\n}\n\n.ex7-detail {\n    display: grid;\n    grid-template-columns: 1fr 1.2fr;\n    gap: 12px;\n    border-top: 1px solid #e3e6dc;\n    padding: 10px 0;\n    font-size: 11px;\n    line-height: 1.6;\n}\n\n.ex7-detail span {\n    color: #7a8372;\n}\n\n.ex7-detail strong {\n    font-weight: 500;\n    color: #294d3b;\n    overflow-wrap: anywhere;\n}\n\n.ex7-legend {\n    display: flex;\n    flex-wrap: wrap;\n    gap: 9px 16px;\n    padding: 11px 13px;\n    background: #eff1e8;\n    border-radius: 0 0 8px 8px;\n}\n\n.ex7-legend span {\n    display: inline-flex;\n    align-items: center;\n    gap: 6px;\n    color: #606d5e;\n    font-size: 10px;\n}\n\n.ex7-dot {\n    display: inline-block;\n    width: 9px;\n    height: 9px;\n    border-radius: 50%;\n    flex-shrink: 0;\n}\n\n.ex7-foot {\n    display: flex;\n    justify-content: space-between;\n    flex-wrap: wrap;\n    gap: 15px;\n    border-top: 1px solid #dce1d4;\n    padding: 14px 0;\n    margin-top: 15px;\n}\n\n.ex7-foot-counts {\n    color: #53664f;\n    font-size: 11px;\n}\n\n.ex7-foot-note {\n    color: #818876;\n    font-size: 10px;\n    max-width: 470px;\n    line-height: 1.7;\n}\n\n@media (max-width: 850px) {\n    .ex7-hero {\n        gap: 12px;\n    }\n\n    .ex7-art {\n        height: 140px;\n    }\n\n    .ex7-title {\n        font-size: 29px;\n    }\n\n    .ex7-steps {\n        gap: 15px;\n    }\n}\n\n@media (max-width: 600px) {\n    [data-testid="stMainBlockContainer"] {\n        padding: 0 17px 22px !important;\n    }\n\n    .ex7-hero {\n        grid-template-columns: 1fr;\n    }\n\n    .ex7-art {\n        height: 150px;\n    }\n\n    .ex7-art-note {\n        text-align: center;\n    }\n\n    .ex7-steps {\n        grid-template-columns: 1fr;\n        gap: 16px;\n    }\n\n    .ex7-route {\n        display: none;\n    }\n}\n</style>\n'

def labels(value):
    if isinstance(value, (list, tuple)):
        return [str(item).strip() for item in value if str(item).strip()]
    if value is None or pd.isna(value):
        return []
    return [str(value)]

def shown(value, unit='', decimals=0):
    if value is None or pd.isna(value):
        return 'Not recorded'
    if unit or isinstance(value, Number):
        return f'{float(value):,.{decimals}f}{unit}'
    return str(value).strip() or 'Not recorded'

def reset_filters():
    for key in list(st.session_state):
        if key.startswith('ex7_'):
            del st.session_state[key]

def reset_view():
    st.session_state['ex7_search'] = None
    st.session_state['ex7_selected'] = None
    st.session_state['ex7_view_revision'] = st.session_state.get('ex7_view_revision', 0) + 1

def sidebar():
    links = []
    for label, page in NAVIGATION:
        active = page == 'Explore'
        css_class = 'ffc-nav ffc-active' if active else 'ffc-nav'
        current = ' aria-current="page"' if active else ''
        links.append(f'<a class="{css_class}" href="{page_link(page)}" target="_self"{current}>{escape(label)}</a>')
    return '<aside id="ffc-sidebar"><a class="ffc-brand" href="?page=Home" target="_self"><span class="ffc-brand-mark"></span><strong>FOREST FOR<br>CORNWALL</strong><small>EXPLORER</small></a><nav aria-label="Main navigation">' + ''.join(links) + '</nav><div class="ffc-sidebar-foot">Research dashboard</div></aside>'

def header():
    artwork = image_tag(find_image('explore_landscape_layers.png'), lazy=False)
    return sidebar() + '<div class="ex7-head"><div class="ex7-breadcrumb"><span>Forest for Cornwall</span><span>›</span><span>Explore</span></div><div class="ex7-hero"><div><div class="ex7-eyebrow">THE PROJECT EXPLORER</div><div class="ex7-title" role="heading" aria-level="1">Explore planting projects.</div><p class="ex7-intro">Find recorded planting projects across Cornwall. Search a place, compare planting activities and select a point to explore its recorded details and surroundings.</p></div><div><div class="ex7-art">' + artwork + '</div><div class="ex7-art-note">Illustrative landscape and map layers</div></div></div></div>'

def instructions():
    style = """
    <style>
    .ex43-guide,
    .ex43-guide * {
        box-sizing: border-box;
        font-family: Arial, Helvetica, sans-serif !important;
    }

    .ex43-guide {
        margin: 15px 0 27px;
    }

    .ex43-kicker {
        font-size: 10px;
        letter-spacing: .17em;
        font-weight: 600;
        color: #387f78;
        margin-bottom: 11px;
    }

    .ex43-heading {
        font-size: clamp(25px, 2.5vw, 35px);
        font-weight: 600;
        color: #153d32;
        line-height: 1.15;
        letter-spacing: -.045em;
        margin: 0;
    }

    .ex43-grid {
        position: relative;
        display: grid;
        grid-template-columns: repeat(3, minmax(0, 1fr));
        gap: 23px;
        margin-top: 22px;
        padding-top: 24px;
        isolation: isolate;
    }

    .ex43-grid::before {
        content: "";
        position: absolute;
        top: 0;
        left: 16.67%;
        right: 16.67%;
        height: 1px;
        background: linear-gradient(
            to right,
            #879b54,
            #387f78,
            #b18b4c
        );
    }

    .ex43-card {
        --accent: #879b54;
        --tint: #edf0e3;

        position: relative;
        display: flex;
        flex-direction: column;
        min-width: 0;
        min-height: 240px;
        padding: 23px;
        border: 1px solid #dfe4d5;
        border-radius: 22px;
        background: #fbfbf6;
        box-shadow: 0 7px 20px rgba(35,55,35,.035);
    }

    .ex43-card::before {
        content: "";
        position: absolute;
        top: -28px;
        left: calc(50% - 4px);
        width: 8px;
        height: 8px;
        border: 2px solid #f7f6f0;
        border-radius: 50%;
        background: var(--accent);
    }

    .ex43-card.filter {
        --accent: #387f78;
        --tint: #e6efeb;
    }

    .ex43-card.explore {
        --accent: #b18b4c;
        --tint: #f3ecdf;
    }

    .ex43-card-top {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 15px;
        margin-bottom: 20px;
    }

    .ex43-label {
        color: var(--accent);
        font-size: 10px;
        font-weight: 600;
        letter-spacing: .15em;
    }

    .ex43-number {
        display: grid;
        place-items: center;
        width: 35px;
        height: 35px;
        flex-shrink: 0;
        border-radius: 50%;
        background: var(--tint);
        color: var(--accent);
        font-size: 13px;
    }

    .ex43-guide .ex43-card h3 {
        font-family: Arial, Helvetica, sans-serif !important;
        font-size: clamp(18px, 1.8vw, 23px) !important;
        font-weight: 600 !important;
        line-height: 1.25 !important;
        letter-spacing: -.035em;
        color: #153d32 !important;
        margin: 0 0 10px !important;
        padding: 0 !important;
    }

    .ex43-guide .ex43-card p {
        font-size: 12px !important;
        font-weight: 400 !important;
        line-height: 1.75 !important;
        color: #6c7666 !important;
        margin: 0 0 22px !important;
    }

    .ex43-footer {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 12px;
        margin-top: auto;
        padding-top: 15px;
        border-top: 1px solid #e2e6d9;
        color: var(--accent);
        font-size: 11px;
        font-weight: 600;
    }

    .ex43-footer span {
        font-size: 20px;
        font-weight: 400;
        line-height: 1;
    }

    @media (max-width: 850px) {
        .ex43-grid {
            gap: 14px;
        }

        .ex43-card {
            padding: 19px;
        }
    }

    @media (max-width: 700px) {
        .ex43-grid {
            grid-template-columns: 1fr;
            gap: 14px;
            padding-top: 0;
            margin-top: 18px;
        }

        .ex43-grid::before,
        .ex43-card::before {
            display: none;
        }

        .ex43-card {
            min-height: 0;
        }

        .ex43-card-top {
            margin-bottom: 15px;
        }
    }
    </style>
    """

    steps = [
        (
            "search",
            "SEARCH",
            "01",
            "Find a project or place",
            "Type a project identifier or choose Places to "
            "search a Cornwall town. Select a suggestion "
            "to move the map.",
            "Choose a suggestion",
        ),
        (
            "filter",
            "FILTER",
            "02",
            "Choose what to show",
            "Open Project filters to compare years, planting "
            "types and funding. A project can have more "
            "than one planting type.",
            "Adjust the project filters",
        ),
        (
            "explore",
            "EXPLORE",
            "03",
            "Select a project",
            "Click a project point to read its details. "
            "Use + and − to zoom, or drag the map to explore.",
            "Read the project details",
        ),
    ]

    cards = "".join(
        f'<article class="ex43-card {kind}">'
        '<div class="ex43-card-top">'
        f'<span class="ex43-label">{label}</span>'
        f'<span class="ex43-number">{number}</span>'
        '</div>'
        f'<h3>{title}</h3>'
        f'<p>{description}</p>'
        '<div class="ex43-footer">'
        f'{footer}<span aria-hidden="true">→</span>'
        '</div>'
        '</article>'
        for (
            kind,
            label,
            number,
            title,
            description,
            footer,
        ) in steps
    )

    return (
        style
        + '<section class="ex43-guide" '
        'aria-labelledby="ex43-heading">'
        '<div class="ex43-kicker">GETTING STARTED</div>'
        '<div id="ex43-heading" class="ex43-heading" '
        'role="heading" aria-level="2">'
        'How to use this map'
        '</div>'
        '<div class="ex43-grid">'
        + cards
        + '</div></section>'
    )

def detail_rows(rows):
    return ''.join((f'<div class="ex7-detail"><span>{escape(label)}</span><strong>{escape(str(value))}</strong></div>' for label, value in rows))

def project_card(project):
    st.markdown('<div class="ex7-panel-title">Project details</div>', unsafe_allow_html=True)
    if project is None:
        st.markdown('<div class="ex7-empty"><div class="ex7-empty-title">Choose a project</div><div class="ex7-muted">Click a point or search for a project identifier to see its recorded details.</div></div>', unsafe_allow_html=True)
        rows = [(label, '—') for label in ('Project ID', 'Planting year', 'Planting types', 'Recorded trees', 'Gross project area', 'Hedgerow length', 'Funding')]
    else:
        year = 'Not recorded' if pd.isna(project.planting_year) else str(int(project.planting_year))
        rows = [('Project ID', project.planting_number), ('Planting year', year), ('Planting types', ', '.join(project.planting_types) or 'Not recorded'), ('Recorded trees', shown(project.get('number_of_trees'))), ('Gross project area', shown(project.get('project_area_ha'), ' ha', 2)), ('Hedgerow length', shown(project.get('hedgerow_planted_m'), ' m', 1)), ('Funding', ', '.join(project.funding_sources) or 'Not recorded')]
    st.markdown(detail_rows(rows), unsafe_allow_html=True)
    if project is None:
        return
    with st.expander('Landscape context'):
        st.markdown(detail_rows([('Distance to NFI woodland', shown(project.get('nearest_nfi_woodland_m'), ' m', 1)), ('Priority habitat', shown(project.get('priority_habitat_status')))]), unsafe_allow_html=True)
        st.caption('Straight-line proximity and mapped context do not establish connectivity, public access or ecological benefit.')
    with st.expander('Catchments'):
        st.markdown(detail_rows([('Management', shown(project.get('management_name'))), ('Operational', shown(project.get('operational_name')))]), unsafe_allow_html=True)
    st.caption('Not recorded means unknown. Recorded zeros are retained. Project area is not canopy gain.')

def apply_filters(data, year_range, include_undated, selected_types, funding, catchment, habitat):
    keep = pd.Series(False, index=data.index)
    if year_range is not None:
        keep = data.planting_year.between(*year_range).fillna(False)
    if include_undated:
        keep = keep | data.planting_year.isna()
    result = data.loc[keep].copy()

    def matches_type(values):
        groups = {planting_group(value) for value in values} or {'Other / not recorded'}
        return bool(groups & set(selected_types))
    result = result.loc[result.planting_types.map(matches_type)]
    if funding != 'All sources':
        result = result.loc[result.funding_sources.map(lambda values: funding in values)]
    if catchment != 'All catchments':
        result = result.loc[result.management_name.eq(catchment)]
    if habitat != 'All habitat contexts':
        result = result.loc[result.priority_habitat_status.eq(habitat)]
    return result

def explore(all_projects, mapped):
    from explore_map import LAYERS
    guidance = instructions().replace('<div class="ex7-guide-heading">How to use this map</div>', '<div class="ex7-guide-heading" role="heading" aria-level="2">How to use this map</div><p class="ex8-short">Search for a project or place, adjust the filters, then select a point.</p>')
    st.markdown(HOME_STYLE + STYLE + EXTRA_STYLE + header() + guidance, unsafe_allow_html=True)
    data = mapped.copy()
    required = {'planting_number', 'latitude', 'longitude', 'planting_year', 'planting_types', 'funding_sources'}
    missing = required - set(data.columns)
    if missing:
        st.error('Prepared map data is missing: ' + ', '.join(sorted(missing)))
        return
    for field in ('planting_types', 'funding_sources'):
        data[field] = data[field].map(labels)
    data['planting_number'] = data.planting_number.astype(str)
    for field in ('latitude', 'longitude', 'planting_year'):
        data[field] = pd.to_numeric(data[field], errors='coerce')
    valid = data.latitude.between(-90, 90) & data.longitude.between(-180, 180)
    invalid_coordinates = int((~valid).sum())
    data = data.loc[valid].copy()
    if data.planting_number.duplicated().any():
        st.error('Prepared project identifiers must be unique.')
        return
    years = sorted(data.planting_year.dropna().astype(int).unique().tolist())
    sources = sorted({value for values in data.funding_sources for value in values})
    catchments = sorted(data.management_name.dropna().astype(str).unique()) if 'management_name' in data else []
    habitats = sorted(data.priority_habitat_status.dropna().astype(str).unique()) if 'priority_habitat_status' in data else []
    with st.container(key='explore_v7'):
        filter_slot, background_slot, clear_slot, extent_slot = st.columns([1.25, 1.4, 1.15, 1.3], gap='medium')
        with filter_slot:
            with st.popover('Project filters', use_container_width=True):
                st.markdown('**Filter projects**')
                if len(years) > 1:
                    year_range = st.select_slider('Year range', options=years, value=(years[0], years[-1]), key='ex7_years')
                else:
                    year_range = (years[0], years[0]) if years else None
                    st.caption('Recorded year: ' + (str(years[0]) if years else 'No dated records'))
                include_undated = st.checkbox('Include undated projects', value=True, key='ex7_undated')
                st.markdown('**Planting types**')
                selected_types = [group for index, group in enumerate(list(COLOURS)[:-1]) if st.checkbox(group, value=True, key=f'ex7_type_{index}')]
                funding = st.selectbox('Funding source', ['All sources'] + sources, key='ex7_funding')
                catchment = st.selectbox('Management catchment', ['All catchments'] + catchments, key='ex7_catchment')
                habitat = st.selectbox('Priority habitat context', ['All habitat contexts'] + habitats, key='ex7_habitat')
                st.caption('Filters update immediately. Planting types can overlap. The latest year may be incomplete.')
        with background_slot:
            basemap = st.selectbox('Map background', ['Satellite', 'Street map'], label_visibility='collapsed', key='ex7_basemap')
        with clear_slot:
            st.button('Clear filters', on_click=reset_filters, key='ex7_clear', use_container_width=True)
        with extent_slot:
            st.button('Reset map view', on_click=reset_view, key='ex7_extent', use_container_width=True)
        filtered = apply_filters(data, year_range, include_undated, selected_types, funding, catchment, habitat)
        identifiers = filtered.planting_number.tolist()
        mode_slot, search_slot = st.columns([1, 3], gap='medium')
        with mode_slot:
            mode = st.selectbox('Search for', ['Projects', 'Places'], key='ex7_mode')
        options = identifiers if mode == 'Projects' else sorted(PLACES)
        if st.session_state.get('ex7_search') not in options:
            st.session_state['ex7_search'] = None
        with search_slot:
            choice = st.selectbox('Search a project or town', options, index=None, placeholder='Start typing, then choose a suggestion…', key='ex7_search')
        st.markdown(f'<div class="ex8-result">Showing <strong>{len(filtered):,}</strong> of <strong>{len(data):,}</strong> mappable projects</div>', unsafe_allow_html=True)
        if filtered.empty:
            st.info('No projects match these filters')
            st.button('Reset filters', on_click=reset_filters, key='ex7_empty_reset')
        if st.session_state.get('ex7_selected') not in identifiers:
            st.session_state['ex7_selected'] = None
        map_column, details_column = st.columns([3.3, 1.25], gap='medium')
        with details_column:
            with st.container(border=True):
                st.markdown('<div class="ex7-panel-title">Map layers and key</div>', unsafe_allow_html=True)
                show_points = st.checkbox('Planting projects', value=True, key='ex7_points')
                st.caption('Point colours show planting groups. The full point key is beneath the map.')
                ready = available_layers()
                overlays = []
                for name, specification in LAYERS.items():
                    filename, colour = specification
                    enabled = name in ready
                    checked = st.checkbox(name, key='ex7_layer_' + name, disabled=not enabled)
                    if checked and enabled:
                        overlays.append(name)
                    description = {'Existing woodland': 'NFI England 2024 woodland polygons', 'Priority habitats': 'Priority Habitats Inventory polygons; not Nature Recovery opportunity areas', 'LSOA boundaries': 'Statistical-area outlines; no deprivation shading'}.get(name, 'Catchment boundary outlines')
                    if not enabled:
                        description = 'Display file unavailable: run the context-layer preparation script.'
                    st.markdown(_ex41_layer_key(name, colour, description), unsafe_allow_html=True)
                st.caption('Layers provide context. They do not show planting footprints or public access.')
        signature = hashlib.sha256(json.dumps([identifiers, mode, choice, basemap, overlays, show_points, st.session_state.get('ex7_view_revision', 0)]).encode()).hexdigest()[:12]
        if st.session_state.get('ex7_signature') != signature:
            centre, zoom = default_view(filtered)
            if choice and mode == 'Places':
                centre = PLACES[choice]
                zoom = 12
            elif choice:
                project = filtered.loc[filtered.planting_number.eq(choice)].iloc[0]
                centre = [float(project.latitude), float(project.longitude)]
                zoom = 13
                st.session_state['ex7_selected'] = choice
            st.session_state['ex7_centre'] = centre
            st.session_state['ex7_zoom'] = zoom
            st.session_state['ex7_signature'] = signature
        with map_column:
            visible_projects = filtered if show_points else filtered.iloc[:0]
            map_object = build_map(visible_projects, overlays, basemap, None, [50.35, -4.85], 9)
            response = st_folium(map_object, height=700, use_container_width=True, key='ex42_map_' + signature, center={'lat': st.session_state['ex7_centre'][0], 'lng': st.session_state['ex7_centre'][1]}, zoom=int(st.session_state['ex7_zoom']), returned_objects=['last_object_clicked', 'last_object_clicked_tooltip', 'last_object_clicked_count'], return_on_hover=False) or {}
            bounds = response.get('bounds')
            if bounds and bounds.get('_southWest') and bounds.get('_northEast'):
                southwest = bounds['_southWest']
                northeast = bounds['_northEast']
                numeric_bounds = all((isinstance(point.get(coordinate), Number) for point in (southwest, northeast) for coordinate in ('lat', 'lng')))
                if numeric_bounds:
                    st.session_state['ex7_centre'] = [(southwest['lat'] + northeast['lat']) / 2, (southwest['lng'] + northeast['lng']) / 2]
            if response.get('zoom') is not None:
                st.session_state['ex7_zoom'] = response['zoom']
            clicked = _ex40_clicked_project(response, filtered)
            if clicked in identifiers and clicked != st.session_state.get('ex7_selected'):
                st.session_state['ex7_selected'] = clicked
            present = {point_group(values) for values in filtered.planting_types} if show_points else set()
            legend = ''.join((f'<span><i class="ex7-dot" style="background:{colour}"></i>{escape(group)}</span>' for group, colour in COLOURS.items() if group in present))
            st.markdown('<div class="ex7-legend">' + legend + '</div>', unsafe_allow_html=True)
            st.caption('The mixed-project colour indicates multiple planting groups. Select a point to see its full planting labels.')
        with details_column:
            with st.container(border=True):
                selected = filtered.loc[filtered.planting_number.eq(st.session_state.get('ex7_selected'))]
                project_card(None if selected.empty else selected.iloc[0])
        st.markdown('**Download these results**')
        st.caption(f'The CSV contains all {len(filtered):,} matching mappable project records, including points outside the current map view. It excludes audited records without usable map locations. Searching a town moves the map and does not change the download selection.')
        export = filtered.copy()
        for field in ('planting_types', 'funding_sources'):
            export[field] = export[field].map(lambda values: ' | '.join(values))
        st.download_button('Download matching mapped records', export.to_csv(index=False).encode('utf-8'), 'forest_for_cornwall_matching_mapped_projects.csv', 'text/csv', key='ex7_download')
        excluded = max(0, len(all_projects) - len(data))
        st.caption(f'Map coverage: {len(data):,} mappable projects; {excluded:,} audited records outside the usable map dataset. Points are recorded locations, not planting boundaries. Nearby planting does not establish public access or measured benefit.')
        if invalid_coordinates:
            st.warning(f'{invalid_coordinates} prepared map records have unusable coordinates and were omitted. Check the preparation outputs.')
EXTRA_STYLE = '\n<style>\n.ex7-guide-heading {\n    font-size: 21px !important;\n    line-height: 1.3;\n    font-weight: 600;\n    margin: 0 0 7px;\n    letter-spacing: -.03em;\n}\n\n.ex8-short {\n    font-size: 12px;\n    color: #6c7865;\n    line-height: 1.7;\n    margin: 0 0 20px;\n}\n\n.ex8-result {\n    font-size: 13px;\n    color: #264b38;\n    padding: 12px 0 10px;\n}\n\n.ex8-result strong {\n    font-weight: 600;\n}\n\n.ex8-key {\n    display: flex;\n    align-items: flex-start;\n    gap: 8px;\n    font-size: 10px;\n    color: #74806c;\n    line-height: 1.6;\n    margin: 0 0 11px 25px;\n}\n\n.ex8-swatch {\n    width: 14px;\n    height: 10px;\n    flex-shrink: 0;\n    border: 1px solid currentColor;\n    background: currentColor;\n    opacity: .65;\n    margin-top: 3px;\n}\n\n.st-key-explore_v7 button {\n    min-height: 39px !important;\n    height: auto !important;\n    white-space: normal !important;\n}\n\n.st-key-explore_v7 button p {\n    font-family: Arial, Helvetica, sans-serif !important;\n    font-size: 12px !important;\n    line-height: 1.35 !important;\n}\n\n.st-key-explore_v7 [data-testid="stWidgetLabel"] p {\n    font-size: 12px !important;\n    line-height: 1.5 !important;\n}\n\n.st-key-explore_v7 [data-testid="stCaptionContainer"] p {\n    font-size: 11px !important;\n    line-height: 1.65 !important;\n}\n\n.st-key-explore_v7 [data-testid="stDownloadButton"] {\n    margin-top: 10px;\n}\n</style>\n'
EXPLORE_POLISH_CSS = '\n<style>\n.ex9-guide-title {\n    font-family: Arial, Helvetica, sans-serif !important;\n    font-size: clamp(23px, 2.3vw, 31px) !important;\n    font-weight: 600 !important;\n    letter-spacing: -.045em;\n    line-height: 1.15 !important;\n    color: #153d32 !important;\n    margin: 17px 0 13px !important;\n}\n\n.ex9-guide-bubble {\n    background: #eff0e7;\n    border: 1px solid #dfe4d5;\n    border-radius: 22px;\n    padding: 22px 24px 15px;\n    margin-bottom: 23px;\n}\n\n.ex9-guide-bubble .ex7-step-label {\n    font-size: 11px;\n}\n\n.ex9-guide-bubble .ex7-step p {\n    font-size: 12px !important;\n}\n\n.ex9-guide-bubble .ex7-route {\n    margin-top: 14px;\n    height: 25px;\n}\n\n.ex8-swatch {\n    opacity: 1 !important;\n    border-radius: 2px;\n}\n\n.ex8-key {\n    color: #65715e !important;\n}\n\n.st-key-explore_v7 [data-baseweb="select"] > div {\n    min-height: 42px !important;\n    height: 42px !important;\n    background: #fcfcf8 !important;\n    border: 1px solid #cdd7c5 !important;\n    border-radius: 8px !important;\n    box-shadow: none !important;\n    font-family: Arial, Helvetica, sans-serif !important;\n    font-size: 14px !important;\n    font-weight: 500 !important;\n    color: #244b3b !important;\n}\n\n.st-key-explore_v7 [data-baseweb="select"] > div > div {\n    font-family: Arial, Helvetica, sans-serif !important;\n    font-size: 14px !important;\n    font-weight: 500 !important;\n    color: #244b3b !important;\n}\n\n.st-key-explore_v7 [data-baseweb="select"] input {\n    font-size: 14px !important;\n}\n\n.st-key-explore_v7 [data-testid="stButton"] button,\n.st-key-explore_v7 [data-testid="stPopover"] button,\n.st-key-explore_v7 [data-testid="stDownloadButton"] button {\n    min-height: 42px !important;\n    height: 42px !important;\n    padding: 8px 14px !important;\n    background: #fcfcf8 !important;\n    border: 1px solid #cdd7c5 !important;\n    border-radius: 8px !important;\n    box-shadow: none !important;\n    color: #244b3b !important;\n    font-family: Arial, Helvetica, sans-serif !important;\n    font-size: 14px !important;\n    font-weight: 500 !important;\n}\n\n.st-key-explore_v7 [data-testid="stButton"] button p,\n.st-key-explore_v7 [data-testid="stPopover"] button p,\n.st-key-explore_v7 [data-testid="stDownloadButton"] button p {\n    font-family: Arial, Helvetica, sans-serif !important;\n    font-size: 14px !important;\n    font-weight: 500 !important;\n    line-height: 20px !important;\n    margin: 0 !important;\n}\n\n.st-key-explore_v7 button:focus-visible {\n    outline: 2px solid #387f78 !important;\n    outline-offset: 2px;\n}\n\n@media (max-width: 600px) {\n    .ex9-guide-bubble {\n        padding: 19px;\n        border-radius: 17px;\n    }\n\n    .st-key-explore_v7 [data-testid="stButton"] button,\n    .st-key-explore_v7 [data-testid="stPopover"] button,\n    .st-key-explore_v7 [data-testid="stDownloadButton"] button {\n        height: auto !important;\n    }\n}\n</style>\n'
STYLE += EXPLORE_POLISH_CSS

def _ex40_clicked_project(response, projects):
    from html import unescape
    import math
    import re
    if projects.empty:
        return None
    identifiers = projects['planting_number'].astype(str)
    tooltip = response.get('last_object_clicked_tooltip')
    token = unescape(re.sub('<[^>]*>', '', tooltip)).strip() if isinstance(tooltip, str) else None
    if token in set(identifiers):
        return token
    clicked = response.get('last_object_clicked')
    if not isinstance(clicked, dict):
        return None
    try:
        latitude = float(clicked['lat'])
        longitude = float(clicked['lng'])
    except (KeyError, TypeError, ValueError):
        return None
    if not (math.isfinite(latitude) and math.isfinite(longitude)):
        return None
    same_location = pd.to_numeric(projects['latitude'], errors='coerce').sub(latitude).abs().le(1e-07) & pd.to_numeric(projects['longitude'], errors='coerce').sub(longitude).abs().le(1e-07)
    candidates = identifiers.loc[same_location].tolist()
    return candidates[0] if len(candidates) == 1 else None

def _ex41_layer_key(name, colour, description):
    if name in ('Existing woodland', 'Priority habitats'):
        swatch = f'background:{colour};border:1px solid {colour};height:11px;opacity:.75;'
    else:
        pattern = 'solid' if name == 'Management catchments' else 'dashed' if name == 'Operational catchments' else 'dotted'
        swatch = f'background:transparent;border:0;border-top:3px {pattern} {colour};height:0;opacity:1;'
    return '<div class="ex8-key"><span class="ex8-swatch" style="' + swatch + '"></span>' + escape(description) + '</div>'
