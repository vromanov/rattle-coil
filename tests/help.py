"""`docs/commands.md` has each command that `coil help` lists, with the same options, and no other.

    py -I tests/help.py COIL

COIL is a `coil.exe` of this repository. A command of the document is a `coil ...` in the first cell of a table's row.
"""

import pathlib
import re
import subprocess
import sys

coil = pathlib.Path(sys.argv[1]).resolve()
document = pathlib.Path(__file__).resolve().parent.parent / "docs/commands.md"
failed = []


def check(name: str, holds: bool, detail: str = "") -> None:
    print(f"{'ok  ' if holds else 'FAIL'} {name}{'' if holds else ': ' + detail}", flush=True)
    if not holds:
        failed.append(name)


def commands(forms: list[str]) -> dict[str, set[str]]:
    """The options of each command, over all the forms in which it is written."""
    found: dict[str, set[str]] = {}
    for form in forms:
        words = form.split()[1:]
        # `coil --help` is another way to write a command, and not one of its own.
        if words and not words[0].startswith("--"):
            found.setdefault(words[0], set()).update(re.findall(r"--[a-z]+", form))
    return found


done = subprocess.run([str(coil), "help"], capture_output=True, encoding="utf-8", errors="replace")
check("`coil help` ends with 0", done.returncode == 0, f"{done.returncode} {done.stderr[-600:]}")
listed = commands(re.findall(r"coil [^\r\n]+", done.stdout))
rows = [line.split(" | ")[0] for line in document.read_text(encoding="utf-8").splitlines() if line.startswith("| `coil ")]
written = commands([form for row in rows for form in re.findall(r"`(coil [^`]+)`", row)])
check("both name some commands", len(listed) > 10 and len(written) > 10, f"{len(listed)} {len(written)}")
check("each listed command is in the document", not listed.keys() - written.keys(), str(sorted(listed.keys() - written.keys())))
check("and no other", not written.keys() - listed.keys(), str(sorted(written.keys() - listed.keys())))
differ = {name: (sorted(listed[name]), sorted(written[name])) for name in listed.keys() & written.keys() if listed[name] != written[name]}
check("with the same options", not differ, f"help, document: {differ}")

print(f"{len(failed)} failed")
sys.exit(1 if failed else 0)
