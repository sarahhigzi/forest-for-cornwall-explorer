# I used this script to fix problems with the Progress page
# after updating it. Its job was to get the page and its
# sections displaying properly in the dashboard again.

import ast
from datetime import datetime
from pathlib import Path
import shutil
import textwrap


ROOT = Path(__file__).resolve().parents[1]

PAGE = ROOT / "app" / "progress_page.py"
LAUNCHER = ROOT / "app" / "app.py"

MARKER = "# PROGRESS_REPAIR_47"


def replace_function(source, name, replacement):
    tree = ast.parse(source)

    nodes = [
        node
        for node in tree.body
        if isinstance(node, ast.FunctionDef)
        and node.name == name
    ]

    if len(nodes) != 1:
        raise ValueError(
            f"Expected one {name} function; found {len(nodes)}."
        )

    node = nodes[0]

    start = min(
        [node.lineno]
        + [decorator.lineno for decorator in node.decorator_list]
    ) - 1

    lines = source.splitlines(keepends=True)

    return (
        "".join(lines[:start])
        + textwrap.dedent(replacement).strip()
        + "\n\n"
        + "".join(lines[node.end_lineno:])
    )


if not PAGE.is_file() or not LAUNCHER.is_file():
    raise SystemExit(
        "Run this inside forest-for-cornwall-explorer "
        "with both app files present."
    )

page = PAGE.read_text(encoding="utf-8")
launcher = LAUNCHER.read_text(encoding="utf-8")

if MARKER in page:
    raise SystemExit(
        "Stage 47 is already applied. "
        "Restart Streamlit and open Progress."
    )


try:
    page = replace_function(
        page,
        "sidebar",
        '''
        def sidebar():
            from home_page import NAVIGATION, page_link

            links = []

            for label, destination in NAVIGATION:
                active = destination == "Progress"

                css = (
                    "ffc-nav ffc-active"
                    if active
                    else "ffc-nav"
                )

                current = (
                    ' aria-current="page"'
                    if active
                    else ""
                )

                href = escape(
                    page_link(destination),
                    quote=True,
                )

                links.append(
                    f'<a class="{css}" href="{href}" '
                    f'target="_self"{current}>'
                    f'{escape(label)}</a>'
                )

            st.markdown(
                '<aside id="ffc-sidebar">'
                '<a class="ffc-brand" href="?page=Home" target="_self">'
                '<span class="ffc-brand-mark" aria-hidden="true"></span>'
                '<strong>FOREST FOR<br>CORNWALL</strong>'
                '<small>EXPLORER</small>'
                '</a>'
                '<nav aria-label="Main navigation">'
                + ''.join(links)
                + '</nav>'
                '<div class="ffc-sidebar-foot">'
                'Explore the planting record.<br>'
                'Understand the wider context.'
                '</div>'
                '</aside>',
                unsafe_allow_html=True,
            )
        ''',
    )

    page = replace_function(
        page,
        "image_html",
        '''
        @st.cache_data(show_spinner=False, max_entries=4)
        def _progress_image(path_text, modified_ns):
            encoded = base64.b64encode(
                Path(path_text).read_bytes()
            ).decode("ascii")

            return (
                '<img alt="Illustrative Cornish coastal landscape" '
                f'src="data:image/png;base64,{encoded}">'
            )


        def image_html(name):
            path = IMAGE_DIR / name

            if not path.is_file():
                return ""

            return _progress_image(
                str(path),
                path.stat().st_mtime_ns,
            )
        ''',
    )

    # Home uses !important, so Progress must override it explicitly.
    old_padding = (
        "padding: 28px 32px 40px "
        "calc(var(--ffc-rail, 210px) + 32px);"
    )

    if old_padding not in page:
        raise ValueError(
            "Expected Progress spacing rule was not found."
        )

    page = page.replace(
        old_padding,
        old_padding[:-1] + " !important;",
    )

    page = page.replace(
        "max-width: 1600px;",
        "max-width: 1600px !important;",
    )

    page += (
        "\n"
        + MARKER
        + "\n"
        + textwrap.dedent(
            '''
            @st.cache_data(show_spinner=False, max_entries=2)
            def _progress_csv_rows(
                path_text,
                modified_ns,
                file_size,
            ):
                import csv

                with Path(path_text).open(
                    newline="",
                    encoding="utf-8-sig",
                ) as handle:
                    reader = csv.DictReader(handle)

                    if (
                        not reader.fieldnames
                        or len(set(reader.fieldnames))
                        != len(reader.fieldnames)
                    ):
                        raise ValueError(
                            "The audited CSV needs unique column headings."
                        )

                    rows = list(reader)

                    malformed = any(
                        None in row
                        or any(
                            value is None
                            for value in row.values()
                        )
                        for row in rows
                    )

                    if malformed:
                        raise ValueError(
                            "The audited CSV contains a row with "
                            "an unexpected number of cells."
                        )

                    return rows


            def load_progress_records():
                path = (
                    Path(__file__).resolve().parents[1]
                    / "data"
                    / "processed"
                    / "planting_all_audited.csv"
                )

                if not path.is_file():
                    raise FileNotFoundError(
                        f"Prepared planting file not found: {path}"
                    )

                info = path.stat()

                rows = _progress_csv_rows(
                    str(path),
                    info.st_mtime_ns,
                    info.st_size,
                )

                if not rows:
                    raise ValueError(
                        "The prepared planting file contains no records."
                    )

                # Read through Python's CSV reader.
                # prepare() still checks identifiers and measurements.
                return pd.DataFrame(rows, dtype=object)
            '''
        )
    )

    tree = ast.parse(launcher)

    routes = [
        node
        for node in tree.body
        if isinstance(node, ast.If)
        and any(
            isinstance(child, ast.Name)
            and child.id == "_progress_design"
            for child in ast.walk(node)
        )
    ]

    if len(routes) != 1:
        raise ValueError(
            "Expected one direct Progress route in app/app.py."
        )

    route = routes[0]
    lines = launcher.splitlines(keepends=True)

    block = '''
    # Progress loads audited records without importing map loaders.
    if st.query_params.get("page", "Home") == "Progress":
        from progress_page import (
            progress as _progress_design,
            load_progress_records,
        )

        try:
            _progress_records = load_progress_records()

        except (FileNotFoundError, ValueError) as exc:
            st.error(str(exc))
            st.stop()

        _progress_design(_progress_records)
        st.stop()
    '''

    launcher = (
        "".join(lines[:route.lineno - 1])
        + textwrap.dedent(block).strip()
        + "\n\n"
        + "".join(lines[route.end_lineno:])
    )

    # Check both updated files before saving either one.
    ast.parse(page)
    ast.parse(launcher)

except (SyntaxError, ValueError) as exc:
    raise SystemExit(
        f"Stopped: {exc}\nNo files were changed."
    )


timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")

backup = (
    ROOT
    / "app"
    / "backups"
    / f"progress_repair_47_{timestamp}"
)

backup.mkdir(parents=True, exist_ok=False)

shutil.copy2(PAGE, backup / "progress_page.py")
shutil.copy2(LAUNCHER, backup / "app.py")

PAGE.write_text(page, encoding="utf-8")
LAUNCHER.write_text(launcher, encoding="utf-8")

print("Updated:", PAGE)
print("Updated:", LAUNCHER)
print("Backups:", backup)

print(
    "Sidebar and spacing corrected. "
    "Progress now loads only audited project records."
)

print(
    "No raw data, processed data, outputs or images were changed."
)