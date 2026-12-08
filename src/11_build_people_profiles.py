# This script brings project records together with information
# about the people and places around them. It prepares summaries
# for comparing planting across different types of area.

import json
from pathlib import Path

import pandas as pd


# Use Python-backed strings in this environment to avoid the
# PyArrow crash seen in the Streamlit app.
pd.options.future.infer_string = False

ROOT = Path(__file__).resolve().parents[1]

LSOA_FILE = (
    ROOT / "data/processed/lsoa_context.csv"
)

PROJECT_FILE = (
    ROOT / "data/processed/planting_with_lsoa_context.csv"
)

OUTPUT = ROOT / "outputs/people_profiles"

PROFILE_COLUMNS = [
    "LSOA21CD",
    "LSOA21NM",
    "imd_decile",
    "income_decile",
    "employment_decile",
    "health_decile",
    "population_2024",
    "urban_rural_flag",
    "projects_in_lsoa",
]


def compare_areas(frame, groups):
    result = (
        frame.groupby(
            groups,
            as_index=False,
            dropna=False,
        )
        .agg(
            lsoas=("LSOA21CD", "nunique"),
            population_2024=(
                "population_2024",
                "sum",
            ),
            projects=(
                "projects_in_lsoa",
                "sum",
            ),
            lsoas_with_project=(
                "has_recorded_project",
                "sum",
            ),
            lsoas_without_project=(
                "has_recorded_project",
                lambda values: int(
                    (~values).sum()
                ),
            ),
        )
        .sort_values(groups)
        .reset_index(drop=True)
    )

    result["projects_per_10000_residents"] = (
        result["projects"]
        / result["population_2024"]
        * 10000
    ).round(2)

    result["percent_lsoas_with_project"] = (
        result["lsoas_with_project"]
        / result["lsoas"]
        * 100
    ).round(2)

    return result


def save_table(table, filename):
    path = OUTPUT / filename
    table.to_csv(
        path,
        index=False,
        na_rep="",
    )
    print(f"Saved: {path}")


def main():
    for path in (
        LSOA_FILE,
        PROJECT_FILE,
    ):
        if not path.exists():
            raise FileNotFoundError(
                f"Missing input: {path}. Run Stage 4 first."
            )

    OUTPUT.mkdir(
        parents=True,
        exist_ok=True,
    )

    lsoas = pd.read_csv(
        LSOA_FILE,
        low_memory=False,
        dtype={"LSOA21CD": str},
    )

    projects = pd.read_csv(
        PROJECT_FILE,
        low_memory=False,
        dtype={
            "Planting Number": str,
            "LSOA21CD": str,
        },
    )

    missing = [
        column
        for column in PROFILE_COLUMNS
        if column not in lsoas.columns
    ]

    if missing:
        raise ValueError(
            "LSOA context is missing: "
            + ", ".join(missing)
        )

    if not {
        "Planting Number",
        "LSOA21CD",
        "lsoa_status",
    }.issubset(projects.columns):
        raise ValueError(
            "Project context lacks its project ID, "
            "LSOA code or assignment status."
        )

    if lsoas["LSOA21CD"].duplicated().any():
        raise ValueError(
            "LSOA context contains duplicate codes."
        )

    if projects["Planting Number"].duplicated().any():
        raise ValueError(
            "Project context contains duplicate IDs."
        )

    for column in (
        "population_2024",
        "projects_in_lsoa",
        "imd_decile",
        "income_decile",
        "employment_decile",
        "health_decile",
    ):
        lsoas[column] = pd.to_numeric(
            lsoas[column],
            errors="coerce",
        )

    if lsoas["population_2024"].isna().any():
        raise ValueError(
            "Population is missing for an LSOA."
        )

    if lsoas["population_2024"].le(0).any():
        raise ValueError(
            "An LSOA has zero or negative population; "
            "the population rate cannot be calculated."
        )

    if lsoas["projects_in_lsoa"].isna().any():
        raise ValueError(
            "A project count is missing for an LSOA. "
            "Check Stage 4 before using zero."
        )

    if lsoas["projects_in_lsoa"].lt(0).any():
        raise ValueError(
            "An LSOA project count is negative."
        )

    if lsoas[
        "projects_in_lsoa"
    ].mod(1).ne(0).any():
        raise ValueError(
            "An LSOA project count is not a whole number."
        )

    if lsoas[
        [
            "imd_decile",
            "income_decile",
            "employment_decile",
            "health_decile",
        ]
    ].isna().any().any():
        raise ValueError(
            "A deprivation decile is missing. "
            "Check the Stage 4 join."
        )

    if lsoas["urban_rural_flag"].isna().any():
        raise ValueError(
            "Rural/urban context is missing "
            "for an LSOA."
        )

    # Verify the supplied LSOA counts against the individual
    # project assignments rather than assuming they are right.
    assigned = projects.loc[
        projects["lsoa_status"]
        .astype(str)
        .str.casefold()
        .eq("assigned")
    ].copy()

    if assigned["LSOA21CD"].isna().any():
        raise ValueError(
            "An assigned project has no LSOA code."
        )

    unknown_codes = (
        set(assigned["LSOA21CD"])
        - set(lsoas["LSOA21CD"])
    )

    if unknown_codes:
        raise ValueError(
            "Assigned projects use LSOA codes "
            "that are absent from the context file: "
            + ", ".join(
                sorted(unknown_codes)[:5]
            )
        )

    checked_counts = (
        assigned.groupby("LSOA21CD")
        ["Planting Number"]
        .nunique()
    )

    comparison = lsoas[
        ["LSOA21CD", "projects_in_lsoa"]
    ].copy()

    comparison["count_from_project_rows"] = (
        comparison["LSOA21CD"]
        .map(checked_counts)
        .fillna(0)
        .astype(int)
    )

    mismatches = comparison.loc[
        comparison["projects_in_lsoa"]
        != comparison["count_from_project_rows"]
    ]

    if not mismatches.empty:
        raise ValueError(
            f"{len(mismatches)} LSOA project counts "
            "do not match the project-level assignments."
        )

    lsoas["projects_in_lsoa"] = (
        lsoas["projects_in_lsoa"]
        .astype(int)
    )

    lsoas["has_recorded_project"] = (
        lsoas["projects_in_lsoa"].gt(0)
    )

    lsoas["projects_per_10000_residents"] = (
        lsoas["projects_in_lsoa"]
        / lsoas["population_2024"]
        * 10000
    ).round(2)

    profile = lsoas[
        PROFILE_COLUMNS
        + [
            "has_recorded_project",
            "projects_per_10000_residents",
        ]
    ].sort_values(
        "LSOA21CD"
    )

    by_imd = compare_areas(
        lsoas,
        ["imd_decile"],
    )

    by_rural_urban = compare_areas(
        lsoas,
        ["urban_rural_flag"],
    )

    by_imd_and_rural_urban = compare_areas(
        lsoas,
        [
            "imd_decile",
            "urban_rural_flag",
        ],
    )

    save_table(
        profile,
        "lsoa_project_population_profile.csv",
    )

    save_table(
        by_imd,
        "by_imd_population_rate.csv",
    )

    save_table(
        by_rural_urban,
        "by_rural_urban_population_rate.csv",
    )

    save_table(
        by_imd_and_rural_urban,
        "by_imd_and_rural_urban_population_rate.csv",
    )

    report = {
        "lsoas": int(len(lsoas)),
        "total_population_2024": int(
            lsoas["population_2024"].sum()
        ),
        "projects_assigned_to_lsoas": int(
            len(assigned)
        ),
        "projects_without_lsoa_assignment": int(
            len(projects) - len(assigned)
        ),
        "lsoas_with_project": int(
            lsoas["has_recorded_project"].sum()
        ),
        "lsoas_without_project": int(
            (~lsoas["has_recorded_project"]).sum()
        ),
        "count_reconciliation_passed": True,
        "interpretation": (
            "These are area-level project-location "
            "comparisons. Projects per 10,000 residents "
            "does not measure access, tree cover or "
            "individual benefit. LSOAs with zero projects "
            "remain in the denominator."
        ),
    }

    report_path = (
        OUTPUT / "people_profiles_report.json"
    )

    report_path.write_text(
        json.dumps(report, indent=2),
        encoding="utf-8",
    )

    print(f"Saved: {report_path}")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()