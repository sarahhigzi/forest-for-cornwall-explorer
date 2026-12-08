# This script measures how close project locations are to
# mapped priority habitats. It gives me a consistent way
# to compare habitat proximity across different projects.

from __future__ import annotations

import json
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import pyogrio
from pyproj import CRS, Transformer
from shapely.strtree import STRtree


pd.options.future.infer_string = False

ROOT = Path(__file__).resolve().parents[1]
INPUT = (
    ROOT
    / "outputs/priority_habitats"
    / "planting_with_priority_habitat_context.csv"
)
HABITATS_FILE = (
    ROOT
    / "data/raw/habitats/priority_habitats_extracted"
    / "Priority_Habitat_Inventory_England.gpkg"
)
LAYER = "Priority_Habitat_Inventory_England"
OUTPUT = ROOT / "outputs/priority_habitat_proximity"

PROJECT_ID = "Planting Number"
PROJECT_CRS = "EPSG:27700"

# A local read is faster than loading the whole England dataset. If
# any nearest distance reaches this limit, the script stops rather
# than treating the local selection as a complete nearest search.
SEARCH_BUFFER_M = 20_000


def clean_text(series: pd.Series) -> pd.Series:
    return (
        series.astype("string")
        .str.strip()
        .replace("", pd.NA)
        .fillna("Not recorded")
    )


def load_points() -> tuple[pd.DataFrame, gpd.GeoDataFrame]:
    if not INPUT.is_file():
        raise FileNotFoundError(
            f"Missing Stage 15 output: {INPUT}\n"
            "Run src/15_check_priority_habitat_context.py first."
        )

    table = pd.read_csv(INPUT, low_memory=False)
    required = [
        PROJECT_ID,
        "Eastings",
        "Northings",
        "priority_habitat_status",
    ]
    missing = [column for column in required if column not in table.columns]
    if missing:
        raise ValueError(f"Stage 15 output is missing: {missing}")

    if table[PROJECT_ID].isna().any():
        raise ValueError("Planting Number is missing for some points.")
    if table[PROJECT_ID].astype(str).duplicated().any():
        raise ValueError("Planting Number is not unique.")

    eastings = pd.to_numeric(table["Eastings"], errors="coerce")
    northings = pd.to_numeric(table["Northings"], errors="coerce")
    if eastings.isna().any() or northings.isna().any():
        raise ValueError("Some mappable points have invalid coordinates.")

    points = gpd.GeoDataFrame(
        table[[PROJECT_ID]].copy(),
        geometry=gpd.points_from_xy(eastings, northings),
        crs=PROJECT_CRS,
    )
    return table, points


def load_local_habitats(points: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    if not HABITATS_FILE.is_file():
        raise FileNotFoundError(f"Missing GeoPackage: {HABITATS_FILE}")

    info = pyogrio.read_info(HABITATS_FILE, layer=LAYER)
    for field in ("mainhabs", "habcodes", "uid"):
        if field not in info["fields"]:
            raise ValueError(f"Habitat layer has no '{field}' field.")
    if not info.get("crs"):
        raise ValueError("Habitat layer has no stated CRS.")

    west, south, east, north = points.total_bounds
    bounds = (
        west - SEARCH_BUFFER_M,
        south - SEARCH_BUFFER_M,
        east + SEARCH_BUFFER_M,
        north + SEARCH_BUFFER_M,
    )

    source_crs = CRS.from_user_input(info["crs"])
    if source_crs != CRS.from_user_input(PROJECT_CRS):
        transformer = Transformer.from_crs(
            PROJECT_CRS, source_crs, always_xy=True
        )
        bounds = transformer.transform_bounds(*bounds, densify_pts=21)

    habitats = gpd.read_file(
        HABITATS_FILE,
        layer=LAYER,
        bbox=bounds,
        engine="pyogrio",
    )

    if habitats.empty or habitats.crs is None:
        raise ValueError("No usable habitat polygons found near the projects.")

    habitats = habitats[
        habitats.geometry.notna() & ~habitats.geometry.is_empty
    ].copy()

    if habitats.empty:
        raise ValueError("All locally selected habitat geometries are empty.")

    habitats = habitats.to_crs(PROJECT_CRS).reset_index(drop=True)
    habitats["habitat_description"] = clean_text(habitats["mainhabs"])
    habitats["habitat_code"] = clean_text(habitats["habcodes"])
    habitats["habitat_source_uid"] = clean_text(habitats["uid"])
    return habitats


def main() -> None:
    OUTPUT.mkdir(parents=True, exist_ok=True)

    table, points = load_points()
    habitats = load_local_habitats(points)

    tree = STRtree(habitats.geometry.to_numpy())
    index_pairs, distances = tree.query_nearest(
        points.geometry.to_numpy(),
        all_matches=True,
        return_distance=True,
    )

    candidates = pd.DataFrame(
        {
            "point_position": index_pairs[0].astype(int),
            "habitat_position": index_pairs[1].astype(int),
            "distance_m": distances.astype(float),
        }
    )

    if candidates.empty:
        raise RuntimeError("No nearest habitat match was returned.")

    # More than one polygon can share the same minimum distance.
    # Choose one reproducibly for its descriptive fields. The
    # distance itself is identical for all tied nearest polygons.
    candidates = candidates.sort_values(
        ["point_position", "distance_m", "habitat_position"]
    )
    nearest = candidates.drop_duplicates(
        "point_position", keep="first"
    ).sort_values("point_position")

    if len(nearest) != len(points):
        raise RuntimeError(
            f"Nearest matches: {len(nearest)}; input points: {len(points)}."
        )

    if nearest["distance_m"].isna().any():
        raise RuntimeError("A nearest distance is missing.")

    maximum = float(nearest["distance_m"].max())
    if maximum >= SEARCH_BUFFER_M:
        raise RuntimeError(
            f"A nearest distance is {maximum:.1f} m, reaching the "
            f"{SEARCH_BUFFER_M} m local search buffer. Increase "
            "SEARCH_BUFFER_M and rerun before using these results."
        )

    habitat_positions = nearest["habitat_position"].to_numpy(dtype=int)
    selected = habitats.iloc[habitat_positions].reset_index(drop=True)

    result = table.copy().reset_index(drop=True)
    result["nearest_priority_habitat_m"] = nearest[
        "distance_m"
    ].to_numpy()
    result["nearest_priority_habitat_description"] = (
        selected["habitat_description"].to_numpy()
    )
    result["nearest_priority_habitat_code"] = (
        selected["habitat_code"].to_numpy()
    )
    result["nearest_priority_habitat_uid"] = (
        selected["habitat_source_uid"].to_numpy()
    )

    result["priority_habitat_distance_band"] = pd.cut(
        result["nearest_priority_habitat_m"],
        bins=[-0.001, 0.001, 100, 500, 1000, 5000, float("inf")],
        labels=[
            "Inside mapped habitat",
            ">0–100 m",
            ">100–500 m",
            ">500 m–1 km",
            ">1–5 km",
            ">5 km",
        ],
        include_lowest=True,
    )

    inside_from_stage_15 = result["priority_habitat_status"].eq(
        "Inside mapped priority habitat"
    )
    zero_distance = np.isclose(
        result["nearest_priority_habitat_m"].to_numpy(),
        0.0,
        atol=0.001,
    )

    if not np.array_equal(
        inside_from_stage_15.to_numpy(), zero_distance
    ):
        raise RuntimeError(
            "Stage 15 intersection results do not agree with Stage 16 "
            "zero distances. Do not use these outputs until checked."
        )

    if result["priority_habitat_distance_band"].isna().any():
        raise RuntimeError("A distance band could not be assigned.")

    result_path = OUTPUT / "planting_with_priority_habitat_proximity.csv"
    result.to_csv(result_path, index=False)

    band_order = [
        "Inside mapped habitat",
        ">0–100 m",
        ">100–500 m",
        ">500 m–1 km",
        ">1–5 km",
        ">5 km",
    ]
    bands = (
        result["priority_habitat_distance_band"]
        .value_counts()
        .reindex(band_order, fill_value=0)
        .rename_axis("distance_band")
        .reset_index(name="project_points")
    )

    bands_path = OUTPUT / "priority_habitat_distance_bands.csv"
    bands.to_csv(bands_path, index=False)

    report = {
        "stage": 16,
        "input_planting_points": int(len(points)),
        "local_habitat_polygons_loaded": int(len(habitats)),
        "search_buffer_m": SEARCH_BUFFER_M,
        "inside_mapped_habitat": int(zero_distance.sum()),
        "within_100m_including_inside": int(
            (result["nearest_priority_habitat_m"] <= 100).sum()
        ),
        "within_500m_including_inside": int(
            (result["nearest_priority_habitat_m"] <= 500).sum()
        ),
        "within_1km_including_inside": int(
            (result["nearest_priority_habitat_m"] <= 1000).sum()
        ),
        "median_nearest_distance_m": round(
            float(result["nearest_priority_habitat_m"].median()), 2
        ),
        "maximum_nearest_distance_m": round(maximum, 2),
        "stage_15_inside_agrees_with_zero_distance": True,
        "all_points_have_distance": bool(
            result["nearest_priority_habitat_m"].notna().all()
        ),
        "interpretation": (
            "Straight-line distance from project points to mapped habitat. "
            "This does not measure ecological connectivity or impact."
        ),
    }

    report_path = OUTPUT / "priority_habitat_proximity_report.json"
    report_path.write_text(
        json.dumps(report, indent=2),
        encoding="utf-8",
    )

    print(json.dumps(report, indent=2))
    print(f"Saved: {result_path}")
    print(f"Saved: {bands_path}")
    print(f"Saved: {report_path}")


if __name__ == "__main__":
    main()