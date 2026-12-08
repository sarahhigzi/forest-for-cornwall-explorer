# This script compares the environmental and community context
# of the planting records. It helps me look at the landscape
# around a project and the characteristics of its local area together.

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd


pd.options.future.infer_string = False

ROOT = Path(__file__).resolve().parents[1]
PROJECTS_FILE = (
    ROOT
    / "outputs/priority_habitat_proximity"
    / "planting_with_priority_habitat_proximity.csv"
)
LSOA_FILE = ROOT / "data/processed/lsoa_context.csv"
OUTPUT = ROOT / "outputs/landscape_communities"

PROJECT_ID = "Planting Number"
LSOA_ID = "LSOA21CD"
WOODLAND = "nearest_nfi_woodland_m"
HABITAT = "nearest_priority_habitat_m"


def clean_code(series: pd.Series) -> pd.Series:
    return series.astype("string").str.strip().replace("", pd.NA)


def rate_per_10k(counts: pd.Series, population: pd.Series) -> pd.Series:
    valid_population = population.where(population > 0)
    return (counts / valid_population * 10_000).round(2)


def summarise_groups(
    lsoas: pd.DataFrame,
    field: str,
) -> pd.DataFrame:
    summary = (
        lsoas.groupby(field, dropna=False)
        .agg(
            lsoas=(LSOA_ID, "nunique"),
            lsoas_with_projects=("project_count", lambda x: int(x.gt(0).sum())),
            population_2024=("population_2024", "sum"),
            project_points=("project_count", "sum"),
            woodland_within_500m=("woodland_within_500m", "sum"),
            habitat_within_500m=("habitat_within_500m", "sum"),
            both_within_500m=("both_within_500m", "sum"),
        )
        .reset_index()
    )

    summary["projects_per_10k_residents"] = rate_per_10k(
        summary["project_points"], summary["population_2024"]
    )
    summary["near_both_per_10k_residents"] = rate_per_10k(
        summary["both_within_500m"], summary["population_2024"]
    )

    # Undefined when no projects were recorded: leave blank in CSV.
    summary["percent_of_projects_near_both"] = (
        summary["both_within_500m"]
        / summary["project_points"].where(summary["project_points"] > 0)
        * 100
    ).round(1)

    return summary.sort_values(field, na_position="last")


def main() -> None:
    for path in (PROJECTS_FILE, LSOA_FILE):
        if not path.is_file():
            raise FileNotFoundError(f"Missing earlier-stage input: {path}")

    OUTPUT.mkdir(parents=True, exist_ok=True)

    projects = pd.read_csv(PROJECTS_FILE, low_memory=False)
    lsoas = pd.read_csv(LSOA_FILE, low_memory=False)

    required_projects = [PROJECT_ID, LSOA_ID, WOODLAND, HABITAT]
    required_lsoas = [
        LSOA_ID,
        "LSOA21NM",
        "imd_decile",
        "population_2024",
        "urban_rural_flag",
    ]
    missing_projects = [
        col for col in required_projects if col not in projects.columns
    ]
    missing_lsoas = [
        col for col in required_lsoas if col not in lsoas.columns
    ]
    if missing_projects or missing_lsoas:
        raise ValueError(
            f"Missing project fields: {missing_projects}; "
            f"missing LSOA fields: {missing_lsoas}"
        )

    if projects[PROJECT_ID].isna().any():
        raise ValueError("A planting project has no Planting Number.")
    if projects[PROJECT_ID].astype(str).duplicated().any():
        raise ValueError("Planting Number is not unique.")
    if lsoas[LSOA_ID].isna().any():
        raise ValueError("The LSOA context has a missing LSOA code.")
    if lsoas[LSOA_ID].astype(str).duplicated().any():
        raise ValueError("The LSOA context has duplicate LSOA codes.")

    projects[LSOA_ID] = clean_code(projects[LSOA_ID])
    lsoas[LSOA_ID] = clean_code(lsoas[LSOA_ID])

    for column in (WOODLAND, HABITAT):
        projects[column] = pd.to_numeric(projects[column], errors="coerce")
        if projects[column].isna().any():
            raise ValueError(f"{column} has missing distances.")
        if projects[column].lt(0).any():
            raise ValueError(f"{column} has negative distances.")

    lsoas["population_2024"] = pd.to_numeric(
        lsoas["population_2024"], errors="coerce"
    )
    if lsoas["population_2024"].isna().any():
        raise ValueError("Some LSOAs have missing population.")
    if lsoas["population_2024"].le(0).any():
        raise ValueError("Some LSOAs have zero or negative population.")

    known_codes = set(lsoas[LSOA_ID].dropna())
    assigned = projects[LSOA_ID].isin(known_codes)
    unmatched = projects[~assigned].copy()
    assigned_projects = projects[assigned].copy()

    assigned_projects["woodland_within_500m"] = (
        assigned_projects[WOODLAND].le(500)
    )
    assigned_projects["habitat_within_500m"] = (
        assigned_projects[HABITAT].le(500)
    )
    assigned_projects["both_within_500m"] = (
        assigned_projects["woodland_within_500m"]
        & assigned_projects["habitat_within_500m"]
    )

    project_counts = (
        assigned_projects.groupby(LSOA_ID)
        .agg(
            project_count=(PROJECT_ID, "nunique"),
            woodland_within_500m=("woodland_within_500m", "sum"),
            habitat_within_500m=("habitat_within_500m", "sum"),
            both_within_500m=("both_within_500m", "sum"),
            median_woodland_distance_m=(WOODLAND, "median"),
            median_habitat_distance_m=(HABITAT, "median"),
        )
        .reset_index()
    )

    result = lsoas.merge(
        project_counts,
        on=LSOA_ID,
        how="left",
        validate="one_to_one",
    )

    count_columns = [
        "project_count",
        "woodland_within_500m",
        "habitat_within_500m",
        "both_within_500m",
    ]
    for column in count_columns:
        result[column] = result[column].fillna(0).astype(int)

    # A distance median is undefined in an LSOA with zero projects.
    # Do not fill those median cells with zero.
    result["projects_per_10k_residents"] = rate_per_10k(
        result["project_count"], result["population_2024"]
    )
    result["near_both_per_10k_residents"] = rate_per_10k(
        result["both_within_500m"], result["population_2024"]
    )

    result["imd_decile"] = pd.to_numeric(
        result["imd_decile"], errors="coerce"
    ).astype("Int64")

    invalid_deciles = (
        result["imd_decile"].notna()
        & ~result["imd_decile"].between(1, 10)
    )
    if invalid_deciles.any():
        raise ValueError(
            f"{int(invalid_deciles.sum())} LSOAs have IMD deciles "
            "outside 1–10."
        )

    result["urban_rural_flag"] = (
        result["urban_rural_flag"]
        .astype("string")
        .str.strip()
        .replace("", pd.NA)
        .fillna("Not recorded")
    )

    lsoa_path = OUTPUT / "landscape_context_by_lsoa.csv"
    result.to_csv(lsoa_path, index=False)

    by_deprivation = summarise_groups(result, "imd_decile")
    deprivation_path = OUTPUT / "landscape_context_by_imd_decile.csv"
    by_deprivation.to_csv(deprivation_path, index=False)

    by_rural_urban = summarise_groups(result, "urban_rural_flag")
    rural_path = OUTPUT / "landscape_context_by_rural_urban.csv"
    by_rural_urban.to_csv(rural_path, index=False)

    unmatched_path = OUTPUT / "projects_without_lsoa_match.csv"
    unmatched[
        [PROJECT_ID, LSOA_ID, WOODLAND, HABITAT]
    ].to_csv(unmatched_path, index=False)

    checks = {
        "all_lsoas_retained": len(result) == len(lsoas),
        "assigned_plus_unmatched_equals_all_projects": (
            len(assigned_projects) + len(unmatched) == len(projects)
        ),
        "lsoa_project_counts_equal_assigned_projects": (
            int(result["project_count"].sum()) == len(assigned_projects)
        ),
        "imd_groups_equal_lsoa_counts": (
            int(by_deprivation["project_points"].sum())
            == len(assigned_projects)
        ),
        "rural_groups_equal_lsoa_counts": (
            int(by_rural_urban["project_points"].sum())
            == len(assigned_projects)
        ),
    }
    if not all(checks.values()):
        raise RuntimeError(f"Stage 18 reconciliation failed: {checks}")

    report = {
        "stage": 18,
        "all_mappable_projects": int(len(projects)),
        "projects_assigned_to_cornwall_lsoa": int(len(assigned_projects)),
        "projects_without_cornwall_lsoa_match": int(len(unmatched)),
        "cornwall_lsoas": int(len(result)),
        "lsoas_with_at_least_one_project": int(
            result["project_count"].gt(0).sum()
        ),
        "lsoas_with_zero_projects": int(
            result["project_count"].eq(0).sum()
        ),
        "checks": checks,
        "interpretation": (
            "LSOA-level population and deprivation describe areas, not "
            "individual participants or access. Proximity to woodland "
            "and habitat does not establish ecological benefit."
        ),
    }

    report_path = OUTPUT / "landscape_communities_report.json"
    report_path.write_text(
        json.dumps(report, indent=2),
        encoding="utf-8",
    )

    print(json.dumps(report, indent=2))
    print(f"Saved: {lsoa_path}")
    print(f"Saved: {deprivation_path}")
    print(f"Saved: {rural_path}")
    print(f"Saved: {unmatched_path}")
    print(f"Saved: {report_path}")


if __name__ == "__main__":
    main()