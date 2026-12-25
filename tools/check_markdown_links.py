"""Check relative markdown links in repository documentation. Stdlib only."""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

LINK = re.compile(r"(?<!!)\[([^\]]*)\]\(([^)]+)\)")
SKIP_PREFIXES = ("http://", "https://", "mailto:", "irc://")


def iter_markdown(root: Path):
    for path in sorted(root.rglob("*.md")):
        if any(part.startswith(".") for part in path.relative_to(root).parts):
            continue
        yield path


def check(root: Path) -> list[str]:
    errors = []
    for path in iter_markdown(root):
        text = path.read_text(encoding="utf-8")
        for match in LINK.finditer(text):
            target = match.group(2).strip()
            if not target or target.startswith("#") or target.startswith(SKIP_PREFIXES):
                continue
            if target.startswith("<") and target.endswith(">"):
                target = target[1:-1]
            href = target.split()[0]
            href = href.split("#", 1)[0]
            if not href or href.startswith(SKIP_PREFIXES):
                continue
            resolved = (path.parent / href).resolve()
            try:
                resolved.relative_to(root.resolve())
            except ValueError:
                errors.append(f"{path.relative_to(root)}: link escapes repository: {target}")
                continue
            if not resolved.exists():
                errors.append(f"{path.relative_to(root)}: missing link target {target}")
    return errors


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", nargs="?", type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args(argv)
    errors = check(args.root.resolve())
    if errors:
        print("\n".join(errors), file=sys.stderr)
        print(f"INVALID: {len(errors)} broken markdown link(s)", file=sys.stderr)
        return 1
    print("VALID: internal markdown links resolve")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
