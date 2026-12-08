# This script summarises what the programme has delivered over
# time. It groups the planting records by year so I can compare
# measures such as project counts, tree totals and hedgerow length.

import json
from pathlib import Path

import pandas as pd


# Avoid the PyArrow-backed string operation that crashed the app
# on this Mac. This does not change the CSV data.
pd.options.future.infer_string = False

ROOT = Path(__file__).resolve().parents[1]
INPUT = ROOT / "data/processed/planting_all_audited.csv"
OUTPUT = ROOT / "outputs/progress_analysis"

REQUIRED = [
    "Planting Number",
    "Planting Year",
    "Woodland Type",
    "Funding Support",
    "Number of Trees",
    "Gross Area (Ha)",
    "Hedgerow Planted (m)",
]


def labels_from_cell(value):
    """
    Return the distinct semicolon-separated answers in one cell.

    Blank is genuinely unknown and is labelled Not recorded.
    An answer repeated within one cell counts only once.
    """
    if pd.isna(value) or str(value).strip() == "":
        return ["Not recorded"]

    labels = [
        item.strip()
        for item in str(value).split(";")
        if item.strip()
    ]

    return list(dict.fromkeys(labels)) or ["Not recorded"]


def make_links(frame, source_column, label_column):
    """
    One row per project and distinct recorded label.

    A project with two labels has two incidence rows. These
    rows must not be summed to claim two separate projects.
    """
    rows = []

    for _, project in frame.iterrows():
        for label in labels_from_cell(project[source_column]):
            rows.append(
                {
                    "Planting Number": project["Planting Number"],
                    "year_label": project["year_label"],
                    label_column: label,
                }
            )

    links = pd.DataFrame(rows)
    links = links.drop_duplicates(
        subset=["Planting Number", label_column]
    )

    return links.sort_values(
        ["year_label", label_column, "Planting Number"]
    ).reset_index(drop=True)


def incidence_by_year(links, label_column):
    return (
        links.groupby(
            ["year_label", label_column],
            as_index=False,
        )
        .agg(projects_listing_label=("Planting Number", "nunique"))
        .sort_values(["year_label", label_column])
        .reset_index(drop=True)
    )


def recorded_sum(series):
    # An entirely missing group remains missing, rather than
    # being reported as an observed zero.
    return series.sum(min_count=1)


def main():
    if not INPUT.exists():
        raise FileNotFoundError(
            f"Missing {INPUT}. Run src/01_build_foundation.py first."
        )

    OUTPUT.mkdir(parents=True, exist_ok=True)

    projects = pd.read_csv(
        INPUT,
        low_memory=False,
        dtype={"Planting Number": str},
    )

    missing_columns = [
        column for column in REQUIRED
        if column not in projects.columns
    ]
    if missing_columns:
        raise ValueError(
            "Audited file is missing columns: "
            + ", ".join(missing_columns)
        )

    if projects["Planting Number"].isna().any():
        raise ValueError("Some projects have no Planting Number.")

    if projects["Planting Number"].duplicated().any():
        raise ValueError(
            "Planting Number must be unique in the audited data."
        )

    for column in (
        "Planting Year",
        "Number of Trees",
        "Gross Area (Ha)",
        "Hedgerow Planted (m)",
    ):
        projects[column] = pd.to_numeric(
            projects[column],
            errors="coerce",
        )

    projects["year_label"] = projects["Planting Year"].apply(
        lambda year: (
            str(int(year))
            if pd.notna(year)
            else "Date not recorded"
        )
    )

    # Yearly totals use each dated project once.
    dated = projects.dropna(subset=["Planting Year"]).copy()
    dated["Planting Year"] = dated["Planting Year"].astype(int)

    by_year = (
        dated.groupby("Planting Year", as_index=False)
        .agg(
            projects=("Planting Number", "nunique"),
            trees_recorded=(
                "Number of Trees",
                recorded_sum,
            ),
            trees_values_present=(
                "Number of Trees",
                "count",
            ),
            area_ha_recorded=(
                "Gross Area (Ha)",
                recorded_sum,
            ),
            area_values_present=(
                "Gross Area (Ha)",
                "count",
            ),
            hedgerow_m_recorded=(
                "Hedgerow Planted (m)",
                recorded_sum,
            ),
            hedgerow_values_present=(
                "Hedgerow Planted (m)",
                "count",
            ),
        )
        .sort_values("Planting Year")
        .reset_index(drop=True)
    )

    # A cumulative recorded total is meaningful only when each
    # year's value is known. No missing measurement is filled
    # in the underlying project records.
    for measure, cumulative_name in [
        ("trees_recorded", "cumulative_recorded_trees"),
        ("area_ha_recorded", "cumulative_recorded_area_ha"),
        ("hedgerow_m_recorded", "cumulative_recorded_hedgerow_m"),
    ]:
        by_year[cumulative_name] = by_year[measure].cumsum()

    types = make_links(
        projects,
        "Woodland Type",
        "planting_type",
    )

    funding = make_links(
        projects,
        "Funding Support",
        "funding_source",
    )

    type_year = incidence_by_year(
        types,
        "planting_type",
    )

    funding_year = incidence_by_year(
        funding,
        "funding_source",
    )

    type_overall = (
        types.groupby("planting_type", as_index=False)
        .agg(
            projects_listing_type=(
                "Planting Number",
                "nunique",
            )
        )
        .sort_values(
            "projects_listing_type",
            ascending=False,
        )
        .reset_index(drop=True)
    )

    funding_overall = (
        funding.groupby("funding_source", as_index=False)
        .agg(
            projects_listing_source=(
                "Planting Number",
                "nunique",
            )
        )
        .sort_values(
            "projects_listing_source",
            ascending=False,
        )
        .reset_index(drop=True)
    )

    # Every project must have at least one type and funding
    # incidence row, including the Not recorded category.
    if types["Planting Number"].nunique() != len(projects):
        raise AssertionError("Type incidence lost a project.")

    if funding["Planting Number"].nunique() != len(projects):
        raise AssertionError("Funding incidence lost a project.")

    files = {
        "by_year_cumulative.csv": by_year,
        "planting_type_by_year.csv": type_year,
        "funding_by_year.csv": funding_year,
        "planting_type_overall.csv": type_overall,
        "funding_overall.csv": funding_overall,
        "project_type_links.csv": types,
        "project_funding_links.csv": funding,
    }

    for filename, table in files.items():
        table.to_csv(
            OUTPUT / filename,
            index=False,
            na_rep="",
        )
        print(f"Saved: {OUTPUT / filename}")

    report = {
        "source_projects": int(len(projects)),
        "dated_projects": int(len(dated)),
        "projects_without_usable_year": int(
            len(projects) - len(dated)
        ),
        "type_incidence_rows": int(len(types)),
        "funding_incidence_rows": int(len(funding)),
        "projects_listing_multiple_types": int(
            types.groupby("Planting Number")
            .size()
            .gt(1)
            .sum()
        ),
        "projects_listing_multiple_funding_sources": int(
            funding.groupby("Planting Number")
            .size()
            .gt(1)
            .sum()
        ),
        "type_not_recorded_projects": int(
            types.loc[
                types["planting_type"] == "Not recorded",
                "Planting Number",
            ].nunique()
        ),
        "funding_not_recorded_projects": int(
            funding.loc[
                funding["funding_source"] == "Not recorded",
                "Planting Number",
            ].nunique()
        ),
        "interpretation": (
            "Yearly totals count each dated project once. "
            "Type and funding tables count label incidence: "
            "a multi-label project appears once under each listed "
            "label, so adding categories can exceed the number of "
            "distinct projects. Missing numeric measurements are "
            "not imputed; observed zeros remain zeros."
        ),
    }

    report_path = OUTPUT / "progress_analysis_report.json"
    report_path.write_text(
        json.dumps(report, indent=2),
        encoding="utf-8",
    )

    print(f"Saved: {report_path}")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()