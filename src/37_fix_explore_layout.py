# I used this script to improve the layout of the Explore page.
# It adjusts where the map, controls and project information
# appear so they are easier to use together.

from pathlib import Path
import ast
import shutil


ROOT = Path(__file__).resolve().parents[1]


def replace_function(source, name, replacement):
    tree = ast.parse(source)

    node = next(
        item
        for item in tree.body
        if isinstance(item, ast.FunctionDef)
        and item.name == name
    )

    lines = source.splitlines(keepends=True)

    return (
        "".join(lines[:node.lineno - 1])
        + replacement.strip()
        + "\n"
        + "".join(lines[node.end_lineno:])
    )


def save(relative, source):
    ast.parse(source)

    path = ROOT / relative

    backup = (
        ROOT
        / "app"
        / "backups"
        / f"{path.stem}_before_explore_readability.py"
    )

    backup.parent.mkdir(parents=True, exist_ok=True)

    if path.exists() and not backup.exists():
        shutil.copy2(path, backup)

    path.write_text(source, encoding="utf-8")
    print("Updated:", relative)


EXTRA_STYLE = """
<style>
.ex7-guide-heading {
    font-size: 21px !important;
    line-height: 1.3;
    font-weight: 600;
    margin: 0 0 7px;
    letter-spacing: -.03em;
}

.ex8-short {
    font-size: 12px;
    color: #6c7865;
    line-height: 1.7;
    margin: 0 0 20px;
}

.ex8-result {
    font-size: 13px;
    color: #264b38;
    padding: 12px 0 10px;
}

.ex8-result strong {
    font-weight: 600;
}

.ex8-key {
    display: flex;
    align-items: flex-start;
    gap: 8px;
    font-size: 10px;
    color: #74806c;
    line-height: 1.6;
    margin: 0 0 11px 25px;
}

.ex8-swatch {
    width: 14px;
    height: 10px;
    flex-shrink: 0;
    border: 1px solid currentColor;
    background: currentColor;
    opacity: .65;
    margin-top: 3px;
}

.st-key-explore_v7 button {
    min-height: 39px !important;
    height: auto !important;
    white-space: normal !important;
}

.st-key-explore_v7 button p {
    font-family: Arial, Helvetica, sans-serif !important;
    font-size: 12px !important;
    line-height: 1.35 !important;
}

.st-key-explore_v7 [data-testid="stWidgetLabel"] p {
    font-size: 12px !important;
    line-height: 1.5 !important;
}

.st-key-explore_v7 [data-testid="stCaptionContainer"] p {
    font-size: 11px !important;
    line-height: 1.65 !important;
}

.st-key-explore_v7 [data-testid="stDownloadButton"] {
    margin-top: 10px;
}
</style>
"""


NEW_EXPLORE = '''
def explore(all_projects, mapped):
    from explore_map import LAYERS

    guidance = instructions().replace(
        '<div class="ex7-guide-heading">How to use this map</div>',
        '<div class="ex7-guide-heading" role="heading" '
        'aria-level="2">How to use this map</div>'
        '<p class="ex8-short">'
        'Search for a project or place, adjust the filters, '
        'then select a point.</p>',
    )

    st.markdown(
        HOME_STYLE + STYLE + EXTRA_STYLE + header() + guidance,
        unsafe_allow_html=True,
    )

    data = mapped.copy()

    required = {
        "planting_number",
        "latitude",
        "longitude",
        "planting_year",
        "planting_types",
        "funding_sources",
    }

    missing = required - set(data.columns)

    if missing:
        st.error(
            "Prepared map data is missing: "
            + ", ".join(sorted(missing))
        )
        return

    for field in ("planting_types", "funding_sources"):
        data[field] = data[field].map(labels)

    data["planting_number"] = data.planting_number.astype(str)

    for field in ("latitude", "longitude", "planting_year"):
        data[field] = pd.to_numeric(data[field], errors="coerce")

    valid = (
        data.latitude.between(-90, 90)
        & data.longitude.between(-180, 180)
    )

    invalid_coordinates = int((~valid).sum())
    data = data.loc[valid].copy()

    if data.planting_number.duplicated().any():
        st.error("Prepared project identifiers must be unique.")
        return

    years = sorted(
        data.planting_year.dropna().astype(int).unique().tolist()
    )

    sources = sorted({
        value
        for values in data.funding_sources
        for value in values
    })

    catchments = (
        sorted(
            data.management_name.dropna().astype(str).unique()
        )
        if "management_name" in data
        else []
    )

    habitats = (
        sorted(
            data.priority_habitat_status.dropna()
            .astype(str)
            .unique()
        )
        if "priority_habitat_status" in data
        else []
    )

    with st.container(key="explore_v7"):
        (
            filter_slot,
            background_slot,
            clear_slot,
            extent_slot,
        ) = st.columns(
            [1.25, 1.4, 1.15, 1.3],
            gap="medium",
        )

        with filter_slot:
            with st.popover(
                "Project filters",
                use_container_width=True,
            ):
                st.markdown("**Filter projects**")

                if len(years) > 1:
                    year_range = st.select_slider(
                        "Year range",
                        options=years,
                        value=(years[0], years[-1]),
                        key="ex7_years",
                    )
                else:
                    year_range = (
                        (years[0], years[0])
                        if years
                        else None
                    )

                    st.caption(
                        "Recorded year: "
                        + (
                            str(years[0])
                            if years
                            else "No dated records"
                        )
                    )

                include_undated = st.checkbox(
                    "Include undated projects",
                    value=True,
                    key="ex7_undated",
                )

                st.markdown("**Planting types**")

                selected_types = [
                    group
                    for index, group in enumerate(
                        list(COLOURS)[:-1]
                    )
                    if st.checkbox(
                        group,
                        value=True,
                        key=f"ex7_type_{index}",
                    )
                ]

                funding = st.selectbox(
                    "Funding source",
                    ["All sources"] + sources,
                    key="ex7_funding",
                )

                catchment = st.selectbox(
                    "Management catchment",
                    ["All catchments"] + catchments,
                    key="ex7_catchment",
                )

                habitat = st.selectbox(
                    "Priority habitat context",
                    ["All habitat contexts"] + habitats,
                    key="ex7_habitat",
                )

                st.caption(
                    "Filters update immediately. Planting types "
                    "can overlap. The latest year may be incomplete."
                )

        with background_slot:
            basemap = st.selectbox(
                "Map background",
                ["Satellite", "Street map"],
                label_visibility="collapsed",
                key="ex7_basemap",
            )

        with clear_slot:
            st.button(
                "Clear filters",
                on_click=reset_filters,
                key="ex7_clear",
                use_container_width=True,
            )

        with extent_slot:
            st.button(
                "Reset map view",
                on_click=reset_view,
                key="ex7_extent",
                use_container_width=True,
            )

        filtered = apply_filters(
            data,
            year_range,
            include_undated,
            selected_types,
            funding,
            catchment,
            habitat,
        )

        identifiers = filtered.planting_number.tolist()

        mode_slot, search_slot = st.columns(
            [1, 3],
            gap="medium",
        )

        with mode_slot:
            mode = st.selectbox(
                "Search for",
                ["Projects", "Places"],
                key="ex7_mode",
            )

        options = (
            identifiers
            if mode == "Projects"
            else sorted(PLACES)
        )

        if st.session_state.get("ex7_search") not in options:
            st.session_state["ex7_search"] = None

        with search_slot:
            choice = st.selectbox(
                "Search a project or town",
                options,
                index=None,
                placeholder=(
                    "Start typing, then choose a suggestion…"
                ),
                key="ex7_search",
            )

        st.markdown(
            '<div class="ex8-result">'
            f'Showing <strong>{len(filtered):,}</strong> of '
            f'<strong>{len(data):,}</strong> mappable projects'
            '</div>',
            unsafe_allow_html=True,
        )

        if filtered.empty:
            st.info("No projects match these filters")

            st.button(
                "Reset filters",
                on_click=reset_filters,
                key="ex7_empty_reset",
            )

        if (
            st.session_state.get("ex7_selected")
            not in identifiers
        ):
            st.session_state["ex7_selected"] = None

        map_column, details_column = st.columns(
            [3.3, 1.25],
            gap="medium",
        )

        with details_column:
            with st.container(border=True):
                st.markdown(
                    '<div class="ex7-panel-title">'
                    'Map layers and key</div>',
                    unsafe_allow_html=True,
                )

                show_points = st.checkbox(
                    "Planting projects",
                    value=True,
                    key="ex7_points",
                )

                st.caption(
                    "Point colours show planting groups. "
                    "The full point key is beneath the map."
                )

                ready = available_layers()
                overlays = []

                for name, specification in LAYERS.items():
                    filename, colour = specification
                    enabled = name in ready

                    checked = st.checkbox(
                        name,
                        key="ex7_layer_" + name,
                        disabled=not enabled,
                    )

                    if checked and enabled:
                        overlays.append(name)

                    description = {
                        "Existing woodland": (
                            "NFI England 2024 woodland polygons"
                        ),
                        "Priority habitats": (
                            "Priority Habitats Inventory polygons; "
                            "not Nature Recovery opportunity areas"
                        ),
                        "LSOA boundaries": (
                            "Statistical-area outlines; "
                            "no deprivation shading"
                        ),
                    }.get(
                        name,
                        "Catchment boundary outlines",
                    )

                    if not enabled:
                        description = (
                            "Display file unavailable: run the "
                            "context-layer preparation script."
                        )

                    st.markdown(
                        '<div class="ex8-key">'
                        '<span class="ex8-swatch" '
                        f'style="color:{colour}"></span>'
                        f'{escape(description)}'
                        '</div>',
                        unsafe_allow_html=True,
                    )

                st.caption(
                    "Layers provide context. They do not show "
                    "planting footprints or public access."
                )

        signature = hashlib.sha256(
            json.dumps([
                identifiers,
                mode,
                choice,
                basemap,
                overlays,
                show_points,
                st.session_state.get(
                    "ex7_view_revision",
                    0,
                ),
            ]).encode()
        ).hexdigest()[:12]

        if (
            st.session_state.get("ex7_signature")
            != signature
        ):
            centre, zoom = default_view(filtered)

            if choice and mode == "Places":
                centre = PLACES[choice]
                zoom = 12

            elif choice:
                project = filtered.loc[
                    filtered.planting_number.eq(choice)
                ].iloc[0]

                centre = [
                    float(project.latitude),
                    float(project.longitude),
                ]

                zoom = 13
                st.session_state["ex7_selected"] = choice

            st.session_state["ex7_centre"] = centre
            st.session_state["ex7_zoom"] = zoom
            st.session_state["ex7_signature"] = signature

        with map_column:
            visible_projects = (
                filtered
                if show_points
                else filtered.iloc[:0]
            )

            map_object = build_map(
                visible_projects,
                overlays,
                basemap,
                st.session_state.get("ex7_selected"),
                st.session_state["ex7_centre"],
                st.session_state["ex7_zoom"],
            )

            response = st_folium(
                map_object,
                height=700,
                use_container_width=True,
                returned_objects=[
                    "last_object_clicked_tooltip",
                    "bounds",
                    "zoom",
                ],
                key="ex8_map_" + signature,
            ) or {}

            bounds = response.get("bounds")

            if (
                bounds
                and bounds.get("_southWest")
                and bounds.get("_northEast")
            ):
                southwest = bounds["_southWest"]
                northeast = bounds["_northEast"]

                numeric_bounds = all(
                    isinstance(
                        point.get(coordinate),
                        Number,
                    )
                    for point in (southwest, northeast)
                    for coordinate in ("lat", "lng")
                )

                if numeric_bounds:
                    st.session_state["ex7_centre"] = [
                        (
                            southwest["lat"]
                            + northeast["lat"]
                        ) / 2,
                        (
                            southwest["lng"]
                            + northeast["lng"]
                        ) / 2,
                    ]

            if response.get("zoom") is not None:
                st.session_state["ex7_zoom"] = response["zoom"]

            clicked = response.get(
                "last_object_clicked_tooltip"
            )

            if (
                clicked in identifiers
                and clicked
                != st.session_state.get("ex7_selected")
            ):
                st.session_state["ex7_selected"] = clicked
                st.rerun()

            present = (
                {
                    point_group(values)
                    for values in filtered.planting_types
                }
                if show_points
                else set()
            )

            legend = "".join(
                '<span>'
                '<i class="ex7-dot" '
                f'style="background:{colour}"></i>'
                f'{escape(group)}</span>'
                for group, colour in COLOURS.items()
                if group in present
            )

            st.markdown(
                '<div class="ex7-legend">'
                + legend
                + '</div>',
                unsafe_allow_html=True,
            )

            st.caption(
                "The mixed-project colour indicates multiple "
                "planting groups. Select a point to see its "
                "full planting labels."
            )

        with details_column:
            with st.container(border=True):
                selected = filtered.loc[
                    filtered.planting_number.eq(
                        st.session_state.get(
                            "ex7_selected"
                        )
                    )
                ]

                project_card(
                    None
                    if selected.empty
                    else selected.iloc[0]
                )

        st.markdown("**Download these results**")

        st.caption(
            f"The CSV contains all {len(filtered):,} matching "
            "mappable project records, including points outside "
            "the current map view. It excludes audited records "
            "without usable map locations. Searching a town moves "
            "the map and does not change the download selection."
        )

        export = filtered.copy()

        for field in ("planting_types", "funding_sources"):
            export[field] = export[field].map(
                lambda values: " | ".join(values)
            )

        st.download_button(
            "Download matching mapped records",
            export.to_csv(index=False).encode("utf-8"),
            "forest_for_cornwall_matching_mapped_projects.csv",
            "text/csv",
            key="ex7_download",
        )

        excluded = max(
            0,
            len(all_projects) - len(data),
        )

        st.caption(
            f"Map coverage: {len(data):,} mappable projects; "
            f"{excluded:,} audited records outside the usable "
            "map dataset. Points are recorded locations, not "
            "planting boundaries. Nearby planting does not "
            "establish public access or measured benefit."
        )

        if invalid_coordinates:
            st.warning(
                f"{invalid_coordinates} prepared map records "
                "have unusable coordinates and were omitted. "
                "Check the preparation outputs."
            )
'''


def main():
    page_path = ROOT / "app/explore_page.py"
    source = page_path.read_text(encoding="utf-8")
    tree = ast.parse(source)

    style_node = next(
        node
        for node in tree.body
        if isinstance(node, ast.Assign)
        and any(
            isinstance(target, ast.Name)
            and target.id == "STYLE"
            for target in node.targets
        )
    )

    style_text = ast.literal_eval(style_node.value)

    # Avoid overriding the font used by native interface icons.
    style_text = style_text.replace(
        ".st-key-explore_v7 *",
        ".st-key-explore_v7",
    )

    lines = source.splitlines(keepends=True)

    source = (
        "".join(lines[:style_node.lineno - 1])
        + "STYLE = "
        + repr(style_text)
        + "\n"
        + "".join(lines[style_node.end_lineno:])
    )

    source = replace_function(
        source,
        "explore",
        NEW_EXPLORE,
    )

    tree = ast.parse(source)

    existing_extra = next(
        (
            node
            for node in tree.body
            if isinstance(node, ast.Assign)
            and any(
                isinstance(target, ast.Name)
                and target.id == "EXTRA_STYLE"
                for target in node.targets
            )
        ),
        None,
    )

    if existing_extra:
        lines = source.splitlines(keepends=True)

        source = (
            "".join(lines[:existing_extra.lineno - 1])
            + "EXTRA_STYLE = "
            + repr(EXTRA_STYLE)
            + "\n"
            + "".join(lines[existing_extra.end_lineno:])
        )
    else:
        source += "\nEXTRA_STYLE = " + repr(EXTRA_STYLE) + "\n"

    ast.parse(source)
    page_source = source

    map_path = ROOT / "app/explore_map.py"
    source = map_path.read_text(encoding="utf-8")
    tree = ast.parse(source)

    layers_node = next(
        node
        for node in tree.body
        if isinstance(node, ast.Assign)
        and any(
            isinstance(target, ast.Name)
            and target.id == "LAYERS"
            for target in node.targets
        )
    )

    specifications = ast.literal_eval(layers_node.value)

    specifications = {
        "Existing woodland": (
            "existing_nfi_woodland.geojson",
            "#3f8658",
        ),
        "Priority habitats": (
            "priority_habitats.geojson",
            "#c3a45e",
        ),
        **specifications,
    }

    lines = source.splitlines(keepends=True)

    source = (
        "".join(lines[:layers_node.lineno - 1])
        + "LAYERS = "
        + repr(specifications)
        + "\n"
        + "".join(lines[layers_node.end_lineno:])
    )

    tree = ast.parse(source)

    style_expression = """
lambda feature, c=colour, n=name: {
    "color": c,
    "weight": (
        0.5
        if n in ("Existing woodland", "Priority habitats")
        else 1.4
    ),
    "fillColor": c,
    "fillOpacity": (
        0.24
        if n in ("Existing woodland", "Priority habitats")
        else 0.04
    ),
}
"""

    for node in ast.walk(tree):
        if (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr == "GeoJson"
        ):
            for keyword in node.keywords:
                if keyword.arg == "style_function":
                    keyword.value = ast.parse(
                        style_expression.strip(),
                        mode="eval",
                    ).body

    map_source = ast.unparse(tree) + "\n"
    ast.parse(map_source)

    guidance_path = ROOT / "app/page_guidance.py"
    guidance_source = guidance_path.read_text(encoding="utf-8")
    tree = ast.parse(guidance_source)

    function = next(
        node
        for node in tree.body
        if isinstance(node, ast.FunctionDef)
        and node.name == "render_page_guidance"
    )

    guard = ast.parse(
        "if page == 'Explore':\n    return"
    ).body[0]

    already_guarded = any(
        isinstance(node, ast.If)
        and ast.dump(node.test) == ast.dump(guard.test)
        for node in function.body
    )

    if not already_guarded:
        first = function.body[0]

        has_docstring = (
            isinstance(first, ast.Expr)
            and isinstance(first.value, ast.Constant)
            and isinstance(first.value.value, str)
        )

        function.body.insert(
            1 if has_docstring else 0,
            guard,
        )

    guidance_source = ast.unparse(tree) + "\n"
    ast.parse(guidance_source)

    # Validate all three changes before saving.
    save("app/explore_page.py", page_source)
    save("app/explore_map.py", map_source)
    save("app/page_guidance.py", guidance_source)

    print("Explore layout correction complete.")
    print("Backups: app/backups/")
    print("Raw data and analytical outputs were not changed.")


if __name__ == "__main__":
    main()