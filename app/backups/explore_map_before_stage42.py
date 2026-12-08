"""
Forest for Cornwall Explorer — Explore map.

Display recorded planting projects over satellite imagery or a
street map. Prepared boundary layers provide geographic context.

Project points are recorded locations, not planting footprints.
"""
from pathlib import Path
import json
import math
import folium
from branca.element import MacroElement, Template
LAYER_DIR = Path(__file__).resolve().parents[1] / 'data' / 'processed' / 'app' / 'layers'
LAYERS = {'Existing woodland': ('existing_nfi_woodland.geojson', '#099447'), 'Priority habitats': ('priority_habitats.geojson', '#C42D91'), 'Management catchments': ('management_catchments.geojson', '#0969ED'), 'Operational catchments': ('operational_catchments.geojson', '#E87500'), 'River waterbody catchments': ('river_waterbody_catchments.geojson', '#783CE0'), 'LSOA boundaries': ('cornwall_lsoa_context.geojson', '#263645')}
COLOURS = {'Woodland': '#00A66C', 'Hedgerow': '#00BFE5', 'Agroforestry / parkland': '#F58232', 'Orchard': '#F3CC39', 'Shelterbelt': '#9463E8', 'Other / not recorded': '#647482', 'Multiple planting groups': '#E45B91'}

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

def default_view(projects):
    """Choose a starting view around the filtered project locations."""
    if projects.empty:
        return ([50.35, -4.85], 9)
    south = float(projects.latitude.min())
    north = float(projects.latitude.max())
    west = float(projects.longitude.min())
    east = float(projects.longitude.max())
    centre = [(south + north) / 2, (west + east) / 2]
    span = max(north - south, (east - west) * 0.65, 0.01)
    zoom = max(6, min(12, int(math.log2(420 / span))))
    return (centre, zoom)

def build_map(projects, overlays, basemap, selected, centre, zoom):
    m = folium.Map(location=centre, zoom_start=zoom, tiles=None, zoom_control=False, control_scale=True, prefer_canvas=True)
    if basemap == 'Satellite':
        folium.TileLayer(tiles='https://services.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}', attr='Tiles &copy; Esri — Source: Esri, Vantor, Earthstar Geographics, and the GIS User Community', name='World Imagery', max_zoom=19).add_to(m)
        folium.TileLayer(tiles='https://services.arcgisonline.com/ArcGIS/rest/services/Reference/World_Boundaries_and_Places/MapServer/tile/{z}/{y}/{x}', attr='Labels &copy; Esri and contributors', name='Place labels', overlay=True, control=False, max_zoom=19, max_native_zoom=15).add_to(m)
    else:
        folium.TileLayer('OpenStreetMap', name='Street map').add_to(m)
    for name in overlays:
        filename, colour = LAYERS[name]
        layer = json.loads((LAYER_DIR / filename).read_text(encoding='utf-8'))
        filled = name in ('Existing woodland', 'Priority habitats')
        if not filled:
            folium.GeoJson(layer, name=name + ' outline', control=False, style_function=lambda feature: {'color': '#ffffff', 'weight': 4.8, 'opacity': 0.9, 'fillOpacity': 0}, interactive=False).add_to(m)
        folium.GeoJson(layer, name=name, style_function=lambda feature, c=colour, fill=filled, n=name: {'color': c, 'weight': 0.7 if fill else 2.5, 'opacity': 1, 'fillColor': c, 'fillOpacity': 0.32 if fill else 0, 'dashArray': LAYER_DASHES.get(n, '')}, highlight_function=lambda feature: {'weight': 3.5, 'fillOpacity': 0.18}, interactive=False).add_to(m)
    for row in projects.itertuples(index=False):
        active = str(row.planting_number) == selected
        location = [float(row.latitude), float(row.longitude)]
        radius = 8 if active else 5
        folium.CircleMarker(location, radius=radius + 1.7, color='#ffffff', weight=1.7, fill=True, fill_color='#ffffff', fill_opacity=1, interactive=False).add_to(m)
        _ex40_project_marker(location, tooltip=str(row.planting_number), colour=COLOURS[point_group(row.planting_types)], radius=radius).add_to(m)
    controls = MacroElement()
    controls._template = Template("\n        {% macro script(this, kwargs) %}\n        L.control.zoom({\n            position: 'topright'\n        }).addTo({{this._parent.get_name()}});\n        {% endmacro %}\n        ")
    controls.add_to(m)
    m.get_root().header.add_child(folium.Element('\n            <style>\n            .leaflet-container {\n                font-family: Arial, Helvetica, sans-serif;\n                background: #cadbd8;\n            }\n\n            .leaflet-control-zoom {\n                border: 0 !important;\n                box-shadow: 0 2px 12px #153d3230 !important;\n            }\n\n            .leaflet-control-zoom a {\n                color: #153d32 !important;\n            }\n\n            .leaflet-tooltip {\n                border: 0;\n                border-radius: 5px;\n                padding: 6px 10px;\n            }\n            </style>\n            '))
    return m

def _ex40_project_marker(location, tooltip, colour, radius=5):
    from html import escape
    diameter = int(round(float(radius) * 2)) + 2
    marker_html = f'<div style="width:28px;height:28px;display:flex;align-items:center;justify-content:center;cursor:pointer"><span style="display:block;width:{diameter}px;height:{diameter}px;background:{escape(str(colour), quote=True)};border:2px solid white;border-radius:50%;box-shadow:0 0 0 1px #233b38;box-sizing:border-box"></span></div>'
    return folium.Marker(location=location, tooltip=str(tooltip), title='Project ' + str(tooltip), icon=folium.DivIcon(html=marker_html, icon_size=(28, 28), icon_anchor=(14, 14), class_name='ex40-project-marker'))
LAYER_DASHES = {'Management catchments': '', 'Operational catchments': '10 5', 'River waterbody catchments': '3 5', 'LSOA boundaries': '1 4'}
