#!/usr/bin/env python3
"""Find error handlers that silently drop the error, in the lines a PR adds.

Reads ``git diff --unified=0`` on stdin to learn which lines are new, then matches
whole files, so a handler split over several lines is found too. A handler with a
comment inside it counts as explained and is not reported.

Prints one ``LANGUAGE<TAB>FILE:LINE<TAB>CODE`` row per finding.
"""

import re
import sys
from pathlib import Path

PYTHON = re.compile(
    r"^[ \t]*except(?:[ \t]+(?:Exception|BaseException)(?:[ \t]+as[ \t]+\w+)?)?[ \t]*:"
    r"\s*(?:pass|continue|return(?:[ \t]+None)?)[ \t]*$",
    re.MULTILINE,
)
BRACES = re.compile(r"\bcatch\s*(?:\([^)]*\)\s*)?\{\s*\}")

BY_SUFFIX = {
    ".py": ("python", PYTHON),
    ".java": ("java/cs", BRACES),
    ".cs": ("java/cs", BRACES),
}
BY_SUFFIX |= {suffix: ("js/ts", BRACES) for suffix in (".js", ".jsx", ".ts", ".tsx")}

HUNK = re.compile(r"^@@ -\S+ \+(\d+)(?:,(\d+))? @@")


def added_lines(diff: str) -> dict[str, set[int]]:
    """Map each changed file to the line numbers the diff adds."""
    added: dict[str, set[int]] = {}
    path = previous = ""
    for line in diff.splitlines():
        if line.startswith("+++ ") and previous.startswith("--- "):
            # Git ends a name that has a space with a tab. Anything that is not
            # `b/...` is a deleted file or a quoted name: nothing to match.
            path = (
                line[len("+++ b/") :].rstrip("\t") if line.startswith("+++ b/") else ""
            )
        elif path and (hunk := HUNK.match(line)):
            start, count = int(hunk[1]), int(hunk[2] or 1)
            added.setdefault(path, set()).update(range(start, start + count))
        previous = line
    return added


def main() -> None:
    for path, new in added_lines(sys.stdin.read()).items():
        rule = BY_SUFFIX.get(Path(path).suffix)
        if rule is None or not Path(path).is_file():
            continue
        language, pattern = rule
        text = Path(path).read_text(encoding="utf-8", errors="replace")
        for match in pattern.finditer(text):
            first = text.count("\n", 0, match.start()) + 1
            last = text.count("\n", 0, match.end()) + 1
            if not new.isdisjoint(range(first, last + 1)):
                print(
                    language,
                    f"{path}:{first}",
                    " ".join(match[0].split())[:100],
                    sep="\t",
                )


if __name__ == "__main__":
    main()
