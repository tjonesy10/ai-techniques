"""Fail if repository Python imports a third-party package missing from requirements.txt.

Stdlib only. Import names that differ from package names are mapped explicitly
(sklearn/scikit-learn, yaml/PyYAML, bs4/beautifulsoup4, PIL/Pillow). Optional
extras and vendored source modules live in tools/declared_imports_ignore.txt.
"""
from __future__ import annotations

import argparse
import ast
import re
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REQUIREMENTS = "requirements.txt"
IGNORE_FILE = Path("tools") / "declared_imports_ignore.txt"
SKIP_DIR_NAMES = {".git", ".venv", "venv", "__pycache__"}

# Import name -> distribution name. Keep the common mismatches even when the
# package is not currently declared, so a later requirements.txt pin still maps.
IMPORT_TO_PACKAGE = {
    "sklearn": "scikit-learn",
    "yaml": "PyYAML",
    "bs4": "beautifulsoup4",
    "PIL": "Pillow",
    "cv2": "opencv-python",
    "dateutil": "python-dateutil",
    "attr": "attrs",
    "dotenv": "python-dotenv",
    "git": "GitPython",
    "Crypto": "pycryptodome",
    "serial": "pyserial",
    "usb": "pyusb",
    "wx": "wxPython",
    "skimage": "scikit-image",
}

REQUIREMENT_NAME = re.compile(r"^\s*([A-Za-z0-9][A-Za-z0-9._-]*)")


def canonicalize(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).lower()


def parse_requirements(path: Path) -> set[str]:
    declared = set()
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.split("#", 1)[0].strip()
        if not line or line.startswith("-"):
            continue
        match = REQUIREMENT_NAME.match(line)
        if not match:
            raise ValueError(f"unparsed requirement in {path}: {raw}")
        declared.add(canonicalize(match.group(1)))
    return declared


def parse_ignore(path: Path) -> dict[str, str]:
    ignored = {}
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        name, _, reason = line.partition("#")
        name = name.strip()
        reason = reason.strip()
        if not name:
            continue
        if not reason:
            raise ValueError(f"ignore entry {name!r} in {path} needs a comment explaining why")
        ignored[name] = reason
    return ignored


def iter_python_files(root: Path):
    for path in sorted(root.rglob("*.py")):
        if any(part in SKIP_DIR_NAMES or part.startswith(".") for part in path.relative_to(root).parts):
            continue
        yield path


def local_module_names(root: Path, files: list[Path]) -> set[str]:
    names = set()
    dirs_with_python = set()
    for path in files:
        names.add(path.stem)
        relative = path.relative_to(root)
        for parent in relative.parents:
            if parent == Path("."):
                break
            dirs_with_python.add(parent)
            names.add(parent.name)
    for directory in dirs_with_python:
        names.add(directory.name)
    return names


def imported_names(path: Path) -> list[tuple[str, int]]:
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    found = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                found.append((alias.name.split(".", 1)[0], node.lineno))
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            found.append((node.module.split(".", 1)[0], node.lineno))
        elif isinstance(node, ast.Call):
            func = node.func
            is_import_module = (
                isinstance(func, ast.Attribute)
                and func.attr == "import_module"
                and isinstance(func.value, ast.Name)
                and func.value.id == "importlib"
            ) or (isinstance(func, ast.Name) and func.id == "__import__")
            if is_import_module and node.args and isinstance(node.args[0], ast.Constant) and isinstance(node.args[0].value, str):
                found.append((node.args[0].value.split(".", 1)[0], node.lineno))
    return found


def declared_import_names(declared_packages: set[str]) -> set[str]:
    names = set(declared_packages)
    for package in declared_packages:
        names.add(package.replace("-", "_"))
    for import_name, package in IMPORT_TO_PACKAGE.items():
        if canonicalize(package) in declared_packages:
            names.add(import_name)
            names.add(canonicalize(import_name))
    return names


def check(root: Path) -> list[str]:
    requirements_path = root / REQUIREMENTS
    ignore_path = root / IGNORE_FILE
    declared = parse_requirements(requirements_path)
    ignored = parse_ignore(ignore_path)
    files = list(iter_python_files(root))
    local = local_module_names(root, files)
    stdlib = set(sys.stdlib_module_names)
    allowed = declared_import_names(declared)

    missing = defaultdict(list)
    errors = []
    for path in files:
        relative = path.relative_to(root).as_posix()
        try:
            imports = imported_names(path)
        except SyntaxError as exc:
            errors.append(f"{relative}: cannot parse Python file: {exc.msg}")
            continue
        for name, lineno in imports:
            if (
                not name
                or name == "__future__"
                or name in stdlib
                or name in local
                or name in ignored
                or name in allowed
                or canonicalize(name) in declared
                or canonicalize(IMPORT_TO_PACKAGE.get(name, name)) in declared
            ):
                continue
            package = IMPORT_TO_PACKAGE.get(name, name)
            missing[package].append(f"{relative}:{lineno} (import {name})")

    for package in sorted(missing):
        errors.append(
            f"undeclared third-party import {package!r} is missing from {REQUIREMENTS}"
        )
        for location in missing[package]:
            errors.append(f"  {location}")
    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    args = parser.parse_args(argv)
    errors = check(args.root.resolve())
    if errors:
        print("Declared-import check failed:", file=sys.stderr)
        for error in errors:
            print(error, file=sys.stderr)
        print(
            "Add the package to requirements.txt, or document an optional extra "
            f"in {IGNORE_FILE.as_posix()} with a comment explaining why.",
            file=sys.stderr,
        )
        return 1
    print("Declared-import check passed: every third-party import is declared or ignored.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
