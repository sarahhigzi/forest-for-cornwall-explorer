# I used this script to connect the Delivery page to the rest
# of the dashboard so people could open it from the app.

import ast
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAGE = ROOT / "app/delivery_page.py"
MARKER = "# DELIVERY_IMAGE_PATHS_35"

HELPER = """def asset35(*names):
    directory = ROOT / 'app/assets/images'
    for name in names:
        path = directory / name
        if path.is_file():
            return path
    return None
"""

HEADER = (
    "art = image_tag("
    "asset35("
    "'delivery_coastal_hero_v3.png',"
    "'Cornish farmland with spatial layers-1.png',"
    "'delivery_planting_mosaic_hero.png'"
    "),"
    "alt='AI-generated Cornish coastal planting landscape',"
    "css_class='dl-art',lazy=False)"
)

FOOTER = (
    "photo = image_tag("
    "asset35("
    "'delivery_coastal_footer_v3.png',"
    "'delivery_coastal_footer_v2.png',"
    "'progress_coastal_footer.png',"
    "'cornwall_coast.png'"
    "),"
    "alt='AI-generated Cornish woodland and estuary panorama'"
    ")"
)

STYLE = '''
# DELIVERY_IMAGE_PATHS_35
STYLE += """<style>
.st-key-delivery_design .dl-art {
    object-fit:contain;
    object-position:center;
    mask-image:none!important;
    -webkit-mask-image:none!important;
}
</style>"""
'''


def main():
    original = PAGE.read_text(encoding="utf-8")

    if MARKER in original:
        print("Delivery already uses the images folder.")
        return

    tree = ast.parse(original)
    edits = []

    for node in tree.body:
        if (
            isinstance(node, ast.FunctionDef)
            and node.name == "asset35"
        ):
            edits.append((
                node.lineno,
                node.end_lineno,
                HELPER,
            ))

    delivery = next(
        node for node in tree.body
        if isinstance(node, ast.FunctionDef)
        and node.name == "delivery"
    )

    for node in ast.walk(delivery):
        if not (
            isinstance(node, ast.Assign)
            and isinstance(node.value, ast.Call)
            and isinstance(node.value.func, ast.Name)
            and node.value.func.id == "image_tag"
        ):
            continue

        names = {
            target.id
            for target in node.targets
            if isinstance(target, ast.Name)
        }

        replacement = (
            HEADER if "art" in names
            else FOOTER if "photo" in names
            else None
        )

        if replacement:
            edits.append((
                node.lineno,
                node.end_lineno,
                " " * node.col_offset
                + replacement + "\n",
            ))

    if len(edits) != 3:
        raise SystemExit(
            "Expected Delivery image sections "
            "were not found. No files changed."
        )

    lines = original.splitlines(keepends=True)
    for first, last, replacement in sorted(
        edits, reverse=True
    ):
        lines[first-1:last] = [replacement]

    updated = (
        "".join(lines).rstrip()
        + "\n\n"
        + STYLE
    )
    ast.parse(updated)

    backups = ROOT / "app/backups"
    backups.mkdir(parents=True, exist_ok=True)

    stamp = datetime.now().strftime(
        "%Y%m%d_%H%M%S_%f"
    )
    backup = backups / (
        "delivery_before_image_paths_35_"
        + stamp + ".py"
    )

    backup.write_text(original, encoding="utf-8")
    PAGE.write_text(updated, encoding="utf-8")

    print("Updated:", PAGE)
    print("Backup:", backup)
    print("Images folder: app/assets/images/")
    print("Header: delivery_coastal_hero_v3.png")
    print("Footer: delivery_coastal_footer_v3.png")


if __name__ == "__main__":
    main()