# I used this script to connect the redesigned Progress page
# to the dashboard so the app could show the updated page.

import ast
from pathlib import Path
from datetime import datetime
import shutil


ROOT = Path(__file__).resolve().parents[1]

path = ROOT / "app" / "app.py"
page = ROOT / "app" / "progress_page.py"

if not path.is_file() or not page.is_file():
    raise SystemExit(
        "Save app/progress_page.py first, then run this script "
        "from your project."
    )

text = path.read_text(encoding="utf-8")

ast.parse(page.read_text(encoding="utf-8"))

marker = "# PROGRESS_DESIGN_ROUTE_46"

if marker in text:
    print(
        "Progress is already connected. "
        "Restart Streamlit to load the saved page."
    )
    raise SystemExit(0)

tree = ast.parse(text)

anchor = next(
    (
        node
        for node in tree.body
        if isinstance(node, ast.Expr)
        and isinstance(node.value, ast.Call)
        and isinstance(node.value.func, ast.Attribute)
        and node.value.func.attr == "set_page_config"
    ),
    None,
)

if anchor is None:
    raise SystemExit(
        "Could not find the page configuration. "
        "No files changed; share app/app.py so its route can be checked."
    )

block = '''
# PROGRESS_DESIGN_ROUTE_46
if st.query_params.get("page", "Home") == "Progress":
    from progress_page import progress as _progress_design
    from data import load_all_projects, load_map_projects

    _progress_design(load_all_projects(), load_map_projects())
    st.stop()
'''

lines = text.splitlines(keepends=True)

updated = (
    "".join(lines[:anchor.end_lineno])
    + "\n"
    + block
    + "\n"
    + "".join(lines[anchor.end_lineno:])
)

ast.parse(updated)

timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")

backup = (
    ROOT
    / "app"
    / "backups"
    / f"app_before_progress_46_{timestamp}.py"
)

backup.parent.mkdir(parents=True, exist_ok=True)

shutil.copy2(path, backup)

path.write_text(updated, encoding="utf-8")

print("Updated:", path)
print("Backup:", backup)
print(
    "Progress uses the new page directly. "
    "Your prepared data and outputs were not changed."
)
