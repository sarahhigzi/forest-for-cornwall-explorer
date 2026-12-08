# This script brings together information about LSOAs, which are
# small areas used for official statistics. It links the boundaries
# to details like population, deprivation and rural or urban status.

from pathlib import Path
import json

import geopandas as gpd
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/raw"
PROCESSED = ROOT / "data/processed"
OUTPUTS = ROOT / "outputs/equity"

PLANTING_FILE = PROCESSED / "planting_with_catchments.csv"
BOUNDARY_FILE = (
    RAW / "boundaries/lsoa_2021"
    / "Lower_layer_Super_Output_Areas_December_2021_"
      "Boundaries_EW_BFC_V10_-672099234420024429.gpkg"
)
DEPRIVATION_FILE = (
    RAW / "deprivation"
    / "File_7_IoD2025_All_Ranks_Scores_Deciles_"
      "Population_Denominators.csv"
)
POPULATION_FILE = (
    RAW / "population/sapelsoasyoa20222024.xlsx"
)
RURAL_URBAN_FILE = (
    RAW / "rural_urban"
    / "Rural_Urban_Classification_(2021)_of_LSOAs_in_EW.csv"
)

IMD_COLUMNS = {
    "Index of Multiple Deprivation (IMD) Decile (where 1 is most deprived 10% of LSOAs)": "imd_decile",
    "Income Decile (where 1 is most deprived 10% of LSOAs)": "income_decile",
    "Employment Decile (where 1 is most deprived 10% of LSOAs)": "employment_decile",
    "Health Deprivation and Disability Decile (where 1 is most deprived 10% of LSOAs)": "health_decile",
}


def check_unique(frame, column, source):
    if frame[column].isna().any() or frame[column].duplicated().any():
        raise ValueError(
            f"{source} has missing or duplicate {column} values."
        )


def main():
    for path in [
        PLANTING_FILE,
        BOUNDARY_FILE,
        DEPRIVATION_FILE,
        POPULATION_FILE,
        RURAL_URBAN_FILE,
    ]:
        if not path.is_file():
            raise FileNotFoundError(f"Required file not found: {path}")

    # Use Cornwall Council LSOAs, identified in the deprivation file.
    iod = pd.read_csv(DEPRIVATION_FILE, dtype=str)
    iod.columns = iod.columns.str.strip()

    required_iod = [
        "LSOA code (2021)",
        "Local Authority District code (2024)",
        *IMD_COLUMNS.keys(),
    ]
    absent = set(required_iod) - set(iod.columns)
    if absent:
        raise ValueError(
            f"Deprivation file is missing columns: {sorted(absent)}"
        )

    iod = iod.loc[
        iod["Local Authority District code (2024)"]
        .eq("E06000052"),
        required_iod,
    ].copy()

    if iod.empty:
        raise ValueError(
            "No Cornwall LSOAs found under LAD code E06000052."
        )

    iod = iod.rename(
        columns={
            "LSOA code (2021)": "LSOA21CD",
            **IMD_COLUMNS,
        }
    )
    iod = iod.drop(
        columns=["Local Authority District code (2024)"]
    )
    check_unique(iod, "LSOA21CD", "Deprivation file")

    for column in IMD_COLUMNS.values():
        iod[column] = pd.to_numeric(
            iod[column], errors="coerce"
        ).astype("Int64")

        invalid = (
            iod[column].notna()
            & ~iod[column].between(1, 10)
        )
        if invalid.any():
            raise ValueError(
                f"Invalid values in {column}: "
                f"{int(invalid.sum())} rows"
            )

    # This ONS workbook has three title rows above its headers.
    population = pd.read_excel(
        POPULATION_FILE,
        sheet_name="Mid-2024 LSOA 2021",
        header=3,
        usecols=["LSOA 2021 Code", "Total"],
        dtype={"LSOA 2021 Code": str},
    )
    population = population.rename(
        columns={
            "LSOA 2021 Code": "LSOA21CD",
            "Total": "population_2024",
        }
    )
    population = population.loc[
        population["LSOA21CD"].isin(iod["LSOA21CD"])
    ].copy()
    check_unique(population, "LSOA21CD", "ONS population")
    population["population_2024"] = pd.to_numeric(
        population["population_2024"],
        errors="coerce",
    )

    rural = pd.read_csv(
        RURAL_URBAN_FILE,
        dtype=str,
        usecols=[
            "LSOA21CD",
            "RUC21CD",
            "RUC21NM",
            "Urban_rural_flag",
        ],
    )
    rural = rural.loc[
        rural["LSOA21CD"].isin(iod["LSOA21CD"])
    ].copy()
    check_unique(rural, "LSOA21CD", "Rural/urban file")
    rural = rural.rename(
        columns={
            "RUC21CD": "ruc21_code",
            "RUC21NM": "ruc21_name",
            "Urban_rural_flag": "urban_rural_flag",
        }
    )

    # The schema report identifies this GeoPackage as EPSG:27700.
    # The bounding box limits the initial read to southwest England.
    boundaries = gpd.read_file(
        BOUNDARY_FILE,
        layer="LSOA_2021_EW_BFC_V10",
        bbox=(110000, 0, 280000, 130000),
        columns=["LSOA21CD", "LSOA21NM", "geometry"],
    )
    if boundaries.crs is None:
        raise ValueError("LSOA boundaries have no CRS.")

    boundaries = boundaries.loc[
        boundaries["LSOA21CD"].isin(iod["LSOA21CD"])
    ].copy()
    check_unique(boundaries, "LSOA21CD", "LSOA boundaries")

    missing_boundaries = (
        set(iod["LSOA21CD"])
        - set(boundaries["LSOA21CD"])
    )
    if missing_boundaries:
        raise ValueError(
            f"{len(missing_boundaries)} Cornwall LSOAs have "
            "no boundary in the selected layer or bounding box."
        )

    context = (
        boundaries[
            ["LSOA21CD", "LSOA21NM", "geometry"]
        ]
        .merge(
            iod,
            on="LSOA21CD",
            how="left",
            validate="one_to_one",
        )
        .merge(
            population,
            on="LSOA21CD",
            how="left",
            validate="one_to_one",
        )
        .merge(
            rural,
            on="LSOA21CD",
            how="left",
            validate="one_to_one",
        )
    )

    planting = pd.read_csv(
        PLANTING_FILE,
        dtype={"Planting Number": str},
    )
    check_unique(
        planting, "Planting Number", "Planting file"
    )

    if planting[["Longitude", "Latitude"]].isna().any().any():
        raise ValueError("Planting file has missing coordinates.")

    points = gpd.GeoDataFrame(
        planting[["Planting Number"]].copy(),
        geometry=gpd.points_from_xy(
            planting["Longitude"],
            planting["Latitude"],
        ),
        crs="EPSG:4326",
    ).to_crs(context.crs)

    matches = gpd.sjoin(
        points,
        context[["LSOA21CD", "geometry"]],
        how="inner",
        predicate="intersects",
    )
    matches = matches.drop_duplicates(
        subset=["Planting Number", "LSOA21CD"]
    )

    match_counts = matches.groupby(
        "Planting Number"
    ).size()
    unique_matches = matches.loc[
        matches["Planting Number"]
        .map(match_counts)
        .eq(1),
        ["Planting Number", "LSOA21CD"],
    ].copy()
    ambiguous_ids = set(
        match_counts.loc[match_counts.gt(1)].index
    )

    planting = planting.merge(
        unique_matches,
        on="Planting Number",
        how="left",
        validate="one_to_one",
    )
    planting["lsoa_status"] = "Unassigned"
    planting.loc[
        planting["LSOA21CD"].notna(),
        "lsoa_status",
    ] = "Assigned"
    planting.loc[
        planting["Planting Number"].isin(ambiguous_ids),
        "lsoa_status",
    ] = "Ambiguous"

    attributes = pd.DataFrame(
        context.drop(columns="geometry")
    )
    planting = planting.merge(
        attributes,
        on="LSOA21CD",
        how="left",
        validate="many_to_one",
    )

    if len(planting) != len(points):
        raise AssertionError(
            "The LSOA join changed the planting row count."
        )

    # Zero here means no recorded project point in that LSOA.
    # It does not mean zero trees or zero potential benefit.
    project_counts = (
        planting.loc[planting["lsoa_status"].eq("Assigned")]
        .groupby("LSOA21CD")["Planting Number"]
        .nunique()
    )
    context["projects_in_lsoa"] = (
        context["LSOA21CD"]
        .map(project_counts)
        .fillna(0)
        .astype(int)
    )

    lsoa_table = pd.DataFrame(
        context.drop(columns="geometry")
    )

    by_decile = (
        lsoa_table.dropna(subset=["imd_decile"])
        .groupby("imd_decile")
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
        .sort_values("imd_decile")
    )

    report = {
        "cornwall_lsoas": int(len(context)),
        "planting_points": int(len(planting)),
        "assigned": int(
            planting["lsoa_status"].eq("Assigned").sum()
        ),
        "unassigned": int(
            planting["lsoa_status"].eq("Unassigned").sum()
        ),
        "ambiguous": int(
            planting["lsoa_status"].eq("Ambiguous").sum()
        ),
        "lsoas_missing_population_2024": int(
            context["population_2024"].isna().sum()
        ),
        "lsoas_missing_rural_urban": int(
            context["ruc21_name"].isna().sum()
        ),
        "lsoas_missing_imd_decile": int(
            context["imd_decile"].isna().sum()
        ),
        "interpretation": (
            "These are project-point locations within LSOAs, "
            "not estimates of access, exposure, causation, "
            "or individual wellbeing benefits. IMD deciles "
            "are national 2025 deciles; population is mid-2024."
        ),
    }

    PROCESSED.mkdir(parents=True, exist_ok=True)
    OUTPUTS.mkdir(parents=True, exist_ok=True)

    lsoa_table.to_csv(
        PROCESSED / "lsoa_context.csv",
        index=False,
    )
    planting.to_csv(
        PROCESSED / "planting_with_lsoa_context.csv",
        index=False,
    )
    by_decile.to_csv(
        OUTPUTS / "planting_by_imd_decile.csv",
        index=False,
    )
    (
        PROCESSED / "lsoa_context_report.json"
    ).write_text(
        json.dumps(report, indent=2) + "\n",
        encoding="utf-8",
    )

    print(json.dumps(report, indent=2))
    print("Saved LSOA context and IMD summary.")


if __name__ == "__main__":
    main()