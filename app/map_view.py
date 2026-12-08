# This file holds code for displaying project information on a map.
# It takes location data and turns it into a view people can use
# to see where projects are.

import folium
from folium.plugins import MarkerCluster

from data import load_layer


LAYERS = {
    "Management catchments": ("management_catchments.geojson", "#228aa0"),
    "Operational catchments": ("operational_catchments.geojson", "#d69a3c"),
    "River waterbody catchments": ("river_waterbody_catchments.geojson", "#5d9cc5"),
    "LSOA deprivation": ("cornwall_lsoa_context.geojson", "#926d81"),
}


def project_colour(types):
    labels = " ".join(types).lower() if isinstance(types, list) else ""

    for term, colour in [
        ("woodland", "#246f51"),
        ("hedgerow", "#248caf"),
        ("agroforestry", "#e2993c"),
        ("orchard", "#b28459"),
    ]:
        if term in labels:
            return colour

    return "#8a7593"


def make_map(projects, overlay="None", selected=None, colour_by="type", cluster=True):
    map_obj = folium.Map(
        location=[50.35, -4.85],
        zoom_start=9,
        tiles="OpenStreetMap",
        zoom_control="topright",
        control_scale=True,
        prefer_canvas=True,
    )

    if overlay in LAYERS:
        filename, colour = LAYERS[overlay]
        layer = load_layer(filename)

        if overlay == "LSOA deprivation":
            palette = [
                "#ba6b58", "#d28d69", "#dfb893", "#eadcc0",
                "#b4cdb1", "#77a997", "#4c836c",
            ]

            def style(feature):
                decile = feature["properties"].get("imd_decile")
                index = (
                    min(6, max(0, int((decile - 1) * 7 / 10)))
                    if decile is not None else 3
                )
                return {
                    "color": "#697c70",
                    "weight": 0.5,
                    "fillColor": palette[index],
                    "fillOpacity": 0.5,
                }

            folium.GeoJson(
                layer,
                name=overlay,
                style_function=style,
                tooltip=folium.GeoJsonTooltip(
                    fields=["lsoa_name", "imd_decile", "project_count"],
                    aliases=["LSOA", "IMD decile", "Projects"],
                ),
            ).add_to(map_obj)
        else:
            folium.GeoJson(
                layer,
                name=overlay,
                style_function=lambda _, c=colour: {
                    "color": c,
                    "weight": 2,
                    "fillColor": c,
                    "fillOpacity": 0.08,
                },
                tooltip=folium.GeoJsonTooltip(
                    fields=["catchment_name"],
                    aliases=["Catchment"],
                ),
            ).add_to(map_obj)

    points_layer = (
        MarkerCluster(name="Planting projects")
        if cluster else folium.FeatureGroup(name="Planting projects")
    ).add_to(map_obj)

    for row in projects.itertuples(index=False):
        if colour_by == "habitat":
            colour = (
                "#257a51"
                if row.priority_habitat_status == "Inside mapped priority habitat"
                else "#d69a3c"
            )
        else:
            colour = project_colour(row.planting_types)

        active = row.planting_number == selected

        folium.CircleMarker(
            location=[row.latitude, row.longitude],
            radius=9 if active else 4.5,
            color="#103e32" if active else "white",
            weight=2 if active else 0.8,
            fill=True,
            fill_color=colour,
            fill_opacity=0.96,
            tooltip=str(row.planting_number),
        ).add_to(points_layer)

    folium.LayerControl(collapsed=True).add_to(map_obj)
    return map_obj