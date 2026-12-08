# This is where I clean the original Forest for Cornwall records.
# I check project IDs, dates, quantities and coordinates, and flag
# which records can be used for maps or year-by-year comparisons.
# I keep missing answers separate from genuine zeros.

from pathlib import Path
import json

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
INPUT = (
    ROOT / "data/raw/planting"
    / "Forest for Cornwall Total Planting Data May 2026.xlsx"
)
PROCESSED = ROOT / "data/processed"
DELIVERY = ROOT / "outputs/delivery"

METRICS = {
    "Number of Trees": "trees",
    "Gross Area (Ha)": "area_ha",
    "Hedgerow Planted (m)": "hedgerow_m",
}

REQUIRED = [
    "Planting Number",
    "Latitude",
    "Longitude",
    "Eastings",
    "Northings",
    "Date Planted",
    "Woodland Type",
    "Funding Support",
    *METRICS,
]


def label_missing(series):
    """Label a missing text answer without guessing its meaning."""
    values = series.astype("string").str.strip()
    return values.mask(values.isna() | values.eq(""), "Not recorded")


def summary(frame, column):
    result = (
        frame.groupby(column, dropna=False)
        .agg(
            projects=("Planting Number", "nunique"),
            **{
                label: (source, "sum")
                for source, label in METRICS.items()
            },
        )
        .reset_index()
    )
    return result.sort_values("projects", ascending=False)


def save_csv(frame, path):
    frame.to_csv(
        path,
        index=False,
        date_format="%Y-%m-%d",
        na_rep="",
    )


def main():
    if not INPUT.is_file():
        raise FileNotFoundError(f"Workbook not found: {INPUT}")

    # The workbook's second row contains the column names.
    df = pd.read_excel(
        INPUT,
        sheet_name="Planting_2026_05_28",
        header=1,
    )
    df.columns = df.columns.astype(str).str.strip()
    df = df.dropna(how="all").copy()

    missing_columns = sorted(set(REQUIRED) - set(df.columns))
    if missing_columns:
        raise ValueError(
            f"Workbook columns missing: {missing_columns}"
        )

    df["Planting Number"] = (
        df["Planting Number"].astype("string").str.strip()
    )
    ids = df["Planting Number"]

    if ids.isna().any() or ids.eq("").any() or ids.duplicated().any():
        raise ValueError(
            "Planting Number has missing or duplicate values."
        )

    for column in [
        "Latitude",
        "Longitude",
        "Eastings",
        "Northings",
        *METRICS,
    ]:
        df[column] = pd.to_numeric(df[column], errors="coerce")

    original_date = df["Date Planted"]
    date_missing = (
        original_date.isna()
        | original_date.astype("string").str.strip().eq("")
    ).fillna(True)

    parsed_date = pd.to_datetime(
        original_date,
        errors="coerce",
    )
    df["Date Planted"] = parsed_date
    df["Planting Year"] = parsed_date.dt.year.astype("Int64")
    df["date_missing_in_source"] = date_missing
    df["date_unparseable"] = parsed_date.isna() & ~date_missing

    valid_latlon = (
        df["Latitude"].between(49.8, 50.95)
        & df["Longitude"].between(-5.8, -4.0)
    )
    valid_grid = (
        df["Eastings"].gt(0)
        & df["Northings"].gt(0)
    )
    df["coordinate_issue"] = ~(valid_latlon & valid_grid)

    df["negative_quantity_issue"] = (
        df[list(METRICS)].lt(0).any(axis=1)
    )
    df["zero_trees_with_other_activity_review"] = (
        df["Number of Trees"].eq(0)
        & (
            df["Gross Area (Ha)"].gt(0)
            | df["Hedgerow Planted (m)"].gt(0)
        )
    )

    # These fields are categories. A blank response is unknown,
    # even if another count on the row happens to be zero.
    category_fields = [
        "Woodland Type",
        "Funding Support",
        "School Involvement?",
        "Community Involvement?",
        "Trees Provided By Woodland Trust?",
    ]
    for column in category_fields:
        if column in df.columns:
            df[column] = label_missing(df[column])

    PROCESSED.mkdir(parents=True, exist_ok=True)
    DELIVERY.mkdir(parents=True, exist_ok=True)

    save_csv(df, PROCESSED / "planting_all_audited.csv")

    issue_columns = [
        "coordinate_issue",
        "date_missing_in_source",
        "date_unparseable",
        "negative_quantity_issue",
        "zero_trees_with_other_activity_review",
    ]
    flagged = df.loc[df[issue_columns].any(axis=1)].copy()
    save_csv(
        flagged,
        PROCESSED / "planting_records_to_review.csv",
    )

    spatial = df.loc[~df["coordinate_issue"]].copy()
    save_csv(
        spatial,
        PROCESSED / "planting_spatial_valid.csv",
    )

    dated = df.loc[df["Planting Year"].notna()].copy()
    save_csv(
        dated,
        PROCESSED / "planting_year_valid.csv",
    )

    save_csv(
        summary(dated, "Planting Year"),
        DELIVERY / "by_year.csv",
    )
    save_csv(
        summary(df, "Funding Support"),
        DELIVERY / "by_funding.csv",
    )

    for column, filename in [
        (
            "Community Involvement?",
            "by_community_involvement.csv",
        ),
        (
            "School Involvement?",
            "by_school_involvement.csv",
        ),
    ]:
        if column in df.columns:
            save_csv(summary(df, column), DELIVERY / filename)

    # Multi-type projects appear once under each listed type.
    # The totals in this particular table therefore overlap.
    type_rows = df[
        ["Planting Number", "Woodland Type", *METRICS]
    ].copy()
    type_rows["Woodland Type"] = (
        type_rows["Woodland Type"].str.split(";")
    )
    type_rows = type_rows.explode("Woodland Type")
    type_rows["Woodland Type"] = label_missing(
        type_rows["Woodland Type"]
    )
    save_csv(
        summary(type_rows, "Woodland Type"),
        DELIVERY / "by_planting_type_overlapping.csv",
    )

    report = {
        "source_records": int(len(df)),
        "unique_projects": int(ids.nunique()),
        "spatial_eligible": int(len(spatial)),
        "spatial_excluded": int(df["coordinate_issue"].sum()),
        "year_eligible": int(len(dated)),
        "year_excluded": int(df["Planting Year"].isna().sum()),
        "dates_blank_in_workbook": int(date_missing.sum()),
        "dates_present_but_unparseable": int(
            df["date_unparseable"].sum()
        ),
        "negative_quantity_rows": int(
            df["negative_quantity_issue"].sum()
        ),
        "zero_trees_with_other_activity_for_review": int(
            df["zero_trees_with_other_activity_review"].sum()
        ),
        "not_recorded_by_field": {
            column: int(df[column].eq("Not recorded").sum())
            for column in category_fields
            if column in df.columns
        },
        "notes": (
            "Unknown category answers are labelled Not recorded. "
            "Missing dates and numeric measurements are not imputed. "
            "Recorded zeros are retained. Spatial analysis excludes "
            "points with invalid coordinates; year analysis excludes "
            "records without a parseable date. Planting-type totals "
            "overlap when a project lists several types."
        ),
    }

    (PROCESSED / "preprocessing_report.json").write_text(
        json.dumps(report, indent=2) + "\n",
        encoding="utf-8",
    )

    print(json.dumps(report, indent=2))
    print("Saved prepared data and delivery summaries.")


if __name__ == "__main__":
    main()