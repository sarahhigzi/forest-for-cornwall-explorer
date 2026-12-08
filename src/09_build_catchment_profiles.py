# This script groups projects by their assigned water catchments
# and produces a summary for each area. That makes it easier to
# compare recorded planting across catchments.

import json
from pathlib import Path

import pandas as pd


# Avoid the PyArrow-backed string operation that crashed the app
# on this Mac. The source data is not changed.
pd.options.future.infer_string = False

ROOT = Path(__file__).resolve().parents[1]
INPUT = ROOT / "data/processed/planting_with_woodland_proximity.csv"
OUTPUT = ROOT / "outputs/catchment_profiles"

MEASURES = {
    "Number of Trees": "trees_recorded",
    "Gross Area (Ha)": "area_ha_recorded",
    "Hedgerow Planted (m)": "hedgerow_m_recorded",
}

LEVELS = {
    "management": {
        "id": "management_id",
        "name": "management_name",
        "status": "management_status",
    },
    "operational": {
        "id": "operational_id",
        "name": "operational_name",
        "status": "operational_status",
    },
    "river_waterbody": {
        "id": "river_waterbody_id",
        "name": "river_waterbody_name",
        "status": "river_waterbody_status",
    },
}


def recorded_sum(values):
    # Return missing if an entire group lacks this measurement.
    return values.sum(min_count=1)


def usable_text(value):
    if pd.isna(value):
        return None

    text = str(value).strip()
    return text if text else None


def prepare_assigned(projects, level, fields):
    id_field = fields["id"]
    name_field = fields["name"]
    status_field = fields["status"]

    assigned = projects.loc[
        projects[status_field].astype(str).eq("assigned")
    ].copy()

    assigned["catchment_id"] = assigned[id_field].apply(
        usable_text
    )

    if assigned["catchment_id"].isna().any():
        raise ValueError(
            f"{level}: an assigned project has no catchment ID."
        )

    assigned["catchment_name"] = assigned[name_field].apply(
        usable_text
    )

    assigned["catchment_label"] = assigned.apply(
        lambda row: (
            row["catchment_name"]
            if row["catchment_name"] is not None
            else f"ID {row['catchment_id']} (name not recorded)"
        ),
        axis=1,
    )

    return assigned


def profile_table(assigned):
    result = (
        assigned.groupby(
            "catchment_id",
            as_index=False,
            sort=True,
        )
        .agg(
            catchment_label=(
                "catchment_label",
                "first",
            ),
            projects=(
                "Planting Number",
                "nunique",
            ),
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
        .sort_values(
            ["projects", "catchment_id"],
            ascending=[False, True],
        )
        .reset_index(drop=True)
    )

    return result


def year_table(assigned):
    dated = assigned.dropna(
        subset=["Planting Year"]
    ).copy()

    dated["Planting Year"] = dated[
        "Planting Year"
    ].astype(int)

    result = (
        dated.groupby(
            [
                "catchment_id",
                "catchment_label",
                "Planting Year",
            ],
            as_index=False,
        )
        .agg(
            projects=(
                "Planting Number",
                "nunique",
            ),
            trees_recorded=(
                "Number of Trees",
                recorded_sum,
            ),
            area_ha_recorded=(
                "Gross Area (Ha)",
                recorded_sum,
            ),
            hedgerow_m_recorded=(
                "Hedgerow Planted (m)",
                recorded_sum,
            ),
        )
        .sort_values(
            [
                "catchment_id",
                "Planting Year",
            ]
        )
        .reset_index(drop=True)
    )

    return result


def main():
    if not INPUT.exists():
        raise FileNotFoundError(
            f"Missing {INPUT}. Run Stage 6 first."
        )

    OUTPUT.mkdir(
        parents=True,
        exist_ok=True,
    )

    projects = pd.read_csv(
        INPUT,
        low_memory=False,
        dtype={"Planting Number": str},
    )

    required = [
        "Planting Number",
        "Planting Year",
        *MEASURES,
    ]

    for fields in LEVELS.values():
        required.extend(fields.values())

    missing = [
        field
        for field in required
        if field not in projects.columns
    ]

    if missing:
        raise ValueError(
            "Missing columns: "
            + ", ".join(missing)
        )

    if projects["Planting Number"].duplicated().any():
        raise ValueError(
            "The input has duplicate Planting Numbers."
        )

    for column in ["Planting Year", *MEASURES]:
        projects[column] = pd.to_numeric(
            projects[column],
            errors="coerce",
        )

    report = {
        "input_mapped_projects": int(len(projects)),
        "levels": {},
        "interpretation": (
            "A project is counted once within each catchment "
            "level to which it was assigned. Catchments are "
            "identified by ID. An assigned catchment with no "
            "source name displays its ID. Missing numeric "
            "measurements are not imputed and recorded zeros "
            "are retained. No water outcome is inferred."
        ),
    }

    for level, fields in LEVELS.items():
        assigned = prepare_assigned(
            projects,
            level,
            fields,
        )

        profiles = profile_table(assigned)
        yearly = year_table(assigned)

        if profiles["projects"].sum() != len(assigned):
            raise AssertionError(
                f"{level}: catchment counts do not "
                "reconcile to assigned projects."
            )

        profiles_path = (
            OUTPUT / f"{level}_profiles.csv"
        )

        yearly_path = (
            OUTPUT / f"{level}_by_year.csv"
        )

        profiles.to_csv(
            profiles_path,
            index=False,
            na_rep="",
        )

        yearly.to_csv(
            yearly_path,
            index=False,
            na_rep="",
        )

        unassigned = projects.loc[
            ~projects[
                "Planting Number"
            ].isin(
                assigned["Planting Number"]
            ),
            [
                "Planting Number",
                fields["status"],
                fields["id"],
                fields["name"],
            ],
        ].copy()

        unassigned_path = (
            OUTPUT / f"{level}_unassigned.csv"
        )

        unassigned.to_csv(
            unassigned_path,
            index=False,
            na_rep="",
        )

        report["levels"][level] = {
            "assigned_projects": int(
                len(assigned)
            ),
            "unassigned_projects": int(
                len(unassigned)
            ),
            "distinct_catchment_ids": int(
                len(profiles)
            ),
            "assigned_projects_with_name_missing": int(
                assigned[
                    "catchment_name"
                ].isna().sum()
            ),
            "assigned_without_usable_year": int(
                assigned[
                    "Planting Year"
                ].isna().sum()
            ),
        }

        print(f"Saved: {profiles_path}")
        print(f"Saved: {yearly_path}")
        print(f"Saved: {unassigned_path}")

    report_path = (
        OUTPUT / "catchment_profiles_report.json"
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