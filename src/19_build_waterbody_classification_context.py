# This script prepares the classification information for river
# waterbodies. It lets me describe the recorded condition of
# the waterbodies linked to planting locations.

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import pyogrio


pd.options.future.infer_string = False

ROOT = Path(__file__).resolve().parents[1]
PROJECTS_FILE = (
    ROOT
    / "outputs/priority_habitat_proximity"
    / "planting_with_priority_habitat_proximity.csv"
)
WATERBODIES_FILE = (
    ROOT
    / "data/raw/catchments/river_waterbody"
    / "Water_Framework_Directive_WFD_River_Water_Body_Catchments_Cycle_3_Classification_2022_Full_Resolution.gpkg"
)
LAYER = "WFD_River_Water_Body_Catchments_Cycle_3_Classification_2022"
OUTPUT = ROOT / "outputs/waterbody_classification"

PROJECT_ID = "Planting Number"
PROJECT_WATERBODY_ID = "river_waterbody_id"
SOURCE_ID = "water_body_id"

SOURCE_FIELDS = [
    SOURCE_ID,
    "water_body_name",
    "classification_year",
    "overall_water_body_class",
    "ecological_class",
]


def clean_text(series: pd.Series) -> pd.Series:
    return series.astype("string").str.strip().replace("", pd.NA)


def one_source_value(values: pd.Series) -> str | None:
    recorded = sorted(
        {
            str(value).strip()
            for value in values
            if pd.notna(value) and str(value).strip()
        }
    )
    if not recorded:
        return None
    if len(recorded) > 1:
        return "Conflicting source values"
    return recorded[0]


def main() -> None:
    if not PROJECTS_FILE.is_file():
        raise FileNotFoundError(
            f"Missing Stage 16 output: {PROJECTS_FILE}"
        )
    if not WATERBODIES_FILE.is_file():
        raise FileNotFoundError(
            f"Missing river waterbody GeoPackage: {WATERBODIES_FILE}"
        )

    OUTPUT.mkdir(parents=True, exist_ok=True)

    projects = pd.read_csv(
        PROJECTS_FILE,
        low_memory=False,
        dtype={PROJECT_WATERBODY_ID: "string"},
    )
    for field in (PROJECT_ID, PROJECT_WATERBODY_ID):
        if field not in projects.columns:
            raise ValueError(f"Project file is missing {field}.")

    if projects[PROJECT_ID].isna().any():
        raise ValueError("Some projects have no Planting Number.")
    if projects[PROJECT_ID].astype(str).duplicated().any():
        raise ValueError("Planting Number must be unique.")

    info = pyogrio.read_info(WATERBODIES_FILE, layer=LAYER)
    missing_fields = [
        field for field in SOURCE_FIELDS if field not in info["fields"]
    ]
    if missing_fields:
        raise ValueError(
            f"Waterbody source is missing: {missing_fields}"
        )

    # Read all source rows, including polygons whose classification
    # year is blank. Those polygons were used in Stage 3 assignments.
    source = pyogrio.read_dataframe(
        WATERBODIES_FILE,
        layer=LAYER,
        columns=SOURCE_FIELDS,
        read_geometry=False,
    )
    source[SOURCE_ID] = clean_text(source[SOURCE_ID])

    if source[SOURCE_ID].isna().any():
        raise ValueError("Some source polygons have no water_body_id.")

    source["classification_year"] = pd.to_numeric(
        source["classification_year"],
        errors="coerce",
    )
    for field in (
        "water_body_name",
        "overall_water_body_class",
        "ecological_class",
    ):
        source[field] = clean_text(source[field])

    source["has_2022_classification_row"] = (
        source["classification_year"].eq(2022)
    )
    source["overall_class_2022"] = (
        source["overall_water_body_class"]
        .where(source["has_2022_classification_row"])
    )
    source["ecological_class_2022"] = (
        source["ecological_class"]
        .where(source["has_2022_classification_row"])
    )

    # Several polygons may share a waterbody ID. Group by the ID and
    # use only rows explicitly marked 2022 for the class fields.
    waterbodies = (
        source.groupby(SOURCE_ID, dropna=False)
        .agg(
            source_polygon_rows=(SOURCE_ID, "size"),
            source_waterbody_name=("water_body_name", one_source_value),
            has_2022_classification_row=(
                "has_2022_classification_row",
                "any",
            ),
            overall_water_body_class=(
                "overall_class_2022",
                one_source_value,
            ),
            ecological_class=(
                "ecological_class_2022",
                one_source_value,
            ),
        )
        .reset_index()
        .rename(columns={SOURCE_ID: PROJECT_WATERBODY_ID})
    )

    projects[PROJECT_WATERBODY_ID] = clean_text(
        projects[PROJECT_WATERBODY_ID]
    )

    joined = projects.merge(
        waterbodies,
        on=PROJECT_WATERBODY_ID,
        how="left",
        validate="many_to_one",
        indicator="_source_match",
    )
    if len(joined) != len(projects):
        raise RuntimeError("The source join changed the project count.")

    unassigned = joined[PROJECT_WATERBODY_ID].isna()
    source_matched = joined["_source_match"].eq("both")
    has_2022 = (
        joined["has_2022_classification_row"]
        .fillna(False)
        .astype(bool)
    )

    joined["waterbody_classification_status"] = (
        "Assigned ID not found in source"
    )
    joined.loc[unassigned, "waterbody_classification_status"] = (
        "No river waterbody assignment"
    )
    joined.loc[
        source_matched & ~has_2022,
        "waterbody_classification_status",
    ] = "Source waterbody has no 2022 classification row"
    joined.loc[
        source_matched & has_2022,
        "waterbody_classification_status",
    ] = "Matched to 2022 classification row"

    for field in (
        "source_waterbody_name",
        "overall_water_body_class",
        "ecological_class",
    ):
        joined[field] = (
            clean_text(joined[field])
            .fillna("Not recorded in 2022 source")
        )

    joined = joined.drop(columns="_source_match")

    project_path = OUTPUT / "planting_with_waterbody_classification.csv"
    joined.to_csv(project_path, index=False)

    assigned = joined[joined[PROJECT_WATERBODY_ID].notna()].copy()

    by_waterbody = (
        assigned.groupby(PROJECT_WATERBODY_ID, dropna=False)
        .agg(
            source_waterbody_name=(
                "source_waterbody_name",
                one_source_value,
            ),
            classification_status=(
                "waterbody_classification_status",
                one_source_value,
            ),
            overall_water_body_class=(
                "overall_water_body_class",
                one_source_value,
            ),
            ecological_class=(
                "ecological_class",
                one_source_value,
            ),
            project_points=(PROJECT_ID, "nunique"),
        )
        .reset_index()
        .sort_values(
            ["project_points", PROJECT_WATERBODY_ID],
            ascending=[False, True],
        )
    )
    waterbody_path = OUTPUT / "projects_by_river_waterbody_class.csv"
    by_waterbody.to_csv(waterbody_path, index=False)

    by_class = (
        joined.groupby(
            [
                "waterbody_classification_status",
                "overall_water_body_class",
            ],
            dropna=False,
        )
        .agg(project_points=(PROJECT_ID, "nunique"))
        .reset_index()
        .sort_values(
            [
                "waterbody_classification_status",
                "overall_water_body_class",
            ]
        )
    )
    class_path = OUTPUT / "projects_by_overall_waterbody_class.csv"
    by_class.to_csv(class_path, index=False)

    status_counts = (
        joined["waterbody_classification_status"]
        .value_counts()
        .to_dict()
    )
    with_2022 = int((source_matched & has_2022).sum())
    without_2022 = int((source_matched & ~has_2022).sum())
    source_missing = int((~source_matched & ~unassigned).sum())

    checks = {
        "all_projects_retained": len(joined) == len(projects),
        "status_counts_sum_to_all_projects": (
            sum(status_counts.values()) == len(projects)
        ),
        "assigned_categories_sum_to_assigned_projects": (
            with_2022 + without_2022 + source_missing
            == len(assigned)
        ),
        "waterbody_groups_equal_assigned_projects": (
            int(by_waterbody["project_points"].sum())
            == len(assigned)
        ),
        "class_groups_equal_all_projects": (
            int(by_class["project_points"].sum())
            == len(projects)
        ),
    }
    if not all(checks.values()):
        raise RuntimeError(f"Stage 19 checks failed: {checks}")

    report = {
        "stage": 19,
        "classification_year_used": 2022,
        "input_projects": int(len(projects)),
        "river_waterbody_assigned_projects": int(len(assigned)),
        "projects_without_river_waterbody_assignment": int(
            unassigned.sum()
        ),
        "assigned_projects_with_2022_classification_row": with_2022,
        "assigned_projects_whose_source_has_no_2022_row": without_2022,
        "assigned_project_ids_not_found_in_source": source_missing,
        "source_waterbody_ids_with_conflicting_2022_class": int(
            waterbodies["overall_water_body_class"]
            .eq("Conflicting source values")
            .sum()
        ),
        "status_counts": status_counts,
        "checks": checks,
        "interpretation": (
            "Waterbody classification is source context, not a planting "
            "effect. Missing 2022 source rows are kept distinct from "
            "waterbody IDs absent from the source."
        ),
    }

    report_path = OUTPUT / "waterbody_classification_report.json"
    report_path.write_text(
        json.dumps(report, indent=2),
        encoding="utf-8",
    )

    print(json.dumps(report, indent=2))
    print(f"Saved: {project_path}")
    print(f"Saved: {waterbody_path}")
    print(f"Saved: {class_path}")
    print(f"Saved: {report_path}")


if __name__ == "__main__":
    main()