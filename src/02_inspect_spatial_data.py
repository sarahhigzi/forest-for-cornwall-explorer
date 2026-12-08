# This script checks the map datasets before I use them. It looks
# at what each layer contains and how its coordinates are stored
# so I know what I am working with before joining layers together.

from pathlib import Path
import csv
import sqlite3
import zipfile

from openpyxl import load_workbook


PROJECT = Path(__file__).resolve().parents[1]
RAW = PROJECT / "data" / "raw"
REPORT = PROJECT / "data" / "processed" / "dataset_schema_report.txt"


# Each entry connects a source folder to a dissertation subquestion.
SOURCES = {
    "Planting projects": {
        "folder": "planting",
        "question": "Delivery, investment and project locations",
    },
    "Management catchments": {
        "folder": "catchments/management",
        "question": "Planting distribution across management catchments",
    },
    "Operational catchments": {
        "folder": "catchments/operational",
        "question": "Planting distribution across operational catchments",
    },
    "River waterbody catchments": {
        "folder": "catchments/river_waterbody",
        "question": "Planting in relation to river waterbody catchments",
    },
    "River basin districts": {
        "folder": "catchments/river_basin_district",
        "question": "Broader river basin context",
    },
    "National Forest Inventory": {
        "folder": "woodland/nfi",
        "question": "Existing woodland and potential connectivity",
    },
    "Trees outside woodland": {
        "folder": "woodland/trees_outside_woodland",
        "question": "Trees in the wider landscape beyond woodland",
    },
    "Priority habitats": {
        "folder": "habitats",
        "question": "Existing habitats and potential nature recovery",
    },
    "Deprivation": {
        "folder": "deprivation",
        "question": "Socioeconomic context and environmental equity",
    },
    "LSOA boundaries": {
        "folder": "boundaries/lsoa_2021",
        "question": "Small-area geography for community analysis",
    },
    "Population": {
        "folder": "population",
        "question": "Population near planting projects",
    },
    "Rural and urban classification": {
        "folder": "rural_urban",
        "question": "Differences between rural and urban communities",
    },
    "Public rights of way": {
        "folder": "access/public_rights_of_way",
        "question": "Potential proximity to walking routes",
    },
    "Accessible greenspace": {
        "folder": "access/greenspace",
        "question": "Existing access to green space",
    },
}


def inspect_geopackage(path):
    """Read GeoPackage metadata without loading all its geometries."""
    lines = []

    try:
        connection = sqlite3.connect(
            f"file:{path.resolve()}?mode=ro",
            uri=True,
        )

        layers = connection.execute(
            """
            SELECT table_name, data_type, identifier, srs_id
            FROM gpkg_contents
            ORDER BY table_name
            """
        ).fetchall()

        if not layers:
            lines.append("  No layers found in gpkg_contents.")

        for table_name, data_type, identifier, srs_id in layers:
            lines.append(f"  Layer: {table_name}")
            lines.append(f"  Data type: {data_type}")
            lines.append(f"  Identifier: {identifier}")
            lines.append(f"  CRS code: {srs_id}")

            # Escape a quoted SQLite table name before inspecting it.
            safe_table = table_name.replace('"', '""')

            fields = connection.execute(
                f'PRAGMA table_info("{safe_table}")'
            ).fetchall()

            field_names = [field[1] for field in fields]

            lines.append(
                "  Fields: " + ", ".join(field_names)
            )

        connection.close()

    except (sqlite3.Error, OSError) as error:
        lines.append(
            f"  Could not inspect GeoPackage: {error}"
        )

    return lines


def inspect_csv(path):
    """Read headings only; do not load the entire CSV."""
    try:
        with path.open(
            "r",
            encoding="utf-8-sig",
            errors="replace",
            newline="",
        ) as file:
            headings = next(csv.reader(file))

        return [
            "  Fields: " + ", ".join(headings)
        ]

    except (OSError, StopIteration) as error:
        return [
            f"  Could not read CSV headings: {error}"
        ]


def inspect_workbook(path):
    """Show sheet names and first rows to locate real headings."""
    lines = []

    try:
        workbook = load_workbook(
            path,
            read_only=True,
            data_only=True,
        )

        for sheet in workbook:
            lines.append(
                f"  Sheet: {sheet.title}"
            )
            lines.append(
                f"  Approximate rows: {sheet.max_row}"
            )
            lines.append(
                f"  Approximate columns: {sheet.max_column}"
            )

            # Some official workbooks have introductory notes.
            # We show the first rows instead of assuming row 1
            # contains the column headings.
            for row_number, row in enumerate(
                sheet.iter_rows(
                    min_row=1,
                    max_row=min(sheet.max_row, 5),
                    max_col=min(sheet.max_column, 18),
                    values_only=True,
                ),
                start=1,
            ):
                displayed = [
                    str(value)[:65]
                    if value is not None
                    else ""
                    for value in row
                ]

                lines.append(
                    f"    Row {row_number}: "
                    + " | ".join(displayed)
                )

        workbook.close()

    except (
        OSError,
        ValueError,
        zipfile.BadZipFile,
    ) as error:
        lines.append(
            f"  Could not inspect workbook: {error}"
        )

    return lines


def inspect_zip(path):
    """Check the ZIP structure and list its first 25 files."""
    try:
        with zipfile.ZipFile(path) as archive:
            members = [
                name
                for name in archive.namelist()
                if not name.endswith("/")
                and not name.startswith("__MACOSX/")
            ]

        lines = [
            f"  Files inside ZIP: {len(members)}"
        ]

        lines.extend(
            f"    {name}"
            for name in members[:25]
        )

        if len(members) > 25:
            lines.append(
                f"    ... and {len(members) - 25} more"
            )

        return lines

    except (zipfile.BadZipFile, OSError) as error:
        return [
            f"  Cannot inspect ZIP: {error}"
        ]


def inspect_shapefile(path):
    """Check whether the essential companion files are present."""
    base = path.with_suffix("")

    required = [
        ".shp",
        ".shx",
        ".dbf",
        ".prj",
    ]

    missing = [
        extension
        for extension in required
        if not base.with_suffix(extension).exists()
    ]

    if missing:
        return [
            "  Incomplete shapefile; missing "
            + ", ".join(missing)
        ]

    return [
        "  Core shapefile components present."
    ]


def inspect_file(path):
    extension = path.suffix.lower()

    if extension == ".gpkg":
        return inspect_geopackage(path)

    if extension == ".csv":
        return inspect_csv(path)

    if extension == ".xlsx":
        return inspect_workbook(path)

    if extension == ".zip":
        return inspect_zip(path)

    if extension == ".shp":
        return inspect_shapefile(path)

    return []


def main():
    lines = [
        "FOREST FOR CORNWALL — DATASET SCHEMA REPORT",
        "=" * 48,
        "",
        "Main research question:",
        "How can spatial analysis and interactive visualisation",
        "evaluate the environmental and social distribution of",
        "Forest for Cornwall projects and support decisions",
        "about nature recovery and community benefit?",
        "",
        "This report inspects inputs. It does not perform",
        "spatial joins or calculate community benefits.",
        "",
    ]

    supported_extensions = {
        ".gpkg",
        ".shp",
        ".csv",
        ".xlsx",
        ".zip",
    }

    for title, details in SOURCES.items():
        folder = RAW / details["folder"]

        lines.append("")
        lines.append(title)
        lines.append("-" * len(title))
        lines.append(
            "Research use: " + details["question"]
        )
        lines.append(
            "Folder: "
            + str(folder.relative_to(PROJECT))
        )

        if not folder.exists():
            lines.append("Status: FOLDER MISSING")
            continue

        files = sorted(
            path
            for path in folder.rglob("*")
            if path.is_file()
            and path.suffix.lower()
            in supported_extensions
        )

        if not files:
            lines.append(
                "Status: NO RELEVANT FILE FOUND"
            )
            continue

        for path in files:
            lines.append("")
            lines.append(
                "File: "
                + str(path.relative_to(PROJECT))
            )

            lines.extend(
                inspect_file(path)
            )

    REPORT.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    REPORT.write_text(
        "\n".join(lines) + "\n",
        encoding="utf-8",
    )

    print(
        "Saved:",
        REPORT,
    )
    print(
        "Your raw datasets were not changed."
    )


if __name__ == "__main__":
    main()