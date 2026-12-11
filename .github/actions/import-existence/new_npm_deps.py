#!/usr/bin/env python3
"""Print the npm packages that a package.json adds or moves to another version.

Usage: new_npm_deps.py BASE_FILE HEAD_FILE

Only dependency tables are read, so a script name is never mistaken for a package.
Packages that do not come from the registry (workspace, file, git, URL) are left
out; an ``npm:`` alias gives the package it points to. BASE_FILE may be empty when
the manifest is new. One name per line, sorted.
"""

import json
import re
import sys
from pathlib import Path

TABLES = ("dependencies", "devDependencies", "optionalDependencies", "peerDependencies")
# The callers put each name into a URL, so print only names npm itself allows.
NAME = re.compile(r"(@[\w.~-]+/)?[\w.~-]+")


def registry_packages(manifest: str) -> set[tuple[str, str]]:
    text = Path(manifest).read_text(encoding="utf-8")
    data = json.loads(text) if text.strip() else {}
    found = set()
    for table in TABLES:
        for name, spec in (data.get(table) or {}).items():
            if spec.startswith("npm:"):
                name = re.sub(r"(?<!^)@.*", "", spec.removeprefix("npm:"))
            elif ":" in spec or "/" in spec:
                continue
            if NAME.fullmatch(name):
                found.add((name, spec))
    return found


base, head = sys.argv[1:]
for package in sorted(
    {name for name, _ in registry_packages(head) - registry_packages(base)}
):
    print(package)
