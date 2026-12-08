# This script checks the extra datasets I considered using.
# It helps me keep track of which sources are ready and which
# still need a step like extracting files or finding a usable layer.

from __future__ import annotations

import csv
import json
import sqlite3
import zipfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUTPUT = ROOT / "outputs" / "source_readiness"

GROUPS = {
    "priority_habitats": "Priority Habitats Inventory",
    "nature_recovery": "Nature recovery priorities or opportunity areas",
    "hedgerows": "Existing hedgerow geography",
    "public_rights_of_way": "Public Rights of Way",
    "greenspace": "Accessible greenspace geography",
    "trees_outside_woodland": "Trees outside woodland",
}

EXTENSIONS = {".zip", ".gpkg", ".shp", ".geojson", ".json", ".gdb"}


def relative(path: Path) -> str:
    return str(path.relative_to(ROOT))


def normalise(value: str) -> str:
    return value.lower().replace(" ", "_").replace("-", "_")


def source_group(path: Path) -> str | None:
    """Use specific file names and folders; do not classify all habitats alike."""
    name = normalise(path.name)
    parts = [normalise(part) for part in path.relative_to(RAW).parts[:-1]]

    if "priority" in name and "habitat" in name:
        return "priority_habitats"

    if any(
        word in name
        for word in ("nature_recovery", "local_nature_recovery", "nrn")
    ):
        return "nature_recovery"

    if "nature_recovery" in parts and "priority_habitats" not in parts:
        return "nature_recovery"

    if "hedgerow" in name or "hedgerow" in parts:
        return "hedgerows"

    if any(
        word in name
        for word in ("public_rights_of_way", "rights_of_way", "footpath", "prow")
    ):
        return "public_rights_of_way"

    if "public_rights_of_way" in parts:
        return "public_rights_of_way"

    if any(
        word in name for word in ("accessible_greenspace", "green_space", "greenspace")
    ):
        return "greenspace"

    if "greenspace" in parts:
        return "greenspace"

    if any(
        word in name for word in ("trees_outside_woodland", "outside_woodland")
    ):
        return "trees_outside_woodland"

    if "trees_outside_woodland" in parts:
        return "trees_outside_woodland"

    return None


def inspect_zip(path: Path) -> tuple[str, str, int]:
    try:
        with zipfile.ZipFile(path) as archive:
            names = [
                item.filename
                for item in archive.infolist()
                if not item.is_dir() and not item.filename.startswith("__MACOSX/")
            ]

        if not names:
            return "Needs attention", "ZIP contains no files.", 0

        inner_zips = [name for name in names if name.lower().endswith(".zip")]
        spatial = [
            name
            for name in names
            if Path(name).suffix.lower() in {".gpkg", ".shp", ".geojson", ".gdb"}
        ]

        if inner_zips and not spatial:
            return (
                "Needs extraction",
                "Contains another ZIP: " + ", ".join(inner_zips[:3]),
                len(names),
            )

        if spatial:
            return (
                "Present; contents not fully verified",
                "Spatial entries: " + ", ".join(spatial[:3]),
                len(names),
            )

        return (
            "Needs attention",
            "ZIP opens, but no recognised spatial entry was found.",
            len(names),
        )
    except (OSError, zipfile.BadZipFile, zipfile.LargeZipFile) as exc:
        return "Unreadable", f"Cannot open ZIP: {exc}", 0


def inspect_gpkg(path: Path) -> tuple[str, str, int]:
    try:
        with path.open("rb") as handle:
            if handle.read(16) != b"SQLite format 3\x00":
                return "Unreadable", "Not a SQLite/GeoPackage file.", 0

        connection = sqlite3.connect(f"file:{path.as_posix()}?mode=ro", uri=True)
        try:
            layers = [
                row[0]
                for row in connection.execute(
                    "SELECT table_name FROM gpkg_contents"
                )
            ]
        finally:
            connection.close()

        if not layers:
            return "Needs attention", "No GeoPackage layers listed.", 0

        return (
            "Present; geometry not verified",
            "Layers: " + ", ".join(layers[:5]),
            len(layers),
        )
    except (OSError, sqlite3.DatabaseError) as exc:
        return "Unreadable", f"Cannot open GeoPackage: {exc}", 0


def inspect(path: Path) -> tuple[str, str, int]:
    if path.is_dir() and path.suffix.lower() == ".gdb":
        return "Present; contents not verified", "Geodatabase folder exists.", 0

    if not path.is_file() or path.stat().st_size == 0:
        return "Unreadable", "File is missing or empty.", 0

    suffix = path.suffix.lower()

    if suffix == ".zip":
        return inspect_zip(path)

    if suffix == ".gpkg":
        return inspect_gpkg(path)

    if suffix == ".shp":
        missing = [
            ext
            for ext in (".shx", ".dbf", ".prj")
            if not path.with_suffix(ext).exists()
        ]
        if missing:
            return (
                "Needs attention",
                "Missing shapefile companion files: " + ", ".join(missing),
                0,
            )
        return (
            "Present; geometry not verified",
            "Shapefile companion files are present.",
            0,
        )

    if suffix in {".json", ".geojson"}:
        try:
            with path.open("rb") as handle:
                start = handle.read(4096).lstrip()
            if start.startswith((b"{", b"[")):
                return (
                    "Present; contents not fully verified",
                    "Looks like JSON; features still need checking.",
                    0,
                )
        except OSError as exc:
            return "Unreadable", f"Cannot read JSON file: {exc}", 0
        return "Needs attention", "Does not start like a JSON file.", 0

    return "Needs attention", "Format needs manual inspection.", 0


def main() -> None:
    if not RAW.is_dir():
        raise FileNotFoundError(f"Raw data folder not found: {RAW}")

    OUTPUT.mkdir(parents=True, exist_ok=True)
    rows = []

    for path in sorted(RAW.rglob("*")):
        if path.name.startswith(".") or path.suffix.lower() not in EXTENSIONS:
            continue
        if not (path.is_file() or (path.is_dir() and path.suffix.lower() == ".gdb")):
            continue

        group = source_group(path)
        if group is None:
            continue

        status, detail, count = inspect(path)
        rows.append(
            {
                "source_group": group,
                "file": relative(path),
                "size_mb": (
                    round(path.stat().st_size / 1024**2, 2)
                    if path.is_file()
                    else ""
                ),
                "status": status,
                "detail": detail,
                "listed_items_or_layers": count,
            }
        )

    inventory_path = OUTPUT / "remaining_source_inventory.csv"
    with inventory_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=[
                "source_group",
                "file",
                "size_mb",
                "status",
                "detail",
                "listed_items_or_layers",
            ],
        )
        writer.writeheader()
        writer.writerows(rows)

    conclusions = {}
    for group, description in GROUPS.items():
        matches = [row for row in rows if row["source_group"] == group]

        if not matches:
            conclusion = "No candidate spatial file found"
        elif any(row["status"] == "Needs extraction" for row in matches):
            conclusion = "Archive needs another extraction step"
        elif any(row["status"].startswith("Present") for row in matches):
            conclusion = "Candidate present; suitability still needs checking"
        elif all(row["status"] == "Unreadable" for row in matches):
            conclusion = "Candidate files found, but none opens"
        else:
            conclusion = "Candidate found; review needed"

        conclusions[group] = {
            "description": description,
            "conclusion": conclusion,
            "files": [row["file"] for row in matches],
        }

    report_path = OUTPUT / "remaining_source_readiness.json"
    report_path.write_text(
        json.dumps(conclusions, indent=2),
        encoding="utf-8",
    )

    print(json.dumps(
        {group: item["conclusion"] for group, item in conclusions.items()},
        indent=2,
    ))
    print(f"Saved: {inventory_path}")
    print(f"Saved: {report_path}")


if __name__ == "__main__":
    main()