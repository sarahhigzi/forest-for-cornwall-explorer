# This script checks the prepared files the app depends on.
# It helps me catch missing files or incomplete preparation
# before I open the dashboard and start using the pages.

from __future__ import annotations

import csv
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "data/processed/app"
LAYERS = APP / "layers"
OUTPUT = ROOT / "outputs/app_data"

FILES = {
    "project_points": APP / "projects_for_map.geojson",
    "management_catchments": LAYERS / "management_catchments.geojson",
    "operational_catchments": LAYERS / "operational_catchments.geojson",
    "river_waterbody_catchments": (
        LAYERS / "river_waterbody_catchments.geojson"
    ),
    "cornwall_lsoas": LAYERS / "cornwall_lsoa_context.geojson",
}

STAGE_REPORTS = {
    "project_data": OUTPUT / "app_project_data_report.json",
    "catchment_layers": OUTPUT / "app_catchment_layers_report.json",
    "lsoa_layer": OUTPUT / "app_lsoa_layer_report.json",
}

OPTIONAL_SUBJECTS = {
    "nature_recovery_priority_areas": "nature_recovery",
    "existing_hedgerow_geography": "hedgerows",
    "public_rights_of_way": "public_rights_of_way",
    "accessible_greenspace": "greenspace",
    "trees_outside_woodland": "trees_outside_woodland",
}


def read_json(path: Path) -> dict:
    if not path.is_file():
        raise FileNotFoundError(f"Required file is missing: {path}")
    with path.open(encoding="utf-8") as handle:
        return json.load(handle)


def inspect_geojson(name: str, path: Path) -> dict:
    document = read_json(path)

    if document.get("type") != "FeatureCollection":
        raise ValueError(f"{name} is not a GeoJSON FeatureCollection.")

    features = document.get("features")
    if not isinstance(features, list):
        raise ValueError(f"{name} has no feature list.")
    if not features:
        raise ValueError(f"{name} has zero features.")

    expected_geometry = (
        "Point" if name == "project_points" else
        ("Polygon", "MultiPolygon")
    )

    ids = []
    for number, feature in enumerate(features, start=1):
        if feature.get("type") != "Feature":
            raise ValueError(
                f"{name}, feature {number}: invalid feature type."
            )
        geometry = feature.get("geometry")
        if not isinstance(geometry, dict):
            raise ValueError(
                f"{name}, feature {number}: missing geometry."
            )

        geom_type = geometry.get("type")
        allowed = (
            {expected_geometry}
            if isinstance(expected_geometry, str)
            else set(expected_geometry)
        )
        if geom_type not in allowed:
            raise ValueError(
                f"{name}, feature {number}: unexpected "
                f"geometry type {geom_type}."
            )

        if not isinstance(feature.get("properties"), dict):
            raise ValueError(
                f"{name}, feature {number}: missing properties."
            )
        ids.append(str(feature.get("id")))

    if len(ids) != len(set(ids)):
        raise ValueError(f"{name} contains duplicate feature IDs.")

    return {
        "file": str(path.relative_to(ROOT)),
        "features": len(features),
        "size_mb": round(path.stat().st_size / 1024**2, 2),
        "geometry": (
            "Point"
            if name == "project_points"
            else "Polygon/MultiPolygon"
        ),
        "status": "Ready for map display",
    }


def main() -> None:
    OUTPUT.mkdir(parents=True, exist_ok=True)

    layers = {
        name: inspect_geojson(name, path)
        for name, path in FILES.items()
    }
    reports = {
        name: read_json(path)
        for name, path in STAGE_REPORTS.items()
    }

    project_count = layers["project_points"]["features"]
    lsoa_count = layers["cornwall_lsoas"]["features"]

    lsoa_document = read_json(FILES["cornwall_lsoas"])
    lsoa_project_count = sum(
        int(feature["properties"]["project_count"])
        for feature in lsoa_document["features"]
    )
    zero_project_lsoas = sum(
        int(feature["properties"]["project_count"]) == 0
        for feature in lsoa_document["features"]
    )

    checks = {
        "project_geojson_matches_stage_20": (
            project_count
            == reports["project_data"]["geojson_features"]
        ),
        "lsoa_geojson_matches_stage_22": (
            lsoa_count == reports["lsoa_layer"]["lsoas"]
        ),
        "lsoa_project_total_matches_stage_22": (
            lsoa_project_count
            == reports["lsoa_layer"]["mapped_projects_in_lsoas"]
        ),
        "zero_project_lsoas_match_stage_22": (
            zero_project_lsoas
            == reports["lsoa_layer"]["lsoas_with_zero_projects"]
        ),
        "management_features_match_stage_21": (
            layers["management_catchments"]["features"]
            == reports["catchment_layers"]["layers"][
                "management_catchments"
            ]["features"]
        ),
        "operational_features_match_stage_21": (
            layers["operational_catchments"]["features"]
            == reports["catchment_layers"]["layers"][
                "operational_catchments"
            ]["features"]
        ),
        "river_features_match_stage_21": (
            layers["river_waterbody_catchments"]["features"]
            == reports["catchment_layers"]["layers"][
                "river_waterbody_catchments"
            ]["features"]
        ),
    }
    if not all(checks.values()):
        raise RuntimeError(f"App readiness checks failed: {checks}")

    source_readiness_file = (
        ROOT
        / "outputs/source_readiness"
        / "remaining_source_readiness.json"
    )
    source_readiness = (
        read_json(source_readiness_file)
        if source_readiness_file.is_file()
        else {}
    )

    unavailable = {}
    for app_subject, source_key in OPTIONAL_SUBJECTS.items():
        entry = source_readiness.get(source_key, {})
        unavailable[app_subject] = {
            "source_check": entry.get(
                "conclusion", "No checked spatial source"
            ),
            "app_guidance": (
                "Do not show a calculated spatial indicator until "
                "a suitable dataset has been checked and processed."
            ),
        }

    # Priority habitat context exists as point-level analysis, but
    # there is not yet a priority habitat polygon map export.
    unavailable["priority_habitat_polygon_map"] = {
        "source_check": (
            "GeoPackage analysed in Stages 15–18; no app polygon "
            "display layer prepared"
        ),
        "app_guidance": (
            "Project point habitat status and distance can be shown. "
            "Do not promise a habitat polygon toggle yet."
        ),
    }

    report = {
        "stage": 23,
        "core_map_ready": all(checks.values()),
        "project_point_features": project_count,
        "lsoa_features": lsoa_count,
        "projects_assigned_to_lsoas": lsoa_project_count,
        "projects_without_lsoa_match": (
            project_count - lsoa_project_count
        ),
        "lsoas_with_zero_projects": zero_project_lsoas,
        "map_layers": layers,
        "checks": checks,
        "subjects_without_prepared_spatial_map_layer": unavailable,
        "interpretation": (
            "Prepared geographic display data passed structural and "
            "count checks. This does not validate ecological effects "
            "or individual access."
        ),
    }

    report_path = OUTPUT / "app_readiness_report.json"
    report_path.write_text(
        json.dumps(report, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    catalog_path = OUTPUT / "app_map_layer_catalog.csv"
    with catalog_path.open(
        "w", newline="", encoding="utf-8"
    ) as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=[
                "layer",
                "file",
                "features",
                "size_mb",
                "geometry",
                "status",
            ],
        )
        writer.writeheader()
        for name, details in layers.items():
            writer.writerow({"layer": name, **details})

    print(json.dumps(
        {
            "core_map_ready": report["core_map_ready"],
            "project_point_features": project_count,
            "lsoa_features": lsoa_count,
            "projects_assigned_to_lsoas": lsoa_project_count,
            "lsoas_with_zero_projects": zero_project_lsoas,
            "layer_feature_counts": {
                name: item["features"]
                for name, item in layers.items()
            },
            "checks": checks,
        },
        indent=2,
    ))
    print(f"Saved: {report_path}")
    print(f"Saved: {catalog_path}")


if __name__ == "__main__":
    main()