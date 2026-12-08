# This script makes readable labels for river waterbodies.
# These are the names people see in the dashboard when they
# browse or compare waterbody areas.


import ast
import csv
import json
from collections import Counter, defaultdict
from pathlib import Path

import pandas as pd
import pyogrio


ROOT = Path(__file__).resolve().parents[1]

SOURCE = ROOT / (
    "data/raw/catchments/river_waterbody/"
    "Water_Framework_Directive_WFD_River_Water_Body_Catchments_"
    "Cycle_3_Classification_2022_Full_Resolution.gpkg"
)

PROJECTS = ROOT / "data/processed/app/projects_for_map.geojson"
LOOKUP = ROOT / "data/processed/app/waterbody_display_labels.csv"
REPORT = ROOT / "outputs/app_data/waterbody_display_labels_report.json"

PAGE = ROOT / "app/water_page.py"
BACKUP = ROOT / "app/backups/water_page_before_coastal_labels.py"


def text(value):
    if value is None or pd.isna(value):
        return ""

    result = str(value).strip()

    if result.casefold() in {
        "",
        "nan",
        "none",
        "null",
        "not recorded",
    }:
        return ""

    return result


def identifier(value):
    result = text(value)

    if result.endswith(".0") and result[:-2].isdigit():
        return result[:-2]

    return result


def read_source():
    """Read names and categories without loading polygon geometry."""
    if not SOURCE.is_file():
        raise FileNotFoundError(
            f"Source GeoPackage missing: {SOURCE}"
        )

    candidates = []
    required = (
        "water_body_id",
        "water_body_name",
        "water_body_type",
    )

    for layer, geometry_type in pyogrio.list_layers(SOURCE):
        info = pyogrio.read_info(SOURCE, layer=layer)
        fields = {
            str(field).lower(): str(field)
            for field in info["fields"]
        }

        if all(name in fields for name in required):
            candidates.append((layer, fields))

    if len(candidates) != 1:
        raise ValueError(
            "Expected one source layer with waterbody ID, "
            "name and type."
        )

    layer, fields = candidates[0]

    data = pyogrio.read_dataframe(
        SOURCE,
        layer=layer,
        columns=[fields[name] for name in required],
        read_geometry=False,
    )

    records = {}

    for row in data.to_dict("records"):
        source_id = identifier(
            row[fields["water_body_id"]]
        )

        if not source_id:
            continue

        details = (
            text(row[fields["water_body_name"]]),
            text(row[fields["water_body_type"]]),
        )

        if (
            source_id in records
            and records[source_id] != details
        ):
            raise ValueError(
                f"Conflicting source name/type for ID {source_id}."
            )

        records[source_id] = details

    return records, str(layer)


def rewrite_page(original):
    """Update the current Water page while preserving its layout."""
    tree = ast.parse(original)
    lines = original.splitlines(keepends=True)

    offsets = [0]
    for line in lines:
        offsets.append(offsets[-1] + len(line))

    edits = []

    functions = {
        node.name: node
        for node in tree.body
        if isinstance(node, ast.FunctionDef)
    }

    if (
        "display_name" not in functions
        or "prepare" not in functions
    ):
        raise ValueError(
            "Water page differs from the expected version. "
            "No files changed."
        )

    views = [
        node
        for node in tree.body
        if isinstance(node, ast.Assign)
        and any(
            isinstance(target, ast.Name)
            and target.id == "VIEWS"
            for target in node.targets
        )
    ]

    if len(views) != 1:
        raise ValueError(
            "Could not identify the Water menu. No files changed."
        )

    node = views[0]
    edits.append((
        offsets[node.lineno - 1],
        offsets[node.end_lineno],
        'VIEWS = ("Overview", "Catchment Explorer")\n',
    ))

    replacement = '''def display_name(catchment_id, name, level=None):
    if catchment_id == "Unassigned":
        return "Unassigned projects"

    if level == "River waterbody":
        from pathlib import Path

        path = (
            Path(__file__).resolve().parents[1]
            / "data/processed/app/waterbody_display_labels.csv"
        )

        if path.is_file():
            labels = _load_waterbody_display_labels(
                str(path), path.stat().st_mtime_ns
            )

            key = str(catchment_id).strip()

            if key.endswith(".0") and key[:-2].isdigit():
                key = key[:-2]

            if key in labels:
                return labels[key]

    if missing_name(name):
        return f"Catchment {catchment_id}"

    return name
'''

    node = functions["display_name"]
    edits.append((
        offsets[node.lineno - 1],
        offsets[node.end_lineno],
        replacement,
    ))

    calls = [
        node
        for node in ast.walk(functions["prepare"])
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id == "display_name"
    ]

    if len(calls) != 1:
        raise ValueError(
            "Could not identify the catchment label call. "
            "No files changed."
        )

    call = calls[0]

    if len(call.args) == 2:
        start = (
            offsets[call.lineno - 1] + call.col_offset
        )
        end = (
            offsets[call.end_lineno - 1] + call.end_col_offset
        )

        segment = original[start:end]
        edits.append((
            start,
            end,
            segment[:-1] + ", level)",
        ))

    elif len(call.args) != 3:
        raise ValueError(
            "Unexpected display_name arguments. No files changed."
        )

    updated = original

    for start, end, replacement in sorted(
        edits, reverse=True
    ):
        updated = (
            updated[:start]
            + replacement
            + updated[end:]
        )

    if "def _load_waterbody_display_labels(" not in updated:
        updated += '''

@st.cache_data(show_spinner=False)
def _load_waterbody_display_labels(path, modified_time):
    import csv

    with open(path, encoding="utf-8", newline="") as handle:
        return {
            row["water_body_id"]: row["display_label"]
            for row in csv.DictReader(handle)
        }
'''

    updated = updated.replace(
        'DESIGN_VERSION = "water-clean-layout-3"',
        'DESIGN_VERSION = "water-verified-coastal-labels-4"',
    )

    updated = updated.replace(
        "The catchment remains included. Its source ",
        "For coastal drainage, the area label uses ",
    ).replace(
        "category needs checking before assigning ",
        "the operational catchments of recorded ",
    ).replace(
        "a river or coastal label.",
        "projects; it is not an official name.",
    )

    ast.parse(updated)
    return updated


def main():
    original = PAGE.read_text(encoding="utf-8")
    updated = rewrite_page(original)

    records, layer = read_source()

    document = json.loads(
        PROJECTS.read_text(encoding="utf-8")
    )
    features = document["features"]

    project_ids = [
        text(
            feature["properties"].get("planting_number")
        )
        for feature in features
    ]

    if (
        any(not value for value in project_ids)
        or len(set(project_ids)) != len(project_ids)
    ):
        raise ValueError(
            "Expected one unique planting ID per map feature."
        )

    areas = defaultdict(set)
    counts = Counter()

    for feature in features:
        properties = feature["properties"]

        source_id = identifier(
            properties.get("river_waterbody_id")
        )

        if (
            not source_id
            or source_id.casefold() == "unassigned"
        ):
            continue

        if source_id not in records:
            raise ValueError(
                f"Project waterbody ID {source_id} "
                "not found in source."
            )

        counts[source_id] += 1

        area = text(
            properties.get("operational_name")
        )

        if (
            area
            and not area.casefold().startswith(
                ("name not", "unassigned")
            )
        ):
            areas[source_id].add(area)

    rows = []
    basis_counts = Counter()

    for source_id in sorted(counts):
        source_name, category = records[source_id]
        area_names = sorted(areas[source_id])

        if source_name:
            display = source_name
            basis = "Official source name"

        elif (
            category.casefold() == "coastal catchment"
            and area_names
        ):
            display = (
                "Coastal drainage — "
                + " / ".join(area_names)
                + " area"
            )
            basis = (
                "Area description from operational "
                "catchments of recorded projects"
            )

        elif category.casefold() == "coastal catchment":
            display = f"Coastal drainage {source_id}"
            basis = (
                "Verified source category; "
                "no named project area available"
            )

        else:
            display = f"Catchment {source_id}"
            basis = (
                "Source ID; no source name available"
            )

        basis_counts[basis] += 1

        rows.append({
            "water_body_id": source_id,
            "source_water_body_name": source_name,
            "source_water_body_type": category,
            "display_label": display,
            "label_basis": basis,
            "associated_project_operational_areas":
                " | ".join(area_names),
            "project_count": counts[source_id],
        })

    report = {
        "stage": 25,
        "source": str(SOURCE.relative_to(ROOT)),
        "source_layer": layer,
        "map_projects": len(features),
        "assigned_projects_checked": sum(counts.values()),
        "projects_without_source_assignment":
            len(features) - sum(counts.values()),
        "catchment_labels": len(rows),
        "label_basis_counts": dict(basis_counts),
        "coastal_projects": sum(
            row["project_count"]
            for row in rows
            if row["source_water_body_type"].casefold()
            == "coastal catchment"
        ),
        "checks": {
            "all_assigned_ids_found_in_original_source": True,
            "unique_lookup_ids": (
                len(rows)
                == len({
                    row["water_body_id"]
                    for row in rows
                })
            ),
            "project_counts_preserved": (
                sum(row["project_count"] for row in rows)
                == sum(counts.values())
            ),
        },
        "interpretation": (
            "Coastal area descriptions use operational catchments "
            "of recorded project points, not the full coastal "
            "polygon extent. They are not official names. "
            "Source IDs, source missingness, geometries and "
            "classifications are unchanged."
        ),
    }

    if not all(report["checks"].values()):
        raise ValueError(
            "Validation failed. No output written."
        )

    LOOKUP.parent.mkdir(
        parents=True, exist_ok=True
    )
    REPORT.parent.mkdir(
        parents=True, exist_ok=True
    )
    BACKUP.parent.mkdir(
        parents=True, exist_ok=True
    )

    if not BACKUP.exists():
        BACKUP.write_text(
            original, encoding="utf-8"
        )

    fieldnames = (
        list(rows[0])
        if rows
        else ["water_body_id", "display_label"]
    )

    with LOOKUP.open(
        "w", encoding="utf-8", newline=""
    ) as handle:
        writer = csv.DictWriter(
            handle, fieldnames=fieldnames
        )
        writer.writeheader()
        writer.writerows(rows)

    REPORT.write_text(
        json.dumps(report, indent=2),
        encoding="utf-8",
    )

    PAGE.write_text(
        updated, encoding="utf-8"
    )

    print(json.dumps(report, indent=2))
    print("Saved:", LOOKUP)
    print("Saved:", REPORT)
    print("Updated:", PAGE)
    print("Backup:", BACKUP)


if __name__ == "__main__":
    main()