# This script builds a map for exploring recorded project
# locations. It brings location data into a visual form so I
# can look around Cornwall and see how the projects are spread out.

from pathlib import Path
from html import escape
import json

import folium
from folium.plugins import MarkerCluster
import geopandas as gpd
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
INPUT = (
    ROOT / "data/processed"
    / "planting_with_woodland_proximity.csv"
)
RAW_CATCHMENTS = ROOT / "data/raw/catchments"
OUTPUT = ROOT / "outputs/maps"

MAP_FILE = OUTPUT / "forest_for_cornwall_explore.html"
REPORT_FILE = OUTPUT / "explore_map_report.json"

CATCHMENT_SOURCES = {
    "management": {
        "path": (
            RAW_CATCHMENTS / "management"
            / "Water_Framework_Directive_WFD_Surface_Water_"
              "Management_Catchments_Cycle_3.gpkg"
        ),
        "layer": (
            "WFD_Surface_Water_Management_Catchments_Cycle_3"
        ),
        "id_field": "mancat_id",
        "name_field": "management_catchment",
        "colour": "#2563eb",
        "label": "Management catchments",
    },
    "operational": {
        "path": (
            RAW_CATCHMENTS / "operational"
            / "Water_Framework_Directive_WFD_Surface_Water_"
              "Operational_Catchments_Cycle_3.gpkg"
        ),
        "layer": (
            "WFD_Surface_Water_Operational_Catchments_Cycle_3"
        ),
        "id_field": "opcat_id",
        "name_field": "operational_catchment",
        "colour": "#059669",
        "label": "Operational catchments",
    },
}

YEAR_COLOURS = [
    "darkred",
    "red",
    "orange",
    "beige",
    "green",
    "darkgreen",
    "blue",
    "cadetblue",
    "purple",
    "darkpurple",
    "pink",
]


def shown(value):
    if pd.isna(value) or str(value).strip() == "":
        return "Not recorded"
    return escape(str(value))


def quantity(value, decimal_places=0):
    if pd.isna(value):
        return "Not recorded"
    return f"{float(value):,.{decimal_places}f}"


def make_popup(row):
    if pd.isna(row["imd_decile"]):
        imd = "No LSOA assignment"
    else:
        imd = (
            f"{int(row['imd_decile'])} "
            "(national decile; 1 = most deprived)"
        )

    details = [
        ("Planting ID", shown(row["Planting Number"])),
        ("Year", shown(row["map_year"])),
        ("Planting type", shown(row["Woodland Type"])),
        ("Funding", shown(row["Funding Support"])),
        ("Trees", quantity(row["Number of Trees"])),
        ("Recorded area (ha)", quantity(row["Gross Area (Ha)"], 2)),
        (
            "Recorded hedgerow (m)",
            quantity(row["Hedgerow Planted (m)"], 1),
        ),
        (
            "Management catchment",
            shown(row["management_name"]),
        ),
        (
            "Operational catchment",
            shown(row["operational_name"]),
        ),
        (
            "River waterbody catchment",
            shown(row["river_waterbody_name"]),
        ),
        ("LSOA", shown(row["LSOA21NM"])),
        ("IMD", imd),
        (
            "Rural/urban",
            shown(row["urban_rural_flag"]),
        ),
        (
            "Nearest mapped NFI woodland (m)",
            quantity(row["nearest_nfi_woodland_m"], 1),
        ),
    ]

    table_rows = "".join(
        "<tr>"
        f"<th style='text-align:left;padding:3px 8px'>{label}</th>"
        f"<td style='padding:3px 8px'>{value}</td>"
        "</tr>"
        for label, value in details
    )

    return (
        "<div style='font-family:Arial,sans-serif;width:390px'>"
        "<strong>Forest for Cornwall project</strong>"
        "<table style='margin-top:6px'>"
        f"{table_rows}</table>"
        "<p style='font-size:11px;margin-bottom:0'>"
        "Marker = recorded project point, not a site boundary. "
        "Woodland distance is straight-line proximity, not "
        "public access or proven habitat connectivity."
        "</p></div>"
    )


def add_catchment_layer(project_map, data, level, source):
    path = source["path"]
    if not path.is_file():
        raise FileNotFoundError(
            f"{level} catchment file not found: {path}"
        )

    polygons = gpd.read_file(
        path,
        layer=source["layer"],
        columns=[
            source["id_field"],
            source["name_field"],
            "geometry",
        ],
    )

    if polygons.crs is None:
        raise ValueError(
            f"{level} catchment polygons have no CRS."
        )

    polygons = polygons.rename(
        columns={
            source["id_field"]: "catchment_id",
            source["name_field"]: "catchment_name",
        }
    )
    polygons["catchment_id"] = (
        polygons["catchment_id"]
        .astype("string")
        .str.replace(r"\.0$", "", regex=True)
    )

    used_ids = set(
        data[f"{level}_id"]
        .dropna()
        .astype("string")
        .str.replace(r"\.0$", "", regex=True)
    )
    polygons = polygons.loc[
        polygons["catchment_id"].isin(used_ids)
        & polygons.geometry.notna()
        & ~polygons.geometry.is_empty
    ].copy()

    if polygons.empty:
        raise ValueError(
            f"No {level} catchment polygons match "
            "the assigned project IDs."
        )

    # Simplification is done in metres before transformation.
    # It reduces HTML size while preserving overall topology.
    polygons = polygons.to_crs("EPSG:27700")
    polygons["geometry"] = polygons.geometry.simplify(
        tolerance=25,
        preserve_topology=True,
    )
    polygons = polygons.to_crs("EPSG:4326")

    polygons["catchment_name"] = (
        polygons["catchment_name"]
        .fillna("Name not supplied")
        .astype(str)
    )

    layer = folium.FeatureGroup(
        name=(
            f"{source['label']} "
            f"({len(polygons)} polygons)"
        ),
        show=False,
    )

    colour = source["colour"]
    folium.GeoJson(
        polygons,
        name=source["label"],
        style_function=lambda feature, colour=colour: {
            "color": colour,
            "weight": 2,
            "fillColor": colour,
            "fillOpacity": 0.10,
        },
        highlight_function=lambda feature: {
            "weight": 4,
            "fillOpacity": 0.20,
        },
        tooltip=folium.GeoJsonTooltip(
            fields=["catchment_name", "catchment_id"],
            aliases=["Catchment", "ID"],
            sticky=True,
        ),
    ).add_to(layer)

    layer.add_to(project_map)
    return int(len(polygons))


def main():
    if not INPUT.is_file():
        raise FileNotFoundError(
            f"Run Stage 6 first: {INPUT}"
        )

    data = pd.read_csv(
        INPUT,
        dtype={"Planting Number": str},
    )

    required = [
        "Planting Number",
        "Latitude",
        "Longitude",
        "Planting Year",
        "Woodland Type",
        "Funding Support",
        "Number of Trees",
        "Gross Area (Ha)",
        "Hedgerow Planted (m)",
        "management_id",
        "management_name",
        "operational_id",
        "operational_name",
        "river_waterbody_name",
        "LSOA21NM",
        "imd_decile",
        "urban_rural_flag",
        "nearest_nfi_woodland_m",
    ]
    missing = set(required) - set(data.columns)
    if missing:
        raise ValueError(
            f"Map input is missing: {sorted(missing)}"
        )

    if data["Planting Number"].duplicated().any():
        raise ValueError("Duplicate planting IDs found.")
    if data[["Latitude", "Longitude"]].isna().any().any():
        raise ValueError(
            "Map input contains missing coordinates."
        )

    data["Planting Year"] = pd.to_numeric(
        data["Planting Year"],
        errors="coerce",
    )
    data["map_year"] = data["Planting Year"].map(
        lambda year: (
            str(int(year))
            if pd.notna(year)
            else "Year not recorded"
        )
    )

    years = sorted(
        year
        for year in data["map_year"].unique()
        if year != "Year not recorded"
    )
    if data["map_year"].eq("Year not recorded").any():
        years.append("Year not recorded")

    colours = {
        year: YEAR_COLOURS[index % len(YEAR_COLOURS)]
        for index, year in enumerate(
            y for y in years if y != "Year not recorded"
        )
    }
    colours["Year not recorded"] = "gray"

    project_map = folium.Map(
        location=[
            float(data["Latitude"].median()),
            float(data["Longitude"].median()),
        ],
        zoom_start=9,
        tiles="OpenStreetMap",
        control_scale=True,
    )

    polygon_counts = {}
    for level, source in CATCHMENT_SOURCES.items():
        polygon_counts[level] = add_catchment_layer(
            project_map,
            data,
            level,
            source,
        )

    year_counts = {}
    for year in years:
        subset = data.loc[data["map_year"].eq(year)]
        year_counts[year] = int(len(subset))

        layer = folium.FeatureGroup(
            name=f"{year}: {len(subset)} projects",
            show=True,
        )
        cluster = MarkerCluster().add_to(layer)

        for _, row in subset.iterrows():
            folium.Marker(
                location=[
                    float(row["Latitude"]),
                    float(row["Longitude"]),
                ],
                tooltip=(
                    f"{row['Planting Number']} | {year}"
                ),
                popup=folium.Popup(
                    make_popup(row),
                    max_width=440,
                ),
                icon=folium.Icon(
                    color=colours[year],
                    icon="tree",
                    prefix="fa",
                ),
            ).add_to(cluster)

        layer.add_to(project_map)

    project_map.fit_bounds(
        [
            [
                float(data["Latitude"].min()),
                float(data["Longitude"].min()),
            ],
            [
                float(data["Latitude"].max()),
                float(data["Longitude"].max()),
            ],
        ]
    )
    folium.LayerControl(
        collapsed=False
    ).add_to(project_map)

    if sum(year_counts.values()) != len(data):
        raise AssertionError(
            "Year layers do not cover all project points."
        )

    OUTPUT.mkdir(parents=True, exist_ok=True)
    project_map.save(MAP_FILE)

    report = {
        "project_points_mapped": int(len(data)),
        "projects_by_year": year_counts,
        "catchment_polygons_displayed": polygon_counts,
        "map_file": str(MAP_FILE.relative_to(ROOT)),
        "method": (
            "Planting locations are points. Catchments are "
            "geographic vector polygons transformed to WGS84 "
            "for Leaflet and simplified by 25 metres for display. "
            "They pan and zoom with the map. Polygon boundaries "
            "are for visual context, not precise site measurement."
        ),
    }
    REPORT_FILE.write_text(
        json.dumps(report, indent=2) + "\n",
        encoding="utf-8",
    )

    print(json.dumps(report, indent=2))
    print(f"Open the map: {MAP_FILE}")


if __name__ == "__main__":
    main()