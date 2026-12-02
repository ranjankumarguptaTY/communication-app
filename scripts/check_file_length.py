"""Fail if any source file exceeds the 500-line project rule.

Usage:  python scripts/check_file_length.py
"""

from __future__ import annotations

import sys
from pathlib import Path

MAX_LINES = 500
ROOT = Path(__file__).resolve().parent.parent
SUFFIXES = {".py", ".ts", ".tsx", ".js", ".jsx", ".css"}
SKIP_PARTS = {
    ".venv", "node_modules", "__pycache__", "dist", "build", ".git",
    ".pytest_cache", ".ruff_cache", "coverage",
}


def offenders() -> list[tuple[Path, int]]:
    found: list[tuple[Path, int]] = []
    for path in ROOT.rglob("*"):
        if path.suffix not in SUFFIXES or not path.is_file():
            continue
        if SKIP_PARTS & set(path.parts):
            continue
        count = sum(1 for _ in path.open(encoding="utf-8", errors="replace"))
        if count > MAX_LINES:
            found.append((path.relative_to(ROOT), count))
    return sorted(found, key=lambda item: -item[1])


def main() -> int:
    found = offenders()
    if not found:
        print(f"OK - every source file is within {MAX_LINES} lines.")
        return 0
    print(f"{len(found)} file(s) exceed the {MAX_LINES}-line limit:")
    for path, count in found:
        print(f"  {count:>5}  {path.as_posix()}")
    return 1


if __name__ == "__main__":
    sys.exit(main())
