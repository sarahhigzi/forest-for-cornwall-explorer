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


LAYER_DIR = (
    Path(__file__).resolve().parents[1]
    / "data"
    / "processed"
    / "app"
    / "layers"
)

LAYERS = {
    "Management catchments": (
        "management_catchments.geojson",
        "#75b6b0",
    ),
    "Operational catchments": (
        "operational_catchments.geojson",
        "#d3b56b",
    ),
    "River waterbody catchments": (
        "river_waterbody_catchments.geojson",
        "#80b5d3",
    ),
    "LSOA boundaries": (
        "cornwall_lsoa_context.geojson",
        "#c4c7af",
    ),
}

COLOURS = {
    "Woodland": "#6f9a62",
    "Hedgerow": "#2baca3",
    "Agroforestry / parkland": "#c78c46",
    "Orchard": "#c9b768",
    "Shelterbelt": "#759cab",
    "Other / not recorded": "#a19ca6",
    "Multiple planting groups": "#d6d8c2",
}


def planting_group(label):
    """Group labels for filtering without changing the source data."""
    name = str(label).casefold()

    if "hedge" in name:
        return "Hedgerow"

    if "orchard" in name:
        return "Orchard"

    if "shelterbelt" in name:
        return "Shelterbelt"

    if any(
        term in name
        for term in (
            "agroforest",
            "wood pasture",
            "parkland",
            "in-field",
        )
    ):
        return "Agroforestry / parkland"

    if any(
        term in name
        for term in (
            "woodland",
            "copse",
            "spinney",
            "arboretum",
            "miyawaki",
            "coppice",
        )
    ):
        return "Woodland"

    return "Other / not recorded"


def point_group(labels):
    groups = {planting_group(label) for label in labels}

    if len(groups) > 1:
        return "Multiple planting groups"

    return next(iter(groups), "Other / not recorded")


def available_layers():
    """Only offer layers that have already been prepared."""
    return {
        name: specification
        for name, specification in LAYERS.items()
        if (LAYER_DIR / specification[0]).is_file()
    }


def default_view(projects):
    """Choose a starting view around the filtered project locations."""
    if projects.empty:
        return [50.35, -4.85], 9

    south = float(projects.latitude.min())
    north = float(projects.latitude.max())
    west = float(projects.longitude.min())
    east = float(projects.longitude.max())

    centre = [
        (south + north) / 2,
        (west + east) / 2,
    ]

    span = max(
        north - south,
        (east - west) * 0.65,
        0.01,
    )

    zoom = max(
        6,
        min(12, int(math.log2(420 / span))),
    )

    return centre, zoom


def build_map(
    projects,
    overlays,
    basemap,
    selected,
    centre,
    zoom,
):
    map_object = folium.Map(
        location=centre,
        zoom_start=zoom,
        tiles=None,
        zoom_control=False,
        control_scale=True,
        prefer_canvas=True,
    )

    if basemap == "Satellite":
        folium.TileLayer(
            tiles=(
                "https://services.arcgisonline.com/ArcGIS/rest/services/"
                "World_Imagery/MapServer/tile/{z}/{y}/{x}"
            ),
            attr=(
                "Tiles &copy; Esri — Source: Esri, Vantor, "
                "Earthstar Geographics, and the GIS User Community"
            ),
            name="World Imagery",
            max_zoom=19,
        ).add_to(map_object)

        folium.TileLayer(
            tiles=(
                "https://services.arcgisonline.com/ArcGIS/rest/services/"
                "Reference/World_Boundaries_and_Places/"
                "MapServer/tile/{z}/{y}/{x}"
            ),
            attr="Labels &copy; Esri and contributors",
            name="Place labels",
            overlay=True,
            control=False,
            max_zoom=19,
            max_native_zoom=15,
        ).add_to(map_object)

    else:
        folium.TileLayer(
            "OpenStreetMap",
            name="Street map",
        ).add_to(map_object)

    for name in overlays:
        filename, colour = LAYERS[name]

        layer = json.loads(
            (LAYER_DIR / filename).read_text(encoding="utf-8")
        )

        folium.GeoJson(
            layer,
            name=name,
            style_function=lambda feature, c=colour: {
                "color": c,
                "weight": 1.4,
                "fillColor": c,
                "fillOpacity": 0.05,
            },
            highlight_function=lambda feature: {
                "weight": 2.5,
                "fillOpacity": 0.13,
            },
        ).add_to(map_object)

    for row in projects.itertuples(index=False):
        active = str(row.planting_number) == selected

        folium.CircleMarker(
            location=[
                float(row.latitude),
                float(row.longitude),
            ],
            radius=8 if active else 4.5,
            color="#ffffff",
            weight=2 if active else 1,
            fill=True,
            fill_color=COLOURS[point_group(row.planting_types)],
            fill_opacity=1 if active else 0.93,
            tooltip=str(row.planting_number),
        ).add_to(map_object)

    # Add the Leaflet zoom control directly.
    # This avoids the earlier folium.map.ZoomControl error.
    controls = MacroElement()

    controls._template = Template(
        """
        {% macro script(this, kwargs) %}
        L.control.zoom({
            position: 'topright'
        }).addTo({{this._parent.get_name()}});
        {% endmacro %}
        """
    )

    controls.add_to(map_object)

    map_object.get_root().header.add_child(
        folium.Element(
            """
            <style>
            .leaflet-container {
                font-family: Arial, Helvetica, sans-serif;
                background: #cadbd8;
            }

            .leaflet-control-zoom {
                border: 0 !important;
                box-shadow: 0 2px 12px #153d3230 !important;
            }

            .leaflet-control-zoom a {
                color: #153d32 !important;
            }

            .leaflet-tooltip {
                border: 0;
                border-radius: 5px;
                padding: 6px 10px;
            }
            </style>
            """
        )
    )

    return map_object