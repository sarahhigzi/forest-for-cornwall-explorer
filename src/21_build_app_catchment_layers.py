# This script prepares the catchment boundaries for the app.
# It turns the source boundaries into map layers the dashboard
# can display alongside the planting locations.

from __future__ import annotations

import json
from pathlib import Path

import geopandas as gpd
import pandas as pd
import pyogrio
from pyproj import CRS, Transformer
from shapely.geometry import mapping


pd.options.future.infer_string = False

ROOT = Path(__file__).resolve().parents[1]
PROJECTS_FILE = ROOT / "data/processed/app/projects_for_app.csv"
OUTPUT = ROOT / "data/processed/app/layers"
REPORT_OUTPUT = ROOT / "outputs/app_data"

MAP_CRS = "EPSG:4326"
WORK_CRS = "EPSG:27700"
BBOX_BUFFER_M = 5000

SOURCES = {
    "management_catchments": {
        "path": (
            ROOT
            / "data/raw/catchments/management"
            / "Water_Framework_Directive_WFD_Surface_Water_Management_Catchments_Cycle_3.gpkg"
        ),
        "layer": "WFD_Surface_Water_Management_Catchments_Cycle_3",
        "id_field": "mancat_id",
        "name_field": "management_catchment",
        "simplify_m": 50,
    },
    "operational_catchments": {
        "path": (
            ROOT
            / "data/raw/catchments/operational"
            / "Water_Framework_Directive_WFD_Surface_Water_Operational_Catchments_Cycle_3.gpkg"
        ),
        "layer": "WFD_Surface_Water_Operational_Catchments_Cycle_3",
        "id_field": "opcat_id",
        "name_field": "operational_catchment",
        "simplify_m": 40,
    },
    "river_waterbody_catchments": {
        "path": (
            ROOT
            / "data/raw/catchments/river_waterbody"
            / "Water_Framework_Directive_WFD_River_Water_Body_Catchments_Cycle_3_Classification_2022_Full_Resolution.gpkg"
        ),
        "layer": (
            "WFD_River_Water_Body_Catchments_Cycle_3_Classification_2022"
        ),
        "id_field": "water_body_id",
        "name_field": "water_body_name",
        "simplify_m": 35,
    },
}


def clean_label(value: object, fallback: str) -> str:
    if pd.isna(value):
        return fallback
    text = str(value).strip()
    return text if text else fallback


def project_bounds_in_metres() -> tuple[float, float, float, float]:
    if not PROJECTS_FILE.is_file():
        raise FileNotFoundError(
            f"Missing Stage 20 file: {PROJECTS_FILE}"
        )

    projects = pd.read_csv(PROJECTS_FILE, low_memory=False)
    required = {"longitude", "latitude"}
    if not required.issubset(projects.columns):
        raise ValueError(
            f"Stage 20 file needs columns: {sorted(required)}"
        )

    longitude = pd.to_numeric(projects["longitude"], errors="coerce")
    latitude = pd.to_numeric(projects["latitude"], errors="coerce")
    if longitude.isna().any() or latitude.isna().any():
        raise ValueError("Some Stage 20 map coordinates are invalid.")

    points = gpd.GeoSeries(
        gpd.points_from_xy(longitude, latitude),
        crs=MAP_CRS,
    ).to_crs(WORK_CRS)

    west, south, east, north = points.total_bounds
    return (
        west - BBOX_BUFFER_M,
        south - BBOX_BUFFER_M,
        east + BBOX_BUFFER_M,
        north + BBOX_BUFFER_M,
    )


def bbox_for_source(
    work_bbox: tuple[float, float, float, float],
    source_crs: CRS,
) -> tuple[float, float, float, float]:
    if source_crs == CRS.from_user_input(WORK_CRS):
        return work_bbox

    transformer = Transformer.from_crs(
        WORK_CRS, source_crs, always_xy=True
    )
    return transformer.transform_bounds(
        *work_bbox, densify_pts=21
    )


def export_layer(
    key: str,
    config: dict,
    work_bbox: tuple[float, float, float, float],
) -> dict:
    source_path = config["path"]
    if not source_path.is_file():
        raise FileNotFoundError(f"Missing catchment file: {source_path}")

    info = pyogrio.read_info(
        source_path, layer=config["layer"]
    )
    required = {config["id_field"], config["name_field"]}
    missing = required - set(info["fields"])
    if missing:
        raise ValueError(
            f"{key} is missing source fields: {sorted(missing)}"
        )
    if not info.get("crs"):
        raise ValueError(f"{key} source layer has no CRS.")

    source_bbox = bbox_for_source(
        work_bbox,
        CRS.from_user_input(info["crs"]),
    )
    polygons = gpd.read_file(
        source_path,
        layer=config["layer"],
        bbox=source_bbox,
        engine="pyogrio",
    )

    if polygons.empty or polygons.crs is None:
        raise ValueError(f"No usable {key} polygons were loaded.")

    polygons = polygons[
        polygons.geometry.notna() & ~polygons.geometry.is_empty
    ].copy()
    if polygons.empty:
        raise ValueError(f"All loaded {key} geometries are empty.")

    polygons = polygons.to_crs(WORK_CRS).reset_index(drop=True)
    original_count = len(polygons)

    # Simplify in a metre-based CRS, then convert to longitude/latitude
    # for GeoJSON. These geometries must not be used for analysis.
    polygons["geometry"] = polygons.geometry.simplify(
        config["simplify_m"],
        preserve_topology=True,
    )
    polygons = polygons[
        polygons.geometry.notna() & ~polygons.geometry.is_empty
    ].copy()

    if len(polygons) != original_count:
        raise RuntimeError(
            f"{key}: simplification removed a polygon. "
            "Do not export an incomplete map layer."
        )

    polygons = polygons.to_crs(MAP_CRS)
    features = []

    for position, row in polygons.iterrows():
        source_id = clean_label(
            row[config["id_field"]],
            f"Missing source ID, feature {position}",
        )
        source_name = clean_label(
            row[config["name_field"]],
            f"Name not supplied (ID: {source_id})",
        )

        features.append(
            {
                "type": "Feature",
                "id": f"{key}:{position}",
                "geometry": mapping(row.geometry),
                "properties": {
                    "catchment_level": key,
                    "catchment_id": source_id,
                    "catchment_name": source_name,
                },
            }
        )

    destination = OUTPUT / f"{key}.geojson"
    destination.write_text(
        json.dumps(
            {"type": "FeatureCollection", "features": features},
            ensure_ascii=False,
            allow_nan=False,
        ),
        encoding="utf-8",
    )

    return {
        "file": str(destination.relative_to(ROOT)),
        "features": len(features),
        "simplification_metres": config["simplify_m"],
        "display_only": True,
    }


def main() -> None:
    OUTPUT.mkdir(parents=True, exist_ok=True)
    REPORT_OUTPUT.mkdir(parents=True, exist_ok=True)

    work_bbox = project_bounds_in_metres()
    layers = {
        key: export_layer(key, config, work_bbox)
        for key, config in SOURCES.items()
    }

    report = {
        "stage": 21,
        "project_area_bbox_buffer_m": BBOX_BUFFER_M,
        "layers": layers,
        "interpretation": (
            "These GeoJSON polygons are simplified geographic map "
            "layers. Use the original GeoPackages for spatial analysis."
        ),
    }

    report_path = (
        REPORT_OUTPUT / "app_catchment_layers_report.json"
    )
    report_path.write_text(
        json.dumps(report, indent=2),
        encoding="utf-8",
    )

    print(json.dumps(report, indent=2))
    print(f"Saved: {report_path}")


if __name__ == "__main__":
    main()