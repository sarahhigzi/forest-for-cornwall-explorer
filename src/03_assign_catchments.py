# This script checks which water catchment each project point
# falls inside. I do this at management, operational and river
# waterbody level so I can summarise planting at each scale.

from pathlib import Path
import json

import geopandas as gpd
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/raw/catchments"
PROCESSED = ROOT / "data/processed"
OUTPUTS = ROOT / "outputs/catchments"
PLANTING = PROCESSED / "planting_spatial_valid.csv"

SOURCES = {
    "management": {
        "file": (
            RAW / "management"
            / "Water_Framework_Directive_WFD_Surface_Water_"
              "Management_Catchments_Cycle_3.gpkg"
        ),
        "layer": "WFD_Surface_Water_Management_Catchments_Cycle_3",
        "name_field": "management_catchment",
        "id_field": "mancat_id",
    },
    "operational": {
        "file": (
            RAW / "operational"
            / "Water_Framework_Directive_WFD_Surface_Water_"
              "Operational_Catchments_Cycle_3.gpkg"
        ),
        "layer": "WFD_Surface_Water_Operational_Catchments_Cycle_3",
        "name_field": "operational_catchment",
        "id_field": "opcat_id",
    },
    "river_waterbody": {
        "file": (
            RAW / "river_waterbody"
            / "Water_Framework_Directive_WFD_River_Water_Body_"
              "Catchments_Cycle_3_Classification_2022_"
              "Full_Resolution.gpkg"
        ),
        "layer": (
            "WFD_River_Water_Body_Catchments_"
            "Cycle_3_Classification_2022"
        ),
        "name_field": "water_body_name",
        "id_field": "water_body_id",
    },
}

METRICS = {
    "Number of Trees": "trees",
    "Gross Area (Ha)": "recorded_area_ha",
    "Hedgerow Planted (m)": "hedgerow_metres",
}


def assign_level(points, source, level):
    path = source["file"]
    if not path.is_file():
        raise FileNotFoundError(
            f"{level} GeoPackage not found: {path}"
        )

    polygons = gpd.read_file(path, layer=source["layer"])
    required = {
        source["name_field"],
        source["id_field"],
        "geometry",
    }
    missing = required - set(polygons.columns)
    if missing:
        raise ValueError(
            f"{level} layer is missing: {sorted(missing)}"
        )
    if polygons.crs is None:
        raise ValueError(f"{level} layer has no CRS.")

    polygons = polygons[
        [
            source["name_field"],
            source["id_field"],
            "geometry",
        ]
    ].copy()
    polygons = polygons.loc[
        polygons.geometry.notna()
        & ~polygons.geometry.is_empty
    ].copy()

    polygons = polygons.rename(
        columns={
            source["name_field"]: "catchment_name",
            source["id_field"]: "catchment_id",
        }
    )
    polygons["catchment_id"] = (
        polygons["catchment_id"].astype("string").str.strip()
    )
    polygons["catchment_name"] = (
        polygons["catchment_name"].astype("string").str.strip()
    )

    # An ID is needed to distinguish polygons with blank names.
    missing_id = (
        polygons["catchment_id"].isna()
        | polygons["catchment_id"].eq("")
    )
    if missing_id.any():
        raise ValueError(
            f"{level}: {int(missing_id.sum())} polygons have "
            "no catchment ID. Inspect the source layer."
        )

    polygons["name_missing_in_source"] = (
        polygons["catchment_name"].isna()
        | polygons["catchment_name"].eq("")
    ).fillna(True)

    polygons["catchment_name"] = polygons[
        "catchment_name"
    ].mask(
        polygons["name_missing_in_source"],
        "Name not supplied (ID: "
        + polygons["catchment_id"]
        + ")",
    )

    polygons = polygons.to_crs(points.crs)

    matches = gpd.sjoin(
        points[["Planting Number", "geometry"]],
        polygons[
            [
                "catchment_name",
                "catchment_id",
                "name_missing_in_source",
                "geometry",
            ]
        ],
        how="inner",
        predicate="intersects",
    )

    # Identical IDs can occur in adjoining polygon features.
    # Distinct IDs at a point are treated as ambiguous.
    matches = matches.drop_duplicates(
        subset=["Planting Number", "catchment_id"]
    )
    counts = matches.groupby("Planting Number").size()

    unique = matches.loc[
        matches["Planting Number"].map(counts).eq(1)
    ].copy()

    assignments = unique[
        [
            "Planting Number",
            "catchment_name",
            "catchment_id",
            "name_missing_in_source",
        ]
    ].rename(
        columns={
            "catchment_name": f"{level}_name",
            "catchment_id": f"{level}_id",
            "name_missing_in_source":
                f"{level}_name_missing_in_source",
        }
    )

    ambiguous_ids = set(counts.loc[counts.gt(1)].index)
    return assignments, ambiguous_ids, int(len(polygons))


def make_summary(data, level):
    status = f"{level}_status"
    name = f"{level}_name"
    identifier = f"{level}_id"

    assigned = data.loc[data[status].eq("Assigned")].copy()

    result = (
        assigned.groupby(
            [identifier, name],
            dropna=False,
        )
        .agg(
            projects=("Planting Number", "nunique"),
            **{
                label: (source, "sum")
                for source, label in METRICS.items()
            },
        )
        .reset_index()
        .sort_values("projects", ascending=False)
    )
    return result


def main():
    if not PLANTING.is_file():
        raise FileNotFoundError(
            f"Run 01_build_foundation.py first: {PLANTING}"
        )

    data = pd.read_csv(
        PLANTING,
        dtype={"Planting Number": "string"},
    )

    if data["Planting Number"].duplicated().any():
        raise ValueError("Duplicate planting IDs in spatial data.")

    if data[["Latitude", "Longitude"]].isna().any().any():
        raise ValueError("Missing coordinates in spatial data.")

    if (
        data["Latitude"].eq(0)
        | data["Longitude"].eq(0)
    ).any():
        raise ValueError("Zero coordinates in spatial data.")

    points = gpd.GeoDataFrame(
        data[["Planting Number"]].copy(),
        geometry=gpd.points_from_xy(
            data["Longitude"],
            data["Latitude"],
        ),
        crs="EPSG:4326",
    ).to_crs("EPSG:27700")

    report = {
        "input_planting_points": int(len(data)),
        "source_cycle": 3,
        "classification_year_for_river_waterbody": 2022,
        "method": (
            "Point-polygon intersects in EPSG:27700. "
            "Distinct catchment IDs at one point are ambiguous. "
            "Summaries group assigned points by catchment ID."
        ),
    }

    OUTPUTS.mkdir(parents=True, exist_ok=True)
    PROCESSED.mkdir(parents=True, exist_ok=True)

    for level, source in SOURCES.items():
        assignments, ambiguous_ids, polygon_count = (
            assign_level(points, source, level)
        )
        data = data.merge(
            assignments,
            on="Planting Number",
            how="left",
            validate="one_to_one",
        )

        name = f"{level}_name"
        identifier = f"{level}_id"
        status = f"{level}_status"
        missing_name_flag = f"{level}_name_missing_in_source"

        data[status] = "Unassigned"
        data.loc[data[identifier].notna(), status] = "Assigned"
        data.loc[
            data["Planting Number"].isin(ambiguous_ids),
            status,
        ] = "Ambiguous"

        data[name] = data[name].astype("string")
        data[name] = data[name].fillna(data[status])
        data[missing_name_flag] = (
            data[missing_name_flag].fillna(False).astype(bool)
        )

        counts = data[status].value_counts().to_dict()
        report[level] = {
            "polygon_features": polygon_count,
            "assigned": int(counts.get("Assigned", 0)),
            "unassigned": int(counts.get("Unassigned", 0)),
            "ambiguous": int(counts.get("Ambiguous", 0)),
            "assigned_with_name_missing_in_source": int(
                (
                    data[status].eq("Assigned")
                    & data[missing_name_flag]
                ).sum()
            ),
        }

        make_summary(data, level).to_csv(
            OUTPUTS / f"by_{level}_catchment.csv",
            index=False,
        )

    if len(data) != report["input_planting_points"]:
        raise AssertionError(
            "The spatial joins changed the number of projects."
        )

    data.to_csv(
        PROCESSED / "planting_with_catchments.csv",
        index=False,
    )
    (
        PROCESSED / "catchment_join_report.json"
    ).write_text(
        json.dumps(report, indent=2) + "\n",
        encoding="utf-8",
    )

    print(json.dumps(report, indent=2))
    print("Saved catchment assignments and summaries.")


if __name__ == "__main__":
    main()