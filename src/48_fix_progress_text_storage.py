# I used this script to fix how the written content on Progress
# is stored in the code so the app can read and display it properly.

import ast
from datetime import datetime
from pathlib import Path
import shutil


ROOT = Path(__file__).resolve().parents[1]
path = ROOT / "app" / "progress_page.py"

marker = "# PROGRESS_TEXT_STORAGE_48"

if not path.is_file():
    raise SystemExit(f"Progress file not found: {path}")

text = path.read_text(encoding="utf-8")

if marker in text:
    raise SystemExit(
        "Stage 48 is already applied. Restart Streamlit."
    )

tree = ast.parse(text)

pandas_import = next(
    (
        node
        for node in tree.body
        if isinstance(node, ast.Import)
        and any(
            alias.name == "pandas"
            and alias.asname == "pd"
            for alias in node.names
        )
    ),
    None,
)

if pandas_import is None:
    raise SystemExit(
        "Expected pandas import was not found. No files changed."
    )

lines = text.splitlines(keepends=True)
changes = []

# Find generic astype("string") conversions.
for node in ast.walk(tree):
    if not (
        isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and node.func.attr == "astype"
    ):
        continue

    dtype = (
        node.args[0]
        if node.args
        else next(
            (
                keyword.value
                for keyword in node.keywords
                if keyword.arg == "dtype"
            ),
            None,
        )
    )

    if isinstance(dtype, ast.Constant) and dtype.value == "string":
        if dtype.lineno != dtype.end_lineno:
            raise SystemExit(
                "Unexpected multiline dtype. No files changed."
            )

        changes.append((
            dtype.lineno - 1,
            dtype.col_offset,
            dtype.end_col_offset,
        ))

if not changes:
    raise SystemExit(
        "No generic string conversions found. No files changed."
    )

# Work backwards so earlier code positions remain valid.
for line_number, start, end in sorted(changes, reverse=True):
    encoded = lines[line_number].encode("utf-8")

    lines[line_number] = (
        encoded[:start]
        + b'pd.StringDtype(storage="python")'
        + encoded[end:]
    ).decode("utf-8")

# Also use Python storage for subsequently inferred text columns.
lines.insert(
    pandas_import.end_lineno,
    "\n"
    + marker
    + "\n"
    + 'pd.set_option("mode.string_storage", "python")\n',
)

updated = "".join(lines)

# Validate before changing the existing file.
ast.parse(updated)

timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")

backup = (
    ROOT
    / "app"
    / "backups"
    / f"progress_before_text_storage_48_{timestamp}.py"
)

backup.parent.mkdir(parents=True, exist_ok=True)
shutil.copy2(path, backup)

path.write_text(updated, encoding="utf-8")

print("Updated:", path)
print("Explicit Python-backed text conversions:", len(changes))
print("Backup:", backup)
print(
    "The design, sidebar, source records and saved outputs "
    "were not changed."
)
print("Restart Streamlit to apply the text-storage setting.")