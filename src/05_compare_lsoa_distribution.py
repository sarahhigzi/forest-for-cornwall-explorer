# This script compares how planting projects are spread across
# LSOAs. It helps me see how recorded delivery varies between
# areas with different population and deprivation characteristics.

from pathlib import Path
import json

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
INPUT = ROOT / "data/processed/lsoa_context.csv"
OUTPUT = ROOT / "outputs/equity"


def summarise(data, group_columns):
    result = (
        data.groupby(group_columns, dropna=False)
        .agg(
            lsoas=("LSOA21CD", "nunique"),
            population_2024=("population_2024", "sum"),
            projects=("projects_in_lsoa", "sum"),
            lsoas_with_project=(
                "projects_in_lsoa",
                lambda values: int(values.gt(0).sum()),
            ),
        )
        .reset_index()
        .sort_values(group_columns)
    )

    result["projects_per_100_lsoas"] = (
        100 * result["projects"] / result["lsoas"]
    ).round(2)

    result["percent_lsoas_with_project"] = (
        100 * result["lsoas_with_project"] / result["lsoas"]
    ).round(2)

    return result


def check_totals(result, expected_lsoas, expected_projects, name):
    if int(result["lsoas"].sum()) != expected_lsoas:
        raise AssertionError(
            f"{name}: LSOA total does not reconcile."
        )
    if int(result["projects"].sum()) != expected_projects:
        raise AssertionError(
            f"{name}: project total does not reconcile."
        )


def main():
    if not INPUT.is_file():
        raise FileNotFoundError(
            f"Run 04_build_lsoa_context.py first: {INPUT}"
        )

    data = pd.read_csv(
        INPUT,
        dtype={"LSOA21CD": str},
    )

    required = [
        "LSOA21CD",
        "imd_decile",
        "income_decile",
        "employment_decile",
        "health_decile",
        "population_2024",
        "urban_rural_flag",
        "projects_in_lsoa",
    ]
    missing_columns = set(required) - set(data.columns)
    if missing_columns:
        raise ValueError(
            f"Missing columns: {sorted(missing_columns)}"
        )

    if data["LSOA21CD"].isna().any():
        raise ValueError("Some LSOAs have no code.")
    if data["LSOA21CD"].duplicated().any():
        raise ValueError("Duplicate LSOA codes found.")

    for column in required[1:]:
        if data[column].isna().any():
            raise ValueError(
                f"{column} has missing values. "
                "Check Stage 4 before comparing groups."
            )

    for column in [
        "population_2024",
        "projects_in_lsoa",
    ]:
        data[column] = pd.to_numeric(
            data[column],
            errors="raise",
        )
        if data[column].lt(0).any():
            raise ValueError(
                f"{column} contains negative values."
            )

    for column in [
        "imd_decile",
        "income_decile",
        "employment_decile",
        "health_decile",
    ]:
        data[column] = pd.to_numeric(
            data[column],
            errors="raise",
        )
        if not data[column].between(1, 10).all():
            raise ValueError(
                f"{column} has values outside 1–10."
            )

    expected_lsoas = len(data)
    expected_projects = int(data["projects_in_lsoa"].sum())
    OUTPUT.mkdir(parents=True, exist_ok=True)

    comparisons = {
        "by_imd_decile": ["imd_decile"],
        "by_income_decile": ["income_decile"],
        "by_employment_decile": ["employment_decile"],
        "by_health_decile": ["health_decile"],
        "by_rural_urban": ["urban_rural_flag"],
        "by_imd_and_rural_urban": [
            "imd_decile",
            "urban_rural_flag",
        ],
    }

    for filename, columns in comparisons.items():
        result = summarise(data, columns)
        check_totals(
            result,
            expected_lsoas,
            expected_projects,
            filename,
        )
        result.to_csv(
            OUTPUT / f"{filename}.csv",
            index=False,
        )

    report = {
        "cornwall_lsoas": expected_lsoas,
        "projects_assigned_to_lsoas": expected_projects,
        "lsoas_with_at_least_one_project": int(
            data["projects_in_lsoa"].gt(0).sum()
        ),
        "lsoas_with_no_recorded_project": int(
            data["projects_in_lsoa"].eq(0).sum()
        ),
        "comparisons_created": list(comparisons),
        "method": (
            "Groups compare the number of project points per "
            "100 LSOAs and the percentage of LSOAs with at least "
            "one project. Decile 1 is the most deprived nationally. "
            "These are location measures, not access or benefit "
            "measures. The one project without an LSOA is excluded."
        ),
    }

    (OUTPUT / "equity_comparison_report.json").write_text(
        json.dumps(report, indent=2) + "\n",
        encoding="utf-8",
    )

    print(json.dumps(report, indent=2))
    print(f"Saved six comparisons in {OUTPUT}")


if __name__ == "__main__":
    main()