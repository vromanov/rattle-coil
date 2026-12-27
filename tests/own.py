"""Coil's own crates: `coil`, and each library that it is built from, as their rules name them.

    py -I tests/own.py

A test that copies coil's sources takes the list from `crates`, so that a new library isn't forgotten. Run as a test,
this asks that each list of the libraries that is written out in the repository names them all.
"""

import pathlib
import re
import sys

REPOSITORY = pathlib.Path(__file__).resolve().parent.parent
# The files that name the libraries for a person or a workflow to check.
LISTED = (
    ".github/workflows/check.yml", ".github/workflows/release.yml", ".github/pull_request_template.md",
    "CONTRIBUTING.md", "README.md",
)


def crates() -> list[str]:
    """`coil` first, then every library that it or another one of them depends on."""
    found = ["coil"]
    # The list grows while it is walked: what a library depends on is read too.
    for name in found:
        for rules in ("BUILD.bazel", "WINDOWS.bazel"):
            file = REPOSITORY / name / rules
            if not file.is_file():
                continue
            for below in re.findall(r'"//crates/([^":]+)', file.read_text(encoding="utf-8")):
                if below not in found:
                    found.append(below)
    return found


def main() -> None:
    libraries = set(crates()) - {"coil"}
    failed = 0
    for name in LISTED:
        # A line that names two of them is a list of them.
        lists = [
            (number, set(re.findall(r"[a-z_]+", line)))
            for number, line in enumerate((REPOSITORY / name).read_text(encoding="utf-8").splitlines(), 1)
            if re.search(r"\bjudge\b.*\bplan\b", line)
        ]
        wrong = [f"line {number} lacks {sorted(libraries - words)}" for number, words in lists if libraries - words]
        holds = bool(lists) and not wrong
        failed += not holds
        print(f"{'ok  ' if holds else 'FAIL'} {name} names each library"
              f"{'' if holds else ': ' + ('; '.join(wrong) or 'it has no list')}")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
