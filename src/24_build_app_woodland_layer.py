# This script prepares the woodland layer for the dashboard.
# It gives the app a way to show where existing woodland sits
# in relation to the planting locations.

import json
from pathlib import Path

import geopandas as gpd
from shapely.geometry import box


ROOT = Path(__file__).resolve().parents[1]

SOURCE = (
    ROOT
    / "data/raw/woodland/nfi/National_Forest_Inventory_England_2024"
    / "National_Forest_Inventory_England_2024.shp"
)
PROJECTS = ROOT / "data/processed/app/projects_for_map.geojson"
DEST = ROOT / "data/processed/app/layers/existing_nfi_woodland.geojson"
REPORT = ROOT / "outputs/app_data/app_woodland_layer_report.json"


def main():
    if not SOURCE.is_file():
        raise FileNotFoundError(f"NFI shapefile missing: {SOURCE}")

    if not PROJECTS.is_file():
        raise FileNotFoundError(f"Run Stage 20 first: {PROJECTS}")

    points = gpd.read_file(PROJECTS)[["geometry"]].to_crs(27700)
    if points.empty:
        raise ValueError("No project points in the Stage 20 map file")

    west, south, east, north = points.total_bounds

    region = gpd.GeoSeries(
        [box(west - 10000, south - 10000, east + 10000, north + 10000)],
        crs=27700,
    )

    source_crs = gpd.read_file(SOURCE, rows=1).crs
    if source_crs is None:
        raise ValueError("The NFI shapefile has no coordinate system")

    search_bounds = tuple(region.to_crs(source_crs).total_bounds)

    woodland = gpd.read_file(
        SOURCE,
        bbox=search_bounds,
    )[["geometry"]]

    if woodland.empty:
        raise ValueError("No NFI woodland intersects the project search area")

    woodland = woodland.to_crs(27700)
    woodland = woodland[
        woodland.geometry.notna() & ~woodland.geometry.is_empty
    ].copy()

    woodland["geometry"] = woodland.geometry.simplify(
        40,
        preserve_topology=True,
    )
    woodland = woodland[
        ~woodland.geometry.is_empty
    ].to_crs(4326)

    woodland["source"] = "NFI England 2024 — simplified display layer"

    DEST.parent.mkdir(parents=True, exist_ok=True)
    REPORT.parent.mkdir(parents=True, exist_ok=True)

    woodland.to_file(DEST, driver="GeoJSON")

    report = {
        "stage": 24,
        "source": str(SOURCE.relative_to(ROOT)),
        "output": str(DEST.relative_to(ROOT)),
        "features": len(woodland),
        "simplification_metres": 40,
        "project_bbox_buffer_metres": 10000,
        "display_only": True,
        "interpretation": (
            "Existing NFI woodland polygons near project locations. "
            "This layer does not measure habitat connectivity or "
            "planting impact."
        ),
    }

    REPORT.write_text(
        json.dumps(report, indent=2),
        encoding="utf-8",
    )

    print(json.dumps(report, indent=2))
    print(f"Saved: {DEST}")
    print(f"Saved: {REPORT}")


if __name__ == "__main__":
    main()