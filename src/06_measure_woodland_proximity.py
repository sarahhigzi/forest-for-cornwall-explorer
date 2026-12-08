# This script measures how close project locations are to mapped
# woodland. It gives me a way to compare projects that sit close
# to existing woodland with those that are farther away.

from pathlib import Path
import json

import geopandas as gpd
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]

PLANTING_FILE = (
    ROOT / "data/processed/planting_with_lsoa_context.csv"
)
WOODLAND_FILE = (
    ROOT / "data/raw/woodland/nfi"
    / "National_Forest_Inventory_England_2024"
    / "National_Forest_Inventory_England_2024.shp"
)

PROCESSED = ROOT / "data/processed"
OUTPUTS = ROOT / "outputs/woodland"

# Read woodland around the planting points, with a generous margin.
READ_MARGIN_METRES = 50000


def summarise(frame, group_column):
    assigned = frame.loc[
        frame["lsoa_status"].eq("Assigned")
        & frame[group_column].notna()
    ].copy()

    result = (
        assigned.groupby(group_column)
        .agg(
            projects=("Planting Number", "nunique"),
            median_distance_m=(
                "nearest_nfi_woodland_m",
                "median",
            ),
            projects_within_500m=(
                "within_500m_of_nfi",
                "sum",
            ),
            projects_within_1km=(
                "within_1km_of_nfi",
                "sum",
            ),
        )
        .reset_index()
        .sort_values(group_column)
    )

    result["median_distance_m"] = (
        result["median_distance_m"].round(1)
    )
    result["percent_within_500m"] = (
        100
        * result["projects_within_500m"]
        / result["projects"]
    ).round(1)
    result["percent_within_1km"] = (
        100
        * result["projects_within_1km"]
        / result["projects"]
    ).round(1)

    return result


def main():
    if not PLANTING_FILE.is_file():
        raise FileNotFoundError(
            f"Run Stage 4 first: {PLANTING_FILE}"
        )
    if not WOODLAND_FILE.is_file():
        raise FileNotFoundError(
            f"NFI shapefile not found: {WOODLAND_FILE}"
        )

    data = pd.read_csv(
        PLANTING_FILE,
        dtype={"Planting Number": str},
    )

    if data["Planting Number"].duplicated().any():
        raise ValueError("Duplicate planting numbers found.")
    if data[["Longitude", "Latitude"]].isna().any().any():
        raise ValueError("Planting coordinates are missing.")

    points = gpd.GeoDataFrame(
        data[["Planting Number"]].copy(),
        geometry=gpd.points_from_xy(
            data["Longitude"],
            data["Latitude"],
        ),
        crs="EPSG:4326",
    ).to_crs("EPSG:27700")

    xmin, ymin, xmax, ymax = points.total_bounds
    bbox = (
        xmin - READ_MARGIN_METRES,
        ymin - READ_MARGIN_METRES,
        xmax + READ_MARGIN_METRES,
        ymax + READ_MARGIN_METRES,
    )

    # Check the source CRS before applying a British National Grid bbox.
    sample = gpd.read_file(
        WOODLAND_FILE,
        rows=1,
    )
    if sample.crs is None:
        raise ValueError("NFI shapefile has no CRS.")
    if sample.crs.to_epsg() != 27700:
        raise ValueError(
            "NFI shapefile is not EPSG:27700. "
            "Stop here so the read bounding box is not misused."
        )

    woodland = gpd.read_file(
        WOODLAND_FILE,
        bbox=bbox,
        columns=["geometry"],
    )
    woodland = woodland.loc[
        woodland.geometry.notna()
        & ~woodland.geometry.is_empty
    ].copy()

    if woodland.empty:
        raise ValueError(
            "No NFI woodland polygons were found near the projects."
        )

    nearest = gpd.sjoin_nearest(
        points,
        woodland[["geometry"]],
        how="left",
        distance_col="nearest_nfi_woodland_m",
    )

    # Ties can produce several matches for one project. Keep the
    # minimum distance while retaining one row per planting ID.
    distances = (
        nearest.groupby("Planting Number")[
            "nearest_nfi_woodland_m"
        ]
        .min()
    )

    data["nearest_nfi_woodland_m"] = (
        data["Planting Number"].map(distances)
    )
    if data["nearest_nfi_woodland_m"].isna().any():
        raise ValueError(
            "At least one project has no nearest woodland result."
        )

    # If this fails, a woodland outside the read area might be
    # nearer; increase the margin before interpreting distances.
    if data["nearest_nfi_woodland_m"].max() >= (
        READ_MARGIN_METRES
    ):
        raise ValueError(
            "A nearest distance reaches the read margin. "
            "Increase READ_MARGIN_METRES and rerun."
        )

    data["nearest_nfi_woodland_m"] = (
        data["nearest_nfi_woodland_m"].round(1)
    )
    data["within_500m_of_nfi"] = (
        data["nearest_nfi_woodland_m"].le(500)
    )
    data["within_1km_of_nfi"] = (
        data["nearest_nfi_woodland_m"].le(1000)
    )

    if len(data) != len(points):
        raise AssertionError(
            "The woodland join changed the planting row count."
        )

    PROCESSED.mkdir(parents=True, exist_ok=True)
    OUTPUTS.mkdir(parents=True, exist_ok=True)

    data.to_csv(
        PROCESSED / "planting_with_woodland_proximity.csv",
        index=False,
    )

    for column, filename in [
        ("imd_decile", "nfi_proximity_by_imd_decile.csv"),
        (
            "urban_rural_flag",
            "nfi_proximity_by_rural_urban.csv",
        ),
    ]:
        result = summarise(data, column)
        if int(result["projects"].sum()) != int(
            data["lsoa_status"].eq("Assigned").sum()
        ):
            raise AssertionError(
                f"{filename} project totals do not reconcile."
            )
        result.to_csv(OUTPUTS / filename, index=False)

    report = {
        "planting_points": int(len(data)),
        "nfi_polygon_features_read": int(len(woodland)),
        "points_inside_or_touching_nfi_woodland": int(
            data["nearest_nfi_woodland_m"].eq(0).sum()
        ),
        "points_within_500m": int(
            data["within_500m_of_nfi"].sum()
        ),
        "points_within_1km": int(
            data["within_1km_of_nfi"].sum()
        ),
        "median_distance_m": float(
            data["nearest_nfi_woodland_m"].median()
        ),
        "points_excluded_from_lsoa_group_comparisons": int(
            data["lsoa_status"].ne("Assigned").sum()
        ),
        "method": (
            "Straight-line distance in EPSG:27700 to the nearest "
            "NFI 2024 polygon. A zero means the point intersects "
            "mapped woodland. This is not a public access or "
            "habitat connectivity measure."
        ),
    }

    (OUTPUTS / "nfi_proximity_report.json").write_text(
        json.dumps(report, indent=2) + "\n",
        encoding="utf-8",
    )

    print(json.dumps(report, indent=2))
    print("Saved woodland proximity files.")


if __name__ == "__main__":
    main()