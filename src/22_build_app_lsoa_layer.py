# This script prepares the small-area boundaries for the
# dashboard map. It brings the area shapes and the information
# about each area into a layer the app can use.

from __future__ import annotations

import json
import re
from pathlib import Path

import geopandas as gpd
import pandas as pd
from shapely.geometry import mapping


pd.options.future.infer_string = False

ROOT = Path(__file__).resolve().parents[1]
CONTEXT_FILE = (
    ROOT
    / "outputs/landscape_communities"
    / "landscape_context_by_lsoa.csv"
)
BOUNDARIES_FILE = (
    ROOT
    / "data/raw/boundaries/lsoa_2021"
    / "Lower_layer_Super_Output_Areas_December_2021_Boundaries_EW_BFC_V10_-672099234420024429.gpkg"
)
LAYER = "LSOA_2021_EW_BFC_V10"
OUTPUT = ROOT / "data/processed/app/layers"
REPORT_OUTPUT = ROOT / "outputs/app_data"

LSOA_ID = "LSOA21CD"
DISPLAY_SIMPLIFICATION_M = 25


def optional_number(value: object, *, integer: bool = False):
    if pd.isna(value):
        return None
    number = float(value)
    if integer:
        if not number.is_integer():
            raise ValueError(f"Expected a whole number: {value}")
        return int(number)
    return round(number, 4)


def optional_text(value: object):
    if pd.isna(value):
        return None
    text = str(value).strip()
    return text if text else None


def main() -> None:
    if not CONTEXT_FILE.is_file():
        raise FileNotFoundError(
            f"Missing Stage 18 output: {CONTEXT_FILE}"
        )
    if not BOUNDARIES_FILE.is_file():
        raise FileNotFoundError(
            f"Missing LSOA GeoPackage: {BOUNDARIES_FILE}"
        )

    OUTPUT.mkdir(parents=True, exist_ok=True)
    REPORT_OUTPUT.mkdir(parents=True, exist_ok=True)

    context = pd.read_csv(
        CONTEXT_FILE,
        dtype={LSOA_ID: "string"},
        low_memory=False,
    )
    required = [
        LSOA_ID,
        "LSOA21NM",
        "imd_decile",
        "population_2024",
        "urban_rural_flag",
        "project_count",
        "both_within_500m",
        "projects_per_10k_residents",
        "near_both_per_10k_residents",
    ]
    missing = [field for field in required if field not in context.columns]
    if missing:
        raise ValueError(f"Stage 18 LSOA file is missing: {missing}")

    context[LSOA_ID] = context[LSOA_ID].str.strip()
    if context[LSOA_ID].isna().any() or context[LSOA_ID].eq("").any():
        raise ValueError("An LSOA code is missing.")
    if context[LSOA_ID].duplicated().any():
        raise ValueError("Stage 18 has duplicate LSOA codes.")

    codes = context[LSOA_ID].tolist()
    if not all(re.fullmatch(r"[A-Z0-9]+", code) for code in codes):
        raise ValueError("Unexpected characters in an LSOA code.")

    # Request only the 336 Cornwall codes from the England/Wales
    # GeoPackage rather than loading every boundary into memory.
    sql_codes = ", ".join(f"'{code}'" for code in codes)
    boundaries = gpd.read_file(
        BOUNDARIES_FILE,
        layer=LAYER,
        where=f"LSOA21CD IN ({sql_codes})",
        engine="pyogrio",
    )

    if boundaries.empty or boundaries.crs is None:
        raise ValueError("No usable LSOA boundaries were returned.")

    boundaries[LSOA_ID] = (
        boundaries[LSOA_ID].astype("string").str.strip()
    )
    if boundaries[LSOA_ID].duplicated().any():
        raise ValueError("The source has duplicate Cornwall LSOA boundaries.")

    returned_codes = set(boundaries[LSOA_ID])
    missing_geometry = sorted(set(codes) - returned_codes)
    unexpected_geometry = sorted(returned_codes - set(codes))
    if missing_geometry or unexpected_geometry:
        raise ValueError(
            f"Missing LSOA boundaries: {missing_geometry[:10]}; "
            f"unexpected: {unexpected_geometry[:10]}"
        )

    joined = boundaries[[LSOA_ID, "geometry"]].merge(
        context[required],
        on=LSOA_ID,
        how="left",
        validate="one_to_one",
    )

    if len(joined) != len(context):
        raise RuntimeError("LSOA join changed the number of areas.")
    if joined.geometry.isna().any() or joined.geometry.is_empty.any():
        raise ValueError("One or more LSOA geometries are empty.")

    joined = joined.to_crs("EPSG:27700")

    # Simplify in metres before exporting longitude/latitude GeoJSON.
    joined["geometry"] = joined.geometry.simplify(
        DISPLAY_SIMPLIFICATION_M,
        preserve_topology=True,
    )
    if joined.geometry.isna().any() or joined.geometry.is_empty.any():
        raise RuntimeError("Simplification removed an LSOA polygon.")

    joined = joined.to_crs("EPSG:4326")
    features = []

    for _, row in joined.iterrows():
        code = str(row[LSOA_ID])
        features.append(
            {
                "type": "Feature",
                "id": code,
                "geometry": mapping(row.geometry),
                "properties": {
                    "lsoa_code": code,
                    "lsoa_name": optional_text(row["LSOA21NM"]),
                    "imd_decile": optional_number(
                        row["imd_decile"], integer=True
                    ),
                    "population_2024": optional_number(
                        row["population_2024"], integer=True
                    ),
                    "urban_rural": optional_text(
                        row["urban_rural_flag"]
                    ),
                    "project_count": optional_number(
                        row["project_count"], integer=True
                    ),
                    "both_within_500m": optional_number(
                        row["both_within_500m"], integer=True
                    ),
                    "projects_per_10k_residents": optional_number(
                        row["projects_per_10k_residents"]
                    ),
                    "near_both_per_10k_residents": optional_number(
                        row["near_both_per_10k_residents"]
                    ),
                },
            }
        )

    destination = OUTPUT / "cornwall_lsoa_context.geojson"
    destination.write_text(
        json.dumps(
            {"type": "FeatureCollection", "features": features},
            ensure_ascii=False,
            allow_nan=False,
        ),
        encoding="utf-8",
    )

    checks = {
        "one_feature_per_lsoa": len(features) == len(context),
        "feature_ids_unique": (
            len({feature["id"] for feature in features})
            == len(features)
        ),
        "project_counts_preserved": (
            sum(
                feature["properties"]["project_count"]
                for feature in features
            )
            == int(context["project_count"].sum())
        ),
    }
    if not all(checks.values()):
        raise RuntimeError(f"LSOA export checks failed: {checks}")

    report = {
        "stage": 22,
        "lsoas": len(features),
        "lsoas_with_projects": sum(
            feature["properties"]["project_count"] > 0
            for feature in features
        ),
        "lsoas_with_zero_projects": sum(
            feature["properties"]["project_count"] == 0
            for feature in features
        ),
        "mapped_projects_in_lsoas": sum(
            feature["properties"]["project_count"]
            for feature in features
        ),
        "display_simplification_metres": DISPLAY_SIMPLIFICATION_M,
        "checks": checks,
        "interpretation": (
            "The LSOA boundaries are simplified for map display only. "
            "Area characteristics do not establish individual access "
            "or benefit."
        ),
    }

    report_path = REPORT_OUTPUT / "app_lsoa_layer_report.json"
    report_path.write_text(
        json.dumps(report, indent=2),
        encoding="utf-8",
    )

    print(json.dumps(report, indent=2))
    print(f"Saved: {destination}")
    print(f"Saved: {report_path}")


if __name__ == "__main__":
    main()