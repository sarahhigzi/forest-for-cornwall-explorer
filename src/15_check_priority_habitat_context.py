# This script inspects the priority habitat data before I use
# it in the analysis. It checks what is available in the layer
# and whether it is ready to compare with project locations.

from __future__ import annotations

import json
from pathlib import Path

import geopandas as gpd
import pandas as pd
import pyogrio
from pyproj import CRS, Transformer


pd.options.future.infer_string = False

ROOT = Path(__file__).resolve().parents[1]
POINTS_FILE = ROOT / "data/processed/planting_with_woodland_proximity.csv"
HABITATS_FILE = (
    ROOT
    / "data/raw/habitats/priority_habitats_extracted"
    / "Priority_Habitat_Inventory_England.gpkg"
)
LAYER = "Priority_Habitat_Inventory_England"
OUTPUT = ROOT / "outputs/priority_habitats"

PROJECT_ID = "Planting Number"
EASTING = "Eastings"
NORTHING = "Northings"
PROJECT_CRS = "EPSG:27700"

HABITAT_FIELDS = ["mainhabs", "habcodes", "uid"]


def load_points() -> gpd.GeoDataFrame:
    if not POINTS_FILE.is_file():
        raise FileNotFoundError(f"Missing planting file: {POINTS_FILE}")

    table = pd.read_csv(POINTS_FILE, low_memory=False)
    required = [PROJECT_ID, EASTING, NORTHING]
    missing = [column for column in required if column not in table.columns]
    if missing:
        raise ValueError(f"Planting file is missing columns: {missing}")

    if table[PROJECT_ID].isna().any():
        raise ValueError("Some planting points have no Planting Number.")
    if table[PROJECT_ID].astype(str).duplicated().any():
        raise ValueError("Planting Number must be unique.")

    eastings = pd.to_numeric(table[EASTING], errors="coerce")
    northings = pd.to_numeric(table[NORTHING], errors="coerce")
    invalid = eastings.isna() | northings.isna()
    if invalid.any():
        raise ValueError(
            f"{int(invalid.sum())} planting points have invalid coordinates."
        )

    return gpd.GeoDataFrame(
        table,
        geometry=gpd.points_from_xy(eastings, northings),
        crs=PROJECT_CRS,
    )


def local_bbox(points: gpd.GeoDataFrame, source_crs: CRS) -> tuple:
    west, south, east, north = points.total_bounds
    buffer_metres = 2000
    bounds = (
        west - buffer_metres,
        south - buffer_metres,
        east + buffer_metres,
        north + buffer_metres,
    )

    if source_crs == CRS.from_user_input(PROJECT_CRS):
        return bounds

    transformer = Transformer.from_crs(
        PROJECT_CRS, source_crs, always_xy=True
    )
    return transformer.transform_bounds(*bounds, densify_pts=21)


def clean_text(series: pd.Series) -> pd.Series:
    result = series.astype("string").str.strip()
    return result.replace("", pd.NA).fillna("Not recorded")


def load_habitats(points: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    if not HABITATS_FILE.is_file():
        raise FileNotFoundError(f"Missing GeoPackage: {HABITATS_FILE}")

    info = pyogrio.read_info(HABITATS_FILE, layer=LAYER)
    missing = [
        field for field in HABITAT_FIELDS if field not in info["fields"]
    ]
    if missing:
        raise ValueError(f"Habitat layer is missing expected fields: {missing}")
    if not info.get("crs"):
        raise ValueError("Habitat layer has no stated CRS.")

    bbox = local_bbox(points, CRS.from_user_input(info["crs"]))
    habitats = gpd.read_file(
        HABITATS_FILE,
        layer=LAYER,
        bbox=bbox,
        engine="pyogrio",
    )

    if habitats.empty:
        raise ValueError("No habitat polygons were found near the projects.")

    habitats = habitats[
        habitats.geometry.notna() & ~habitats.geometry.is_empty
    ].copy()
    if habitats.empty or habitats.crs is None:
        raise ValueError("Habitat geometry or CRS is missing.")

    habitats = habitats.to_crs(PROJECT_CRS).reset_index(drop=True)
    habitats["habitat_feature_index"] = habitats.index.astype(int)
    habitats["habitat_description"] = clean_text(habitats["mainhabs"])
    habitats["habitat_code"] = clean_text(habitats["habcodes"])
    habitats["habitat_source_uid"] = clean_text(habitats["uid"])

    return habitats


def main() -> None:
    OUTPUT.mkdir(parents=True, exist_ok=True)

    points = load_points()
    habitats = load_habitats(points)

    habitat_columns = [
        "habitat_feature_index",
        "habitat_description",
        "habitat_code",
        "habitat_source_uid",
        "geometry",
    ]

    joined = gpd.sjoin(
        points[[PROJECT_ID, "geometry"]],
        habitats[habitat_columns],
        how="left",
        predicate="intersects",
    )

    matches = joined[joined["habitat_feature_index"].notna()].copy()
    matches["habitat_feature_index"] = (
        matches["habitat_feature_index"].astype(int)
    )

    output_columns = [
        PROJECT_ID,
        "habitat_feature_index",
        "habitat_source_uid",
        "habitat_description",
        "habitat_code",
    ]

    matches = (
        matches[output_columns]
        .drop_duplicates()
        .sort_values([PROJECT_ID, "habitat_feature_index"])
    )

    match_path = OUTPUT / "priority_habitat_matches.csv"
    matches.to_csv(match_path, index=False)

    point_table = pd.DataFrame(points.drop(columns="geometry")).copy()
    matched_ids = set(matches[PROJECT_ID].astype(str))
    point_table["priority_habitat_status"] = (
        point_table[PROJECT_ID]
        .astype(str)
        .map(
            lambda project_id: (
                "Inside mapped priority habitat"
                if project_id in matched_ids
                else "Outside mapped priority habitat"
            )
        )
    )

    counts = matches.groupby(PROJECT_ID).size()
    point_table["priority_habitat_polygon_matches"] = (
        point_table[PROJECT_ID].map(counts).fillna(0).astype(int)
    )

    point_path = OUTPUT / "planting_with_priority_habitat_context.csv"
    point_table.to_csv(point_path, index=False)

    if matches.empty:
        summary = pd.DataFrame(
            columns=[
                "habitat_description",
                "habitat_code",
                "project_points",
                "polygon_intersections",
            ]
        )
    else:
        summary = (
            matches.groupby(
                ["habitat_description", "habitat_code"],
                dropna=False,
            )
            .agg(
                project_points=(PROJECT_ID, "nunique"),
                polygon_intersections=(PROJECT_ID, "size"),
            )
            .reset_index()
            .sort_values(
                ["project_points", "habitat_description"],
                ascending=[False, True],
            )
        )

    summary_path = OUTPUT / "priority_habitat_by_description.csv"
    summary.to_csv(summary_path, index=False)

    inside = int(
        point_table["priority_habitat_status"]
        .eq("Inside mapped priority habitat")
        .sum()
    )
    outside = int(len(point_table) - inside)

    checks = {
        "all_planting_points_retained": len(point_table) == len(points),
        "inside_plus_outside_equals_input": inside + outside == len(points),
        "unique_projects_in_matches_equals_inside": (
            matches[PROJECT_ID].nunique() == inside
        ),
    }
    if not all(checks.values()):
        raise RuntimeError(f"Reconciliation failed: {checks}")

    report = {
        "stage": 15,
        "input_planting_points": int(len(points)),
        "habitat_polygons_loaded_near_projects": int(len(habitats)),
        "habitat_description_field": "mainhabs",
        "habitat_code_field": "habcodes",
        "habitat_source_id_field": "uid",
        "points_inside_mapped_priority_habitat": inside,
        "points_outside_mapped_priority_habitat": outside,
        "point_polygon_intersections": int(len(matches)),
        "points_matching_multiple_polygons": int(
            (point_table["priority_habitat_polygon_matches"] > 1).sum()
        ),
        "matched_polygons_with_description_not_recorded": int(
            matches["habitat_description"].eq("Not recorded").sum()
        ),
        "checks": checks,
        "interpretation": (
            "Point-in-polygon context only. Project footprints, habitat change "
            "and ecological benefit have not been measured."
        ),
    }

    report_path = OUTPUT / "priority_habitat_report.json"
    report_path.write_text(
        json.dumps(report, indent=2),
        encoding="utf-8",
    )

    print(json.dumps(report, indent=2))
    print(f"Saved: {point_path}")
    print(f"Saved: {match_path}")
    print(f"Saved: {summary_path}")
    print(f"Saved: {report_path}")


if __name__ == "__main__":
    main()