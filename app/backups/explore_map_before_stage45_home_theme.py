"""
Forest for Cornwall Explorer — Explore map.

Display recorded planting projects over satellite imagery or a
street map. Prepared boundary layers provide geographic context.

Project points are recorded locations, not planting footprints.
"""
import streamlit as st
from pathlib import Path
import json
import math
import folium
from branca.element import MacroElement, Template
LAYER_DIR = Path(__file__).resolve().parents[1] / 'data' / 'processed' / 'app' / 'layers'
LAYERS = {'Existing woodland': ('existing_nfi_woodland.geojson', '#8A4B2A'), 'Priority habitats': ('priority_habitats.geojson', '#B51B78'), 'Management catchments': ('management_catchments.geojson', '#16315E'), 'Operational catchments': ('operational_catchments.geojson', '#7A2034'), 'River waterbody catchments': ('river_waterbody_catchments.geojson', '#00B8D4'), 'LSOA boundaries': ('cornwall_lsoa_context.geojson', '#252525')}
COLOURS = {'Woodland': '#D94A38', 'Hedgerow': '#2C8CDA', 'Agroforestry / parkland': '#F28C28', 'Orchard': '#E5BA22', 'Shelterbelt': '#8C5BD6', 'Other / not recorded': '#7B8492', 'Multiple planting groups': '#EC6A9E'}

def planting_group(label):
    """Group labels for filtering without changing the source data."""
    name = str(label).casefold()
    if 'hedge' in name:
        return 'Hedgerow'
    if 'orchard' in name:
        return 'Orchard'
    if 'shelterbelt' in name:
        return 'Shelterbelt'
    if any((term in name for term in ('agroforest', 'wood pasture', 'parkland', 'in-field'))):
        return 'Agroforestry / parkland'
    if any((term in name for term in ('woodland', 'copse', 'spinney', 'arboretum', 'miyawaki', 'coppice'))):
        return 'Woodland'
    return 'Other / not recorded'

def point_group(labels):
    groups = {planting_group(label) for label in labels}
    if len(groups) > 1:
        return 'Multiple planting groups'
    return next(iter(groups), 'Other / not recorded')

def available_layers():
    """Only offer layers that have already been prepared."""
    return {name: specification for name, specification in LAYERS.items() if (LAYER_DIR / specification[0]).is_file()}

def build_map(projects, overlays, basemap, selected, centre, zoom):
    m = folium.Map(location=centre, zoom_start=zoom, tiles=None, zoom_control=False, control_scale=True, prefer_canvas=True, scroll_wheel_zoom=False, double_click_zoom=False, inertia=False, zoom_animation=False, zoom_snap=1, zoom_delta=1, minZoom=8, maxZoom=18, max_bounds=True, min_lat=49.6, max_lat=51.35, min_lon=-6.5, max_lon=-3.6, max_bounds_viscosity=1.0)
    if basemap == 'Satellite':
        folium.TileLayer(tiles='https://services.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}', attr='Tiles &copy; Esri — Source: Esri, Vantor, Earthstar Geographics, and the GIS User Community', name='World Imagery', max_zoom=19).add_to(m)
        folium.TileLayer(tiles='https://services.arcgisonline.com/ArcGIS/rest/services/Reference/World_Boundaries_and_Places/MapServer/tile/{z}/{y}/{x}', attr='Labels &copy; Esri and contributors', name='Place labels', overlay=True, control=False, max_zoom=19, max_native_zoom=15).add_to(m)
    else:
        folium.TileLayer('OpenStreetMap', name='Street map').add_to(m)
    for name in overlays:
        filename, colour = LAYERS[name]
        layer = _ex42_read_layer(str(LAYER_DIR / filename), (LAYER_DIR / filename).stat().st_mtime_ns)
        filled = name in ('Existing woodland', 'Priority habitats')
        if not filled:
            folium.GeoJson(layer, name=name + ' outline', control=False, style_function=lambda feature: {'color': '#ffffff', 'weight': 4.8, 'opacity': 0.9, 'fillOpacity': 0}, interactive=False).add_to(m)
        folium.GeoJson(layer, name=name, style_function=lambda feature, c=colour, fill=filled, n=name: {'color': c, 'weight': 0.7 if fill else 2.5, 'opacity': 1, 'fillColor': c, 'fillOpacity': 0.32 if fill else 0, 'dashArray': LAYER_DASHES.get(n, '')}, highlight_function=lambda feature: {'weight': 3.5, 'fillOpacity': 0.18}, interactive=False).add_to(m)
    for row in projects.itertuples(index=False):
        active = str(row.planting_number) == selected
        location = [float(row.latitude), float(row.longitude)]
        radius = 8 if active else 5
        _ex40_project_marker(location, tooltip=str(row.planting_number), colour=COLOURS[point_group(row.planting_types)], radius=radius).add_to(m)
    controls = MacroElement()
    controls._template = Template("\n        {% macro script(this, kwargs) %}\n        L.control.zoom({\n            position: 'topright'\n        }).addTo({{this._parent.get_name()}});\n        {% endmacro %}\n        ")
    controls.add_to(m)
    m.get_root().header.add_child(folium.Element('\n            <style>\n            .leaflet-container {\n                font-family: Arial, Helvetica, sans-serif;\n                background: #cadbd8;\n            }\n\n            .leaflet-control-zoom {\n                border: 0 !important;\n                box-shadow: 0 2px 12px #153d3230 !important;\n            }\n\n            .leaflet-control-zoom a {\n                color: #153d32 !important;\n            }\n\n            .leaflet-tooltip {\n                border: 0;\n                border-radius: 5px;\n                padding: 6px 10px;\n            }\n            </style>\n            '))
    return m
LAYER_DASHES = {'Management catchments': '', 'Operational catchments': '10 5', 'River waterbody catchments': '3 5', 'LSOA boundaries': '1 4'}

@st.cache_data(show_spinner=False, max_entries=8)
def _ex42_read_layer(path_string, modified_ns):
    return json.loads(Path(path_string).read_text(encoding='utf-8'))

def _ex40_project_marker(location, tooltip, colour, radius=5):
    return folium.CircleMarker(location=location, radius=max(5.5, float(radius)), color='#ffffff', weight=2, fill=True, fill_color=colour, fill_opacity=1, tooltip=str(tooltip), bubbling_mouse_events=False)

def default_view(projects):
    return ([50.42, -4.94], 9)
