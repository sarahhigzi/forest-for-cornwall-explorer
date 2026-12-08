# This script prepares the project data used by the dashboard.
# It gathers the information the app needs into a form the pages
# can load for maps, filters and summaries.

from __future__ import annotations

import json
from pathlib import Path

import geopandas as gpd
import pandas as pd


pd.options.future.infer_string = False

ROOT = Path(__file__).resolve().parents[1]
PROJECTS_FILE = (
    ROOT
    / "outputs/waterbody_classification"
    / "planting_with_waterbody_classification.csv"
)
TYPES_FILE = (
    ROOT / "outputs/progress_analysis/project_type_links.csv"
)
FUNDING_FILE = (
    ROOT / "outputs/progress_analysis/project_funding_links.csv"
)

APP_OUTPUT = ROOT / "data/processed/app"
REPORT_OUTPUT = ROOT / "outputs/app_data"
PROJECT_ID = "Planting Number"

NUMERIC_FIELDS = {
    "Planting Year": "planting_year",
    "Number of Trees": "number_of_trees",
    "Gross Area (Ha)": "project_area_ha",
    "Hedgerow Planted (m)": "hedgerow_planted_m",
    "nearest_nfi_woodland_m": "nearest_nfi_woodland_m",
    "nearest_priority_habitat_m": "nearest_priority_habitat_m",
}

TEXT_FIELDS = {
    "Woodland Type": "woodland_type_recorded",
    "management_id": "management_id",
    "management_name": "management_name",
    "operational_id": "operational_id",
    "operational_name": "operational_name",
    "river_waterbody_id": "river_waterbody_id",
    "river_waterbody_name": "river_waterbody_name",
    "waterbody_classification_status": "waterbody_classification_status",
    "overall_water_body_class": "overall_water_body_class",
    "ecological_class": "ecological_class",
    "LSOA21CD": "lsoa_code",
    "LSOA21NM": "lsoa_name",
    "urban_rural_flag": "urban_rural",
    "priority_habitat_status": "priority_habitat_status",
    "nearest_priority_habitat_description": "nearest_priority_habitat_description",
    "School Involvement?": "school_involvement",
    "Community Involvement?": "community_involvement",
}


def text_or_none(value: object) -> str | None:
    if pd.isna(value):
        return None
    result = str(value).strip()
    return result if result else None


def number_or_none(value: object, *, integer: bool = False) -> int | float | None:
    if pd.isna(value):
        return None
    number = float(value)
    if integer:
        if not number.is_integer():
            raise ValueError(f"Expected a whole number, found {number}")
        return int(number)
    return round(number, 4)


def load_links(path: Path, label_column: str) -> dict[str, list[str]]:
    if not path.is_file():
        raise FileNotFoundError(
            f"Missing {path}. Run Stage 8 progress analysis first."
        )

    links = pd.read_csv(
        path,
        low_memory=False,
        dtype={PROJECT_ID: "string"},
    )
    required = {PROJECT_ID, label_column}
    missing = required - set(links.columns)
    if missing:
        raise ValueError(f"{path.name} is missing: {sorted(missing)}")

    links[PROJECT_ID] = links[PROJECT_ID].str.strip()
    if links[PROJECT_ID].isna().any() or links[PROJECT_ID].eq("").any():
        raise ValueError(f"{path.name} contains an empty project ID.")

    result: dict[str, list[str]] = {}
    for project_id, group in links.groupby(PROJECT_ID, sort=False):
        labels = sorted(
            {
                label
                for value in group[label_column]
                if (label := text_or_none(value)) is not None
            }
        )
        result[str(project_id)] = labels

    return result


def main() -> None:
    if not PROJECTS_FILE.is_file():
        raise FileNotFoundError(
            f"Missing Stage 19 output: {PROJECTS_FILE}"
        )

    APP_OUTPUT.mkdir(parents=True, exist_ok=True)
    REPORT_OUTPUT.mkdir(parents=True, exist_ok=True)

    projects = pd.read_csv(
        PROJECTS_FILE,
        low_memory=False,
        dtype={PROJECT_ID: "string"},
    )
    required = (
        [PROJECT_ID, "Eastings", "Northings"]
        + list(NUMERIC_FIELDS)
        + list(TEXT_FIELDS)
    )
    missing = [field for field in required if field not in projects.columns]
    if missing:
        raise ValueError(f"Project data is missing fields: {missing}")

    projects[PROJECT_ID] = projects[PROJECT_ID].str.strip()
    if projects[PROJECT_ID].isna().any() or projects[PROJECT_ID].eq("").any():
        raise ValueError("Some mapped projects have no Planting Number.")
    if projects[PROJECT_ID].duplicated().any():
        raise ValueError("Planting Number is not unique.")

    eastings = pd.to_numeric(projects["Eastings"], errors="coerce")
    northings = pd.to_numeric(projects["Northings"], errors="coerce")
    if eastings.isna().any() or northings.isna().any():
        raise ValueError("Some mapped projects have invalid coordinates.")

    points = gpd.GeoDataFrame(
        projects[[PROJECT_ID]].copy(),
        geometry=gpd.points_from_xy(eastings, northings),
        crs="EPSG:27700",
    ).to_crs("EPSG:4326")

    types_by_project = load_links(TYPES_FILE, "planting_type")
    funding_by_project = load_links(FUNDING_FILE, "funding_source")

    project_ids = set(projects[PROJECT_ID].astype(str))
    missing_types = sorted(project_ids - set(types_by_project))
    missing_funding = sorted(project_ids - set(funding_by_project))

    if missing_types or missing_funding:
        raise ValueError(
            "Some mapped projects are absent from the Stage 8 links. "
            f"Missing type links: {len(missing_types)}; "
            f"missing funding links: {len(missing_funding)}. "
            "Check the earlier outputs before building the app data."
        )

    records = []
    features = []

    for position, row in projects.iterrows():
        project_id = str(row[PROJECT_ID])
        point = points.geometry.iloc[position]
        longitude = round(float(point.x), 7)
        latitude = round(float(point.y), 7)

        properties: dict[str, object] = {
            "planting_number": project_id,
            "longitude": longitude,
            "latitude": latitude,
            "planting_types": types_by_project[project_id],
            "funding_sources": funding_by_project[project_id],
        }

        for original, output in NUMERIC_FIELDS.items():
            properties[output] = number_or_none(
                row[original],
                integer=original in {"Planting Year", "Number of Trees"},
            )

        for original, output in TEXT_FIELDS.items():
            properties[output] = text_or_none(row[original])

        records.append(properties)

        # GeoJSON coordinates are [longitude, latitude]. A mapping
        # library repositions the marker as the map is zoomed/panned.
        features.append(
            {
                "type": "Feature",
                "id": project_id,
                "geometry": {
                    "type": "Point",
                    "coordinates": [longitude, latitude],
                },
                "properties": properties,
            }
        )

    csv_rows = []
    for record in records:
        csv_record = record.copy()
        csv_record["planting_types"] = " | ".join(
            record["planting_types"]
        )
        csv_record["funding_sources"] = " | ".join(
            record["funding_sources"]
        )
        csv_rows.append(csv_record)

    csv_path = APP_OUTPUT / "projects_for_app.csv"
    pd.DataFrame(csv_rows).to_csv(csv_path, index=False)

    geojson_path = APP_OUTPUT / "projects_for_map.geojson"
    geojson_path.write_text(
        json.dumps(
            {"type": "FeatureCollection", "features": features},
            ensure_ascii=False,
            allow_nan=False,
        ),
        encoding="utf-8",
    )

    checks = {
        "one_csv_row_per_project": len(csv_rows) == len(projects),
        "one_map_feature_per_project": len(features) == len(projects),
        "unique_feature_ids": len(
            {feature["id"] for feature in features}
        ) == len(projects),
        "valid_longitudes": all(
            -180 <= item["longitude"] <= 180 for item in records
        ),
        "valid_latitudes": all(
            -90 <= item["latitude"] <= 90 for item in records
        ),
    }
    if not all(checks.values()):
        raise RuntimeError(f"App data checks failed: {checks}")

    report = {
        "stage": 20,
        "input_mappable_projects": int(len(projects)),
        "csv_rows": len(csv_rows),
        "geojson_features": len(features),
        "projects_with_multiple_planting_types": sum(
            len(item["planting_types"]) > 1 for item in records
        ),
        "projects_with_multiple_funding_sources": sum(
            len(item["funding_sources"]) > 1 for item in records
        ),
        "projects_without_recorded_planting_year": sum(
            item["planting_year"] is None for item in records
        ),
        "checks": checks,
        "interpretation": (
            "Map features are planting project points. The exported "
            "attributes are descriptive and include source missingness."
        ),
    }

    report_path = REPORT_OUTPUT / "app_project_data_report.json"
    report_path.write_text(
        json.dumps(report, indent=2),
        encoding="utf-8",
    )

    print(json.dumps(report, indent=2))
    print(f"Saved: {csv_path}")
    print(f"Saved: {geojson_path}")
    print(f"Saved: {report_path}")


if __name__ == "__main__":
    main()