# I used this script to give pages a consistent heading style.
# It helps people recognise where they are as they move between
# different parts of the dashboard.

import ast
from datetime import datetime
from pathlib import Path
import re
import shutil


ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "app"

STYLESHEET = (
    APP / "assets" / "styles" / "typography.css"
)

PAGES = [
    APP / "home_page.py",
    APP / "explore_page.py",
    APP / "progress_page.py",
]

MARKER = "/* SHARED_GREEN_HEADING_DOTS_53 */"


DOT_CSS = r"""
/* SHARED_GREEN_HEADING_DOTS_53 */

/* Add one light-green full stop to recognised headings. */
html body [data-testid="stMainBlockContainer"]
:is(h1,h2,h3,.ffc-title,.pg-title,.pg-heading,.ex7-title,.ex45-heading,
    .ex7-panel-title,.ffc-kicker,.pg-kicker,.ex7-kicker,.ex7-eyebrow,
    .ex45-kicker,.ex45-label,[role="heading"][aria-level="1"],
    [role="heading"][aria-level="2"],[role="heading"][aria-level="3"]):not(:has(h1,h2,h3,[role="heading"]))::after,

html body [data-testid="stMainBlockContainer"]
.pg-photo-copy strong::after,

html body .st-key-pg_methods52
[data-testid="stMarkdownContainer"] > p > strong:only-child::after {
    content: ".";
    display: inline;

    color: #aabd64 !important;
    -webkit-text-fill-color: #aabd64 !important;

    font-family: inherit !important;
    font-size: inherit !important;
    font-weight: inherit !important;
    line-height: inherit !important;
    letter-spacing: inherit !important;

    background: transparent !important;
    text-shadow: none !important;
    margin-left: .015em;
}

/* Hide older explicit dots because the shared rule supplies the dot. */
html body [data-testid="stMainBlockContainer"]
:is(h1,h2,h3,.ffc-title,.pg-title,.ex7-title,[role="heading"])
:is(.ffc-dot,.pg-dot,.ex7-dot) {
    display: none !important;
}
"""


HEADING_CLASSES = re.compile(
    r'\b(?:ffc-title|pg-title|pg-heading|ex7-title|ex45-heading|'
    r'ex7-panel-title|ffc-kicker|pg-kicker|ex7-kicker|'
    r'ex7-eyebrow|ex45-kicker|ex45-label)\b'
)

ELEMENT = re.compile(
    r'<(?P<tag>h[1-3]|(?:div|p|span)(?=[^>]*(?:'
    + HEADING_CLASSES.pattern
    + r'|role=[\"\x27]heading)))\b(?P<attrs>[^>]*)>'
    r'(?P<body>.*?)</(?P=tag)\s*>',
    re.I | re.S,
)


def strip_end(value):
    return re.sub(
        r'[.!?]+\s*$',
        '',
        value,
    )


def clean_markup(value):
    def clean_element(match):
        tag = match.group("tag").lower()
        attrs = match.group("attrs")

        recognised = (
            tag in {"h1", "h2", "h3"}
            or HEADING_CLASSES.search(attrs)
            or re.search(
                r'role=[\"\x27]heading',
                attrs,
            )
        )

        if not recognised:
            return match.group(0)

        body = match.group("body")

        # Remove final punctuation before trailing inline closing tags.
        body = re.sub(
            r'[.!?]+\s*((?:</(?:span|strong|em|b|i)>\s*)*)$',
            r'\1',
            body,
        )

        return (
            f'<{match.group("tag")}{attrs}>'
            f'{body}'
            f'</{match.group("tag")}>'
        )

    previous = None

    for _ in range(8):
        if value == previous:
            break

        previous = value
        value = ELEMENT.sub(clean_element, value)

        # Also handle headings split across formatted strings.
        value = re.sub(
            r'([.!?]+)(\s*</h[1-3]\s*>)',
            r'\2',
            value,
            flags=re.I,
        )

    value = re.sub(
        r'(?m)^(#{1,3}\s+)([^\n]+)$',
        lambda match: (
            match.group(1)
            + strip_end(match.group(2))
        ),
        value,
    )

    if re.fullmatch(
        r'\*\*[^\n]+\*\*',
        value,
    ):
        value = (
            '**'
            + strip_end(value[2:-2])
            + '**'
        )

    return value


class CleanFString(ast.NodeTransformer):
    def visit_Constant(self, node):
        if isinstance(node.value, str):
            node.value = clean_markup(node.value)

        return node


def update_page(source):
    tree = ast.parse(source)

    joined = [
        node
        for node in ast.walk(tree)
        if isinstance(node, ast.JoinedStr)
    ]

    inside_fstrings = {
        id(child)
        for node in joined
        for child in ast.walk(node)
    }

    heading_values = set()

    for node in ast.walk(tree):
        if isinstance(node, ast.Dict):
            for key, value in zip(
                node.keys,
                node.values,
            ):
                if (
                    isinstance(key, ast.Constant)
                    and key.value in {"title", "heading"}
                ):
                    heading_values.add(id(value))

        if (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
        ):
            if (
                node.func.attr in {
                    "title",
                    "header",
                    "subheader",
                }
                and node.args
            ):
                heading_values.add(id(node.args[0]))

        if isinstance(node, ast.Assign):
            heading_assignment = any(
                isinstance(target, ast.Name)
                and target.id in {"title", "heading"}
                for target in node.targets
            )

            if heading_assignment:
                heading_values.add(id(node.value))

    encoded = source.encode("utf-8")
    line_starts = [0]

    for line in encoded.splitlines(keepends=True):
        line_starts.append(
            line_starts[-1] + len(line)
        )

    edits = []

    for node in ast.walk(tree):
        replacement = None

        if (
            isinstance(node, ast.Constant)
            and isinstance(node.value, str)
            and id(node) not in inside_fstrings
        ):
            updated = clean_markup(node.value)

            if id(node) in heading_values:
                updated = strip_end(updated)

            if updated != node.value:
                replacement = repr(updated)

        elif isinstance(node, ast.JoinedStr):
            nested = any(
                node is child
                for parent in joined
                if parent is not node
                for child in ast.walk(parent)
            )

            if nested:
                continue

            before = ast.dump(node)

            CleanFString().visit(node)

            if ast.dump(node) != before:
                replacement = ast.unparse(node)

        if replacement is not None:
            start = (
                line_starts[node.lineno - 1]
                + node.col_offset
            )

            end = (
                line_starts[node.end_lineno - 1]
                + node.end_col_offset
            )

            edits.append((
                start,
                end,
                replacement.encode("utf-8"),
            ))

    for start, end, replacement in sorted(
        edits,
        reverse=True,
    ):
        encoded = (
            encoded[:start]
            + replacement
            + encoded[end:]
        )

    updated = encoded.decode("utf-8")

    ast.parse(updated)

    return updated


def main():
    required = PAGES + [
        STYLESHEET,
        APP / "shared_typography.py",
    ]

    missing = [
        str(path.relative_to(ROOT))
        for path in required
        if not path.is_file()
    ]

    if missing:
        raise SystemExit(
            "Missing files: "
            + ", ".join(missing)
            + "\nThis replaces the Stage 53 script after "
            "the original shared styles were installed."
        )

    originals = {
        path: path.read_text(encoding="utf-8")
        for path in PAGES
    }

    updates = {
        path: update_page(source)
        for path, source in originals.items()
    }

    original_css = STYLESHEET.read_text(
        encoding="utf-8"
    )

    updates[STYLESHEET] = (
        original_css
        if MARKER in original_css
        else original_css + "\n" + DOT_CSS
    )

    originals[STYLESHEET] = original_css

    changed = {
        path: source
        for path, source in updates.items()
        if source != originals[path]
    }

    if not changed:
        print(
            "Green heading dots are already applied. "
            "No files needed changing."
        )
        return

    timestamp = datetime.now().strftime(
        "%Y%m%d_%H%M%S_%f"
    )

    backup = (
        APP
        / "backups"
        / f"heading_dots_53_{timestamp}"
    )

    backup.mkdir(
        parents=True,
        exist_ok=False,
    )

    for path, source in changed.items():
        shutil.copy2(
            path,
            backup / path.name,
        )

        path.write_text(
            source,
            encoding="utf-8",
        )

        print(
            "UPDATED:",
            path.relative_to(ROOT),
        )

    print("BACKUPS:", backup)

    print(
        "One light-green full stop is supplied "
        "by the shared heading style."
    )

    print(
        "Existing final full stops, question marks and "
        "exclamation marks are removed from recognised headings."
    )

    print(
        "Data, quantities, chart calculations "
        "and source records were not changed."
    )


if __name__ == "__main__":
    main()