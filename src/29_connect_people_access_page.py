# I used this script to connect the People and Access page
# to the dashboard so it could be opened from within the app.

import ast
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
path = ROOT / 'app/people_page.py'
module = ROOT / 'app/access_analysis.py'
if not module.is_file():
    raise SystemExit('Save app/access_analysis.py first.')
text = path.read_text(encoding='utf-8')
tree = ast.parse(text)
function = next((node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == 'people'), None)
if function is None:
    raise SystemExit('The people() function was not found. No files changed.')
matches = [node for node in ast.walk(function) if isinstance(node, ast.If)
           and isinstance(node.test, ast.Compare)
           and isinstance(node.test.left, ast.Name) and node.test.left.id == 'section'
           and len(node.test.ops) == 1 and isinstance(node.test.ops[0], ast.Eq)
           and len(node.test.comparators) == 1
           and isinstance(node.test.comparators[0], ast.Constant)
           and node.test.comparators[0].value == 'Access & evidence']
if len(matches) != 1:
    raise SystemExit('Access branch not found uniquely. No files changed; send the current people_page.py.')
node = matches[0]
lines = text.splitlines(keepends=True)
indent = ' ' * (node.col_offset + 4)
replacement = ''.join(indent + line + '\n' for line in
                      ['from access_analysis import render_access', 'render_access(mapped)', 'return'])
updated = ''.join(lines[:node.body[0].lineno-1]) + replacement + ''.join(lines[node.body[-1].end_lineno:])
ast.parse(updated)
backup = ROOT / 'app/backups/people_page_before_access_analysis.py'
backup.parent.mkdir(parents=True, exist_ok=True)
if not backup.exists():
    shutil.copy2(path, backup)
path.write_text(updated, encoding='utf-8')
print('Updated:', path)
print('Backup:', backup)
print('Existing map colours and page styling retained. Raw data unchanged.')
