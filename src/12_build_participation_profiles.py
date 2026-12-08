# This script summarises recorded school and community
# involvement. It keeps missing answers visible so gaps in
# the records are counted separately from recorded "No" answers.

import json
from pathlib import Path

import pandas as pd


pd.options.future.infer_string = False

ROOT = Path(__file__).resolve().parents[1]
INPUT = ROOT / "data/processed/planting_all_audited.csv"
OUTPUT = ROOT / "outputs/participation_profiles"

INVOLVEMENT_FIELDS = {
    "school": "School Involvement?",
    "community": "Community Involvement?",
}

QUANTITY_FIELDS = {
    "schoolchildren": "Number Of Schoolchildren",
    "volunteers": "Number Of Volunteers",
    "volunteer_hours": "Volunteer Hours",
}


def clean_answer(value):
    if pd.isna(value):
        return "Not recorded"

    answer = str(value).strip().casefold()

    if answer in ("", "not recorded"):
        return "Not recorded"

    if answer == "yes":
        return "Yes"

    if answer == "no":
        return "No"

    raise ValueError(
        f"Unexpected involvement answer: {value!r}"
    )


def save_table(table, filename):
    path = OUTPUT / filename
    table.to_csv(path, index=False, na_rep="")
    print(f"Saved: {path}")


def main():
    if not INPUT.exists():
        raise FileNotFoundError(
            f"Missing {INPUT}. Run Stage 1 first."
        )

    projects = pd.read_csv(
        INPUT,
        low_memory=False,
        dtype={"Planting Number": str},
    )

    required = [
        "Planting Number",
        "Planting Year",
        *INVOLVEMENT_FIELDS.values(),
        *QUANTITY_FIELDS.values(),
    ]

    missing = [
        field for field in required
        if field not in projects.columns
    ]

    if missing:
        raise ValueError(
            "Audited data is missing: "
            + ", ".join(missing)
        )

    if projects["Planting Number"].duplicated().any():
        raise ValueError(
            "The audited file has duplicate project IDs."
        )

    projects["Planting Year"] = pd.to_numeric(
        projects["Planting Year"],
        errors="coerce",
    )

    projects["year_label"] = (
        projects["Planting Year"].apply(
            lambda year: (
                str(int(year))
                if pd.notna(year)
                else "Date not recorded"
            )
        )
    )

    for short_name, source_field in (
        INVOLVEMENT_FIELDS.items()
    ):
        projects[f"{short_name}_answer"] = (
            projects[source_field].apply(clean_answer)
        )

    for field in QUANTITY_FIELDS.values():
        projects[field] = pd.to_numeric(
            projects[field],
            errors="coerce",
        )

        if projects[field].lt(0).any():
            raise ValueError(
                f"{field} contains a negative value."
            )

    overall_rows = []
    yearly_rows = []

    for short_name in INVOLVEMENT_FIELDS:
        answer_field = f"{short_name}_answer"

        known_answers = projects[
            answer_field
        ].isin(["Yes", "No"]).sum()

        yes_count = projects[
            answer_field
        ].eq("Yes").sum()

        for answer in (
            "Yes",
            "No",
            "Not recorded",
        ):
            count = projects[
                answer_field
            ].eq(answer).sum()

            overall_rows.append(
                {
                    "involvement_type": short_name,
                    "recorded_answer": answer,
                    "projects": int(count),
                    "projects_with_yes_or_no_answer": int(
                        known_answers
                    ),
                    "yes_percent_of_recorded_answers": (
                        round(
                            yes_count
                            / known_answers
                            * 100,
                            2,
                        )
                        if answer == "Yes"
                        and known_answers > 0
                        else None
                    ),
                }
            )

        counts = (
            projects.groupby(
                [
                    "year_label",
                    answer_field,
                ],
                as_index=False,
            )
            .agg(
                projects=(
                    "Planting Number",
                    "nunique",
                )
            )
        )

        for _, row in counts.iterrows():
            yearly_rows.append(
                {
                    "year_label": row["year_label"],
                    "involvement_type": short_name,
                    "recorded_answer": row[
                        answer_field
                    ],
                    "projects": int(row["projects"]),
                }
            )

    overall = pd.DataFrame(overall_rows)

    by_year = (
        pd.DataFrame(yearly_rows)
        .sort_values(
            [
                "year_label",
                "involvement_type",
                "recorded_answer",
            ]
        )
        .reset_index(drop=True)
    )

    combinations = (
        projects.groupby(
            [
                "school_answer",
                "community_answer",
            ],
            as_index=False,
        )
        .agg(
            projects=(
                "Planting Number",
                "nunique",
            )
        )
        .sort_values(
            [
                "school_answer",
                "community_answer",
            ]
        )
    )

    quantity_rows = []

    for short_name, field in (
        QUANTITY_FIELDS.items()
    ):
        values = projects[field]

        quantity_rows.append(
            {
                "measurement": short_name,
                "source_column": field,
                "projects_with_value": int(
                    values.notna().sum()
                ),
                "projects_with_positive_value": int(
                    values.gt(0).sum()
                ),
                "projects_with_recorded_zero": int(
                    values.eq(0).sum()
                ),
                "sum_of_recorded_values": (
                    values.sum(min_count=1)
                ),
            }
        )

    quantities = pd.DataFrame(quantity_rows)

    school_review = projects.loc[
        projects["school_answer"].eq("Yes")
        & (
            projects[
                "Number Of Schoolchildren"
            ].isna()
            | projects[
                "Number Of Schoolchildren"
            ].eq(0)
        )
    ].copy()

    school_review["reason_for_review"] = (
        "School involvement is Yes, but the "
        "schoolchildren count is zero or missing"
    )

    community_review = projects.loc[
        projects["community_answer"].eq("Yes")
        & (
            projects[
                "Number Of Volunteers"
            ].isna()
            | projects[
                "Number Of Volunteers"
            ].eq(0)
            | projects[
                "Volunteer Hours"
            ].isna()
            | projects[
                "Volunteer Hours"
            ].eq(0)
        )
    ].copy()

    community_review["reason_for_review"] = (
        "Community involvement is Yes, but "
        "volunteers or volunteer hours are "
        "zero or missing"
    )

    review_columns = [
        "Planting Number",
        "year_label",
        "school_answer",
        "community_answer",
        "Number Of Schoolchildren",
        "Number Of Volunteers",
        "Volunteer Hours",
        "reason_for_review",
    ]

    review = (
        pd.concat(
            [
                school_review[review_columns],
                community_review[review_columns],
            ],
            ignore_index=True,
        )
        .drop_duplicates(
            subset=[
                "Planting Number",
                "reason_for_review",
            ]
        )
    )

    for short_name in INVOLVEMENT_FIELDS:
        total = overall.loc[
            overall["involvement_type"].eq(
                short_name
            ),
            "projects",
        ].sum()

        if total != len(projects):
            raise AssertionError(
                f"{short_name} answers do not "
                "reconcile to project records."
            )

    # All checks have passed; now create the output folder.
    OUTPUT.mkdir(parents=True, exist_ok=True)

    save_table(
        overall,
        "participation_overall.csv",
    )
    save_table(
        by_year,
        "participation_by_year.csv",
    )
    save_table(
        combinations,
        "school_community_combination.csv",
    )
    save_table(
        quantities,
        "recorded_participation_quantities.csv",
    )
    save_table(
        review,
        "participation_records_to_review.csv",
    )

    report = {
        "source_projects": int(len(projects)),
        "school_yes": int(
            projects["school_answer"].eq("Yes").sum()
        ),
        "school_no": int(
            projects["school_answer"].eq("No").sum()
        ),
        "school_not_recorded": int(
            projects["school_answer"]
            .eq("Not recorded")
            .sum()
        ),
        "community_yes": int(
            projects["community_answer"].eq("Yes").sum()
        ),
        "community_no": int(
            projects["community_answer"].eq("No").sum()
        ),
        "community_not_recorded": int(
            projects["community_answer"]
            .eq("Not recorded")
            .sum()
        ),
        "school_yes_with_zero_or_missing_count": int(
            len(school_review)
        ),
        "community_yes_with_zero_or_missing_volunteers_or_hours": int(
            len(community_review)
        ),
        "interpretation": (
            "Blank and Not recorded answers stay "
            "Not recorded. A Yes answer is retained "
            "even when a related quantity is zero or "
            "missing. The workbook does not contain "
            "consultation opinions."
        ),
    }

    report_path = (
        OUTPUT / "participation_profiles_report.json"
    )

    report_path.write_text(
        json.dumps(report, indent=2),
        encoding="utf-8",
    )

    print(f"Saved: {report_path}")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()