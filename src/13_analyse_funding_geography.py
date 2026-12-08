# This script looks at where projects with different types of
# recorded funding support are located. It helps me compare
# how that support is spread across the areas in the study.

import json
from pathlib import Path

import pandas as pd


pd.options.future.infer_string = False

ROOT = Path(__file__).resolve().parents[1]

PROJECTS_FILE = (
    ROOT
    / "data/processed/planting_with_woodland_proximity.csv"
)

FUNDING_FILE = (
    ROOT
    / "outputs/progress_analysis/project_funding_links.csv"
)

LSOA_FILE = (
    ROOT
    / "data/processed/lsoa_context.csv"
)

OUTPUT = (
    ROOT
    / "outputs/funding_geography"
)


def save_table(table, filename):
    path = OUTPUT / filename

    table.to_csv(
        path,
        index=False,
        na_rep="",
    )

    print(f"Saved: {path}")


def prepare_label(value):
    if pd.isna(value) or str(value).strip() == "":
        return "Not recorded"

    return str(value).strip()


def count_by_group(frame, groups):
    return (
        frame.groupby(
            groups,
            as_index=False,
            dropna=False,
        )
        .agg(
            projects_listing_source=(
                "Planting Number",
                "nunique",
            )
        )
        .sort_values(groups)
        .reset_index(drop=True)
    )


def main():
    for path in (
        PROJECTS_FILE,
        FUNDING_FILE,
        LSOA_FILE,
    ):
        if not path.exists():
            raise FileNotFoundError(
                f"Missing input: {path}"
            )

    projects = pd.read_csv(
        PROJECTS_FILE,
        low_memory=False,
        dtype={
            "Planting Number": str,
            "LSOA21CD": str,
        },
    )

    funding = pd.read_csv(
        FUNDING_FILE,
        low_memory=False,
        dtype={"Planting Number": str},
    )

    lsoas = pd.read_csv(
        LSOA_FILE,
        low_memory=False,
        dtype={"LSOA21CD": str},
    )

    required_projects = [
        "Planting Number",
        "LSOA21CD",
        "lsoa_status",
        "management_id",
        "management_name",
    ]

    required_funding = [
        "Planting Number",
        "funding_source",
    ]

    required_lsoas = [
        "LSOA21CD",
        "imd_decile",
        "population_2024",
        "urban_rural_flag",
    ]

    for name, frame, required in [
        (
            "mapped projects",
            projects,
            required_projects,
        ),
        (
            "funding links",
            funding,
            required_funding,
        ),
        (
            "LSOA context",
            lsoas,
            required_lsoas,
        ),
    ]:
        missing = [
            field for field in required
            if field not in frame.columns
        ]

        if missing:
            raise ValueError(
                f"{name} is missing: "
                + ", ".join(missing)
            )

    if projects["Planting Number"].duplicated().any():
        raise ValueError(
            "Mapped projects contain duplicate IDs."
        )

    if lsoas["LSOA21CD"].duplicated().any():
        raise ValueError(
            "LSOA context contains duplicate codes."
        )

    if funding.duplicated(
        [
            "Planting Number",
            "funding_source",
        ]
    ).any():
        raise ValueError(
            "Funding links contain duplicate "
            "project–source pairs."
        )

    if not set(
        projects["Planting Number"]
    ).issubset(
        set(funding["Planting Number"])
    ):
        raise ValueError(
            "Some mapped projects have no Stage 8 "
            "funding-source link."
        )

    lsoas["imd_decile"] = pd.to_numeric(
        lsoas["imd_decile"],
        errors="coerce",
    )

    lsoas["population_2024"] = pd.to_numeric(
        lsoas["population_2024"],
        errors="coerce",
    )

    if lsoas[
        [
            "imd_decile",
            "population_2024",
            "urban_rural_flag",
        ]
    ].isna().any().any():
        raise ValueError(
            "An LSOA is missing a population, "
            "IMD decile or rural/urban label."
        )

    if lsoas["population_2024"].le(0).any():
        raise ValueError(
            "An LSOA has zero or negative population."
        )

    funding["funding_source"] = funding[
        "funding_source"
    ].apply(prepare_label)

    mapped_funding = projects[
        required_projects
    ].merge(
        funding[
            required_funding
        ],
        on="Planting Number",
        how="inner",
        validate="one_to_many",
    )

    mapped_funding["management_id_label"] = (
        mapped_funding[
            "management_id"
        ].apply(prepare_label)
    )

    mapped_funding["management_label"] = (
        mapped_funding.apply(
            lambda row: (
                prepare_label(
                    row["management_name"]
                )
                if prepare_label(
                    row["management_name"]
                ) != "Not recorded"
                else (
                    "ID "
                    + row[
                        "management_id_label"
                    ]
                )
            ),
            axis=1,
        )
    )

    by_management = count_by_group(
        mapped_funding,
        [
            "funding_source",
            "management_id_label",
            "management_label",
        ],
    )

    assigned = mapped_funding.loc[
        mapped_funding[
            "lsoa_status"
        ]
        .astype(str)
        .str.casefold()
        .eq("assigned")
    ].copy()

    if assigned["LSOA21CD"].isna().any():
        raise ValueError(
            "An assigned project has no LSOA code."
        )

    area_funding = assigned[
        [
            "Planting Number",
            "funding_source",
            "LSOA21CD",
        ]
    ].merge(
        lsoas[
            required_lsoas
        ],
        on="LSOA21CD",
        how="left",
        validate="many_to_one",
        indicator=True,
    )

    if not area_funding[
        "_merge"
    ].eq("both").all():
        raise ValueError(
            "Some assigned LSOA codes were "
            "not found in the area context."
        )

    area_funding = area_funding.drop(
        columns="_merge"
    )

    # Denominators use all Cornwall LSOAs in each area group,
    # including those with no project from a given funder.
    imd_denominators = (
        lsoas.groupby(
            "imd_decile",
            as_index=False,
        )
        .agg(
            lsoas=("LSOA21CD", "nunique"),
            population_2024=(
                "population_2024",
                "sum",
            ),
        )
    )

    rural_denominators = (
        lsoas.groupby(
            "urban_rural_flag",
            as_index=False,
        )
        .agg(
            lsoas=("LSOA21CD", "nunique"),
            population_2024=(
                "population_2024",
                "sum",
            ),
        )
    )

    by_imd = count_by_group(
        area_funding,
        [
            "funding_source",
            "imd_decile",
        ],
    ).merge(
        imd_denominators,
        on="imd_decile",
        how="left",
        validate="many_to_one",
    )

    by_rural = count_by_group(
        area_funding,
        [
            "funding_source",
            "urban_rural_flag",
        ],
    ).merge(
        rural_denominators,
        on="urban_rural_flag",
        how="left",
        validate="many_to_one",
    )

    for table in (by_imd, by_rural):
        table[
            "projects_per_10000_residents"
        ] = (
            table[
                "projects_listing_source"
            ]
            / table[
                "population_2024"
            ]
            * 10000
        ).round(2)

    # A distinct project total is supplied for each funding
    # source, because summing all funding categories can
    # double-count projects with several sources.
    source_totals = count_by_group(
        funding,
        ["funding_source"],
    )

    if (
        by_management[
            "projects_listing_source"
        ].sum()
        != len(mapped_funding)
    ):
        raise AssertionError(
            "Management catchment incidence "
            "does not reconcile."
        )

    if (
        by_imd[
            "projects_listing_source"
        ].sum()
        != len(area_funding)
    ):
        raise AssertionError(
            "LSOA funding incidence "
            "does not reconcile."
        )

    OUTPUT.mkdir(
        parents=True,
        exist_ok=True,
    )

    save_table(
        source_totals,
        "funding_source_project_counts.csv",
    )

    save_table(
        by_management,
        "funding_by_management_catchment.csv",
    )

    save_table(
        by_imd,
        "funding_by_imd_decile.csv",
    )

    save_table(
        by_rural,
        "funding_by_rural_urban.csv",
    )

    report = {
        "mapped_distinct_projects": int(
            len(projects)
        ),
        "mapped_project_funding_links": int(
            len(mapped_funding)
        ),
        "distinct_projects_assigned_to_lsoa": int(
            area_funding[
                "Planting Number"
            ].nunique()
        ),
        "assigned_project_funding_links": int(
            len(area_funding)
        ),
        "distinct_projects_without_lsoa_assignment": int(
            len(projects)
            - area_funding[
                "Planting Number"
            ].nunique()
        ),
        "interpretation": (
            "Funding is recorded as source labels, "
            "not amounts of money. A project with "
            "several sources appears under each source. "
            "Population rates describe the location "
            "of projects and do not measure individual "
            "benefit or public access."
        ),
    }

    report_path = (
        OUTPUT / "funding_geography_report.json"
    )

    report_path.write_text(
        json.dumps(report, indent=2),
        encoding="utf-8",
    )

    print(f"Saved: {report_path}")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()