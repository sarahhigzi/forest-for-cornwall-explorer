# This script summarises the landscape information attached to
# planting projects. It helps me compare the settings where
# different projects were recorded, including their woodland context.

import json
from pathlib import Path

import pandas as pd


# Avoid the PyArrow-backed string operation that crashed the app
# on this Mac. This does not alter either input CSV.
pd.options.future.infer_string = False

ROOT = Path(__file__).resolve().parents[1]

PROJECTS_FILE = (
    ROOT
    / "data/processed/planting_with_woodland_proximity.csv"
)

TYPES_FILE = (
    ROOT
    / "outputs/progress_analysis/project_type_links.csv"
)

OUTPUT = ROOT / "outputs/landscape_profiles"

DISTANCE = "nearest_nfi_woodland_m"


def recorded_text(value):
    if pd.isna(value) or str(value).strip() == "":
        return "Not recorded"

    return str(value).strip()


def distance_band(value):
    if pd.isna(value):
        return "Distance not recorded"

    if value == 0:
        return "0 m — point touches or lies inside mapped woodland"

    if value <= 100:
        return "Over 0 to 100 m"

    if value <= 500:
        return "Over 100 to 500 m"

    if value <= 1000:
        return "Over 500 m to 1 km"

    return "Over 1 km"


def summarise(frame, group_columns):
    """
    Keep the denominator visible. A missing distance is excluded
    from the median and threshold counts, but remains a project
    in the overall group count.
    """
    return (
        frame.groupby(
            group_columns,
            as_index=False,
            dropna=False,
        )
        .agg(
            projects=("Planting Number", "nunique"),
            distances_recorded=(DISTANCE, "count"),
            median_distance_m=(DISTANCE, "median"),
            minimum_distance_m=(DISTANCE, "min"),
            maximum_distance_m=(DISTANCE, "max"),
            points_at_0m=(
                DISTANCE,
                lambda values: int(values.eq(0).sum()),
            ),
            points_within_500m=(
                DISTANCE,
                lambda values: int(values.le(500).sum()),
            ),
            points_within_1km=(
                DISTANCE,
                lambda values: int(values.le(1000).sum()),
            ),
        )
        .reset_index(drop=True)
    )


def save_table(table, name):
    path = OUTPUT / name

    table.to_csv(
        path,
        index=False,
        na_rep="",
    )

    print(f"Saved: {path}")


def main():
    for path in (PROJECTS_FILE, TYPES_FILE):
        if not path.exists():
            raise FileNotFoundError(
                f"Missing input: {path}"
            )

    OUTPUT.mkdir(
        parents=True,
        exist_ok=True,
    )

    projects = pd.read_csv(
        PROJECTS_FILE,
        low_memory=False,
        dtype={"Planting Number": str},
    )

    type_links = pd.read_csv(
        TYPES_FILE,
        low_memory=False,
        dtype={"Planting Number": str},
    )

    required_project_columns = [
        "Planting Number",
        DISTANCE,
        "management_id",
        "management_name",
        "urban_rural_flag",
    ]

    missing = [
        column
        for column in required_project_columns
        if column not in projects.columns
    ]

    if missing:
        raise ValueError(
            "Planting file is missing columns: "
            + ", ".join(missing)
        )

    if not {
        "Planting Number",
        "planting_type",
    }.issubset(type_links.columns):
        raise ValueError(
            "Stage 8 project_type_links.csv "
            "does not have the expected columns."
        )

    if projects["Planting Number"].duplicated().any():
        raise ValueError(
            "Stage 6 file contains duplicate project IDs."
        )

    if type_links.duplicated(
        ["Planting Number", "planting_type"]
    ).any():
        raise ValueError(
            "Stage 8 type links contain duplicate "
            "project–type pairs."
        )

    if not set(projects["Planting Number"]).issubset(
        set(type_links["Planting Number"])
    ):
        raise ValueError(
            "Some mapped projects have no Stage 8 "
            "planting-type link."
        )

    projects[DISTANCE] = pd.to_numeric(
        projects[DISTANCE],
        errors="coerce",
    )

    if projects[DISTANCE].lt(0).any():
        raise ValueError(
            "A woodland distance is negative."
        )

    projects["distance_band"] = (
        projects[DISTANCE].apply(distance_band)
    )

    band_order = [
        "0 m — point touches or lies inside mapped woodland",
        "Over 0 to 100 m",
        "Over 100 to 500 m",
        "Over 500 m to 1 km",
        "Over 1 km",
        "Distance not recorded",
    ]

    bands = (
        projects["distance_band"]
        .value_counts()
        .reindex(
            band_order,
            fill_value=0,
        )
        .rename_axis("distance_band")
        .reset_index(name="projects")
    )

    bands["percent_of_mapped_projects"] = (
        bands["projects"]
        / len(projects)
        * 100
    ).round(2)

    if bands["projects"].sum() != len(projects):
        raise AssertionError(
            "Distance bands do not reconcile "
            "to mapped projects."
        )

    # Keep catchment IDs as the grouping key. A displayed name
    # is useful, but names alone are not reliable identifiers.
    projects["management_id_label"] = (
        projects["management_id"].apply(
            recorded_text
        )
    )

    projects["management_label"] = (
        projects["management_name"].apply(
            recorded_text
        )
    )

    by_management = summarise(
        projects,
        [
            "management_id_label",
            "management_label",
        ],
    ).sort_values(
        "projects",
        ascending=False,
    )

    projects["rural_urban_label"] = (
        projects["urban_rural_flag"].apply(
            recorded_text
        )
    )

    by_rural_urban = summarise(
        projects,
        ["rural_urban_label"],
    ).sort_values(
        "projects",
        ascending=False,
    )

    # Merge type links only for the type comparison. This can
    # create several rows for one project when several types
    # were recorded; the other summaries remain one row per
    # mapped project.
    type_context = type_links[
        [
            "Planting Number",
            "planting_type",
        ]
    ].merge(
        projects[
            [
                "Planting Number",
                DISTANCE,
            ]
        ],
        on="Planting Number",
        how="inner",
        validate="many_to_one",
    )

    by_type = summarise(
        type_context,
        ["planting_type"],
    ).sort_values(
        "projects",
        ascending=False,
    )

    save_table(
        bands,
        "woodland_distance_bands.csv",
    )

    save_table(
        by_type,
        "woodland_distance_by_planting_type.csv",
    )

    save_table(
        by_management,
        "woodland_distance_by_management_catchment.csv",
    )

    save_table(
        by_rural_urban,
        "woodland_distance_by_rural_urban.csv",
    )

    report = {
        "mapped_projects": int(len(projects)),
        "distance_values_recorded": int(
            projects[DISTANCE].notna().sum()
        ),
        "distance_values_missing": int(
            projects[DISTANCE].isna().sum()
        ),
        "points_at_0m": int(
            projects[DISTANCE].eq(0).sum()
        ),
        "points_within_500m": int(
            projects[DISTANCE].le(500).sum()
        ),
        "points_within_1km": int(
            projects[DISTANCE].le(1000).sum()
        ),
        "median_distance_m": (
            float(projects[DISTANCE].median())
            if projects[DISTANCE].notna().any()
            else None
        ),
        "planting_type_incidence_rows_for_mapped_projects": int(
            len(type_context)
        ),
        "interpretation": (
            "Planting-type groups overlap when a project "
            "lists several types. Distances are measured "
            "from recorded points to NFI woodland polygons. "
            "They do not measure access, habitat connectivity "
            "or ecological outcomes."
        ),
    }

    report_path = (
        OUTPUT / "landscape_profiles_report.json"
    )

    report_path.write_text(
        json.dumps(
            report,
            indent=2,
        ),
        encoding="utf-8",
    )

    print(f"Saved: {report_path}")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()