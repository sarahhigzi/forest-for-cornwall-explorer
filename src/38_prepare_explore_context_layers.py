# This script prepares the extra map layers for Explore. Those
# layers let people look at planting locations alongside other
# information about the area.

from pathlib import Path
import json

import geopandas as gpd
import pyogrio
from pyproj import Transformer
from shapely.geometry import box


ROOT = Path(__file__).resolve().parents[1]

DEST = ROOT / "data/processed/app/layers"

POINTS = ROOT / "data/processed/app/projects_for_map.geojson"

SOURCES = {
    "existing_nfi_woodland.geojson": (
        ROOT
        / "data/raw/woodland/nfi"
        / "National_Forest_Inventory_England_2024"
        / "National_Forest_Inventory_England_2024.shp",
        None,
        "National Forest Inventory England 2024",
    ),
    "priority_habitats.geojson": (
        ROOT
        / "data/raw/habitats/priority_habitats_extracted"
        / "Priority_Habitat_Inventory_England.gpkg",
        "Priority_Habitat_Inventory_England",
        "Priority Habitats Inventory England",
    ),
}


def main():
    points = gpd.read_file(POINTS)

    if points.empty or points.crs is None:
        raise ValueError(
            "The prepared project map must contain points "
            "with a stated coordinate reference system."
        )

    points = points.to_crs(27700)

    west, south, east, north = points.total_bounds

    extent = (
        west - 10000,
        south - 10000,
        east + 10000,
        north + 10000,
    )

    clip_geometry = box(*extent)

    DEST.mkdir(parents=True, exist_ok=True)

    report = {
        "display_only": True,
        "simplification_metres": 35,
        "project_bbox_buffer_metres": 10000,
        "layers": {},
    }

    for filename, specification in SOURCES.items():
        source, layer, source_label = specification
        output = DEST / filename

        if output.is_file():
            check = gpd.read_file(output, rows=1)

            if (
                check.empty
                or check.crs is None
                or check.crs.to_epsg() != 4326
            ):
                raise ValueError(
                    "Existing display layer needs checking "
                    f"before use: {output}"
                )

            report["layers"][filename] = {
                "status": (
                    "Existing geographic display file retained"
                )
            }

            print("Retained:", output)
            continue

        if not source.is_file():
            raise FileNotFoundError(
                f"Source file not found: {source}"
            )

        info = pyogrio.read_info(
            source,
            layer=layer,
        )

        if not info.get("crs"):
            raise ValueError(
                f"Source has no stated CRS: {source}"
            )

        transformer = Transformer.from_crs(
            27700,
            info["crs"],
            always_xy=True,
        )

        search_bounds = transformer.transform_bounds(
            *extent,
            densify_pts=21,
        )

        fields = [
            field
            for field in ("mainhabs",)
            if field in info["fields"]
        ]

        polygons = gpd.read_file(
            source,
            layer=layer,
            bbox=search_bounds,
            columns=fields,
            engine="pyogrio",
        ).to_crs(27700)

        loaded = len(polygons)

        polygons = polygons.loc[
            polygons.geometry.notna()
            & ~polygons.geometry.is_empty
        ].copy()

        polygons.geometry = polygons.geometry.make_valid()

        polygons.geometry = polygons.geometry.intersection(
            clip_geometry
        )

        polygons = polygons.explode(
            index_parts=False
        ).reset_index(drop=True)

        polygons = polygons.loc[
            polygons.geom_type.isin(
                ["Polygon", "MultiPolygon"]
            )
            & ~polygons.geometry.is_empty
        ].copy()

        polygons.geometry = polygons.geometry.simplify(
            35,
            preserve_topology=True,
        )

        polygons = polygons.loc[
            ~polygons.geometry.is_empty
        ].copy()

        if polygons.empty:
            raise ValueError(
                "No drawable polygons found in the map extent: "
                f"{source}"
            )

        polygons["source"] = source_label
        polygons["display_only"] = True

        polygons = polygons.to_crs(4326)

        temporary = output.with_name(
            output.stem + "_building.geojson"
        )

        polygons.to_file(
            temporary,
            driver="GeoJSON",
            engine="pyogrio",
        )

        temporary.replace(output)

        report["layers"][filename] = {
            "source": str(source.relative_to(ROOT)),
            "source_features_loaded": loaded,
            "display_polygon_parts": len(polygons),
            "status": "Created",
        }

        print("Saved:", output)

    report_path = (
        ROOT
        / "outputs/app_data"
        / "explore_context_layers_report.json"
    )

    report_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    report_path.write_text(
        json.dumps(report, indent=2),
        encoding="utf-8",
    )

    print("Saved:", report_path)

    print(
        "These display layers are local subsets, "
        "not complete national datasets."
    )


if __name__ == "__main__":
    main()