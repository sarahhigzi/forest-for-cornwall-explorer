# This script brings the landscape information together around
# each project. It prepares the woodland and habitat context
# that I can use in later comparisons.

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd


pd.options.future.infer_string = False

ROOT = Path(__file__).resolve().parents[1]
INPUT = (
    ROOT
    / "outputs/priority_habitat_proximity"
    / "planting_with_priority_habitat_proximity.csv"
)
OUTPUT = ROOT / "outputs/landscape_context"

PROJECT_ID = "Planting Number"
WOODLAND_DISTANCE = "nearest_nfi_woodland_m"
HABITAT_DISTANCE = "nearest_priority_habitat_m"

DISTANCE_LABELS = [
    "Inside mapped feature",
    ">0–100 m",
    ">100–500 m",
    ">500 m–1 km",
    ">1 km",
]


def distance_band(distances: pd.Series) -> pd.Categorical:
    return pd.cut(
        distances,
        bins=[-0.001, 0.001, 100, 500, 1000, float("inf")],
        labels=DISTANCE_LABELS,
        include_lowest=True,
        ordered=True,
    )


def main() -> None:
    if not INPUT.is_file():
        raise FileNotFoundError(
            f"Missing Stage 16 output: {INPUT}\n"
            "Run src/16_measure_priority_habitat_proximity.py first."
        )

    OUTPUT.mkdir(parents=True, exist_ok=True)
    data = pd.read_csv(INPUT, low_memory=False)

    required = [
        PROJECT_ID,
        WOODLAND_DISTANCE,
        HABITAT_DISTANCE,
        "management_id",
        "management_name",
    ]
    missing = [column for column in required if column not in data.columns]
    if missing:
        raise ValueError(f"Input file is missing columns: {missing}")

    if data[PROJECT_ID].isna().any():
        raise ValueError("Some projects have no Planting Number.")
    if data[PROJECT_ID].astype(str).duplicated().any():
        raise ValueError("Planting Number must be unique in this file.")

    for column in (WOODLAND_DISTANCE, HABITAT_DISTANCE):
        data[column] = pd.to_numeric(data[column], errors="coerce")
        if data[column].isna().any():
            raise ValueError(
                f"{column} has missing or non-numeric distances. "
                "Do not fill these with zero."
            )
        if (data[column] < 0).any():
            raise ValueError(f"{column} contains negative distances.")

    data["woodland_distance_band"] = distance_band(
        data[WOODLAND_DISTANCE]
    )
    data["habitat_distance_band"] = distance_band(
        data[HABITAT_DISTANCE]
    )

    if (
        data["woodland_distance_band"].isna().any()
        or data["habitat_distance_band"].isna().any()
    ):
        raise RuntimeError("Some distance bands could not be assigned.")

    data["within_500m_of_both"] = (
        data[WOODLAND_DISTANCE].le(500)
        & data[HABITAT_DISTANCE].le(500)
    )
    data["within_1km_of_both"] = (
        data[WOODLAND_DISTANCE].le(1000)
        & data[HABITAT_DISTANCE].le(1000)
    )

    # These four groups are mutually exclusive at the 500 m threshold.
    woodland_near = data[WOODLAND_DISTANCE].le(500)
    habitat_near = data[HABITAT_DISTANCE].le(500)

    data["landscape_proximity_500m"] = "Neither within 500 m"
    data.loc[
        woodland_near & ~habitat_near,
        "landscape_proximity_500m",
    ] = "Woodland only within 500 m"
    data.loc[
        ~woodland_near & habitat_near,
        "landscape_proximity_500m",
    ] = "Priority habitat only within 500 m"
    data.loc[
        woodland_near & habitat_near,
        "landscape_proximity_500m",
    ] = "Both within 500 m"

    project_columns = [
        PROJECT_ID,
        "Planting Year",
        "management_id",
        "management_name",
        WOODLAND_DISTANCE,
        HABITAT_DISTANCE,
        "woodland_distance_band",
        "habitat_distance_band",
        "within_500m_of_both",
        "within_1km_of_both",
        "landscape_proximity_500m",
    ]
    project_columns = [
        column for column in project_columns if column in data.columns
    ]

    project_path = OUTPUT / "planting_landscape_context.csv"
    data[project_columns].to_csv(project_path, index=False)

    categories = [
        "Neither within 500 m",
        "Woodland only within 500 m",
        "Priority habitat only within 500 m",
        "Both within 500 m",
    ]
    overall = (
        data["landscape_proximity_500m"]
        .value_counts()
        .reindex(categories, fill_value=0)
        .rename_axis("landscape_proximity_500m")
        .reset_index(name="project_points")
    )
    overall["percent_of_mappable_projects"] = (
        overall["project_points"] / len(data) * 100
    ).round(1)

    overall_path = OUTPUT / "landscape_proximity_overall.csv"
    overall.to_csv(overall_path, index=False)

    matrix = pd.crosstab(
        data["woodland_distance_band"],
        data["habitat_distance_band"],
        dropna=False,
    ).reindex(
        index=DISTANCE_LABELS,
        columns=DISTANCE_LABELS,
        fill_value=0,
    )
    matrix.index.name = "woodland_distance_band"
    matrix.columns.name = "habitat_distance_band"

    matrix_path = OUTPUT / "woodland_habitat_distance_matrix.csv"
    matrix.to_csv(matrix_path)

    # Group using the stable catchment ID. A source name can be absent;
    # the name is displayed where available but does not define a group.
    catchment = data.copy()
    catchment["management_id"] = (
        catchment["management_id"].astype("string").str.strip()
    )
    catchment["management_name"] = (
        catchment["management_name"]
        .astype("string")
        .str.strip()
        .replace("", pd.NA)
        .fillna("Not recorded in source")
    )

    missing_catchment_id = (
        catchment["management_id"].isna()
        | catchment["management_id"].eq("")
    )
    if missing_catchment_id.any():
        raise ValueError(
            f"{int(missing_catchment_id.sum())} points have no "
            "management catchment ID."
        )

    catchment_summary = (
        catchment.groupby("management_id", dropna=False)
        .agg(
            management_name=(
                "management_name",
                lambda values: values.mode().iloc[0],
            ),
            project_points=(PROJECT_ID, "nunique"),
            woodland_within_500m=(WOODLAND_DISTANCE, lambda values: int(values.le(500).sum())),
            habitat_within_500m=(HABITAT_DISTANCE, lambda values: int(values.le(500).sum())),
            both_within_500m=("within_500m_of_both", "sum"),
            median_woodland_distance_m=(WOODLAND_DISTANCE, "median"),
            median_habitat_distance_m=(HABITAT_DISTANCE, "median"),
        )
        .reset_index()
        .sort_values(
            ["project_points", "management_id"],
            ascending=[False, True],
        )
    )

    catchment_summary["percent_near_both"] = (
        catchment_summary["both_within_500m"]
        / catchment_summary["project_points"]
        * 100
    ).round(1)
    for column in (
        "median_woodland_distance_m",
        "median_habitat_distance_m",
    ):
        catchment_summary[column] = catchment_summary[column].round(1)

    catchment_path = OUTPUT / "landscape_context_by_management_catchment.csv"
    catchment_summary.to_csv(catchment_path, index=False)

    checks = {
        "overall_groups_sum_to_all_points": (
            int(overall["project_points"].sum()) == len(data)
        ),
        "distance_matrix_sums_to_all_points": (
            int(matrix.to_numpy().sum()) == len(data)
        ),
        "catchments_sum_to_all_points": (
            int(catchment_summary["project_points"].sum()) == len(data)
        ),
    }
    if not all(checks.values()):
        raise RuntimeError(f"Landscape reconciliation failed: {checks}")

    report = {
        "stage": 17,
        "input_planting_points": int(len(data)),
        "within_500m_of_both": int(data["within_500m_of_both"].sum()),
        "within_1km_of_both": int(data["within_1km_of_both"].sum()),
        "management_catchments_with_projects": int(
            len(catchment_summary)
        ),
        "checks": checks,
        "interpretation": (
            "Descriptive straight-line proximity only. Nearness to "
            "woodland and priority habitat is not an ecological "
            "connectivity or planting impact measure."
        ),
    }

    report_path = OUTPUT / "landscape_context_report.json"
    report_path.write_text(
        json.dumps(report, indent=2),
        encoding="utf-8",
    )

    print(json.dumps(report, indent=2))
    print(f"Saved: {project_path}")
    print(f"Saved: {overall_path}")
    print(f"Saved: {matrix_path}")
    print(f"Saved: {catchment_path}")
    print(f"Saved: {report_path}")


if __name__ == "__main__":
    main()