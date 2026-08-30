from pathlib import Path

FIXES = [
    ("from langchain.schema.runnable import", "from langchain_core.runnables import"),
    ("from langchain.schema import", "from langchain_core.documents import"),
    ("from langchain.prompts import", "from langchain_core.prompts import"),
    ("from langchain.output_parsers import", "from langchain_core.output_parsers import"),
]

# Never scan or modify these folders
SKIP_DIRS = {"venv", "env", ".venv", ".git", "__pycache__", "node_modules", "build", "dist"}

def project_py_files(root: Path):
    for py_file in root.rglob("*.py"):
        # Skip anything inside a forbidden directory
        if any(part in SKIP_DIRS for part in py_file.parts):
            continue
        if py_file.name == "fix_imports.py":
            continue
        yield py_file

changed = 0
for py_file in project_py_files(Path(".")):
    try:
        text = py_file.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        print("skipped (not utf-8):", py_file)
        continue
    except OSError as e:
        print("skipped (unreadable):", py_file, e)
        continue

    new_text = text
    for old, new in FIXES:
        new_text = new_text.replace(old, new)

    if new_text != text:
        py_file.write_text(new_text, encoding="utf-8")
        print("fixed:", py_file)
        changed += 1

print(f"done — {changed} file(s) updated")