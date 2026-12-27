"""`coil` refuses at its start to work below a folder whose path is too long for Windows, and says the limit.

    py -I tests/long_path.py COIL SCRATCH

COIL is a `coil.exe` of this repository. SCRATCH is an empty folder with a path below 60 characters. No toolchain is
needed: the refusal comes before anything reads one.
"""

import os
import pathlib
import subprocess
import sys

coil, scratch = (pathlib.Path(word).resolve() for word in sys.argv[1:])
failed = []
# A home that holds its toolchain, as that of a release does.
LONGEST = 80


def check(name: str, holds: bool, detail: str = "") -> None:
    print(f"{'ok  ' if holds else 'FAIL'} {name}{'' if holds else ': ' + detail}", flush=True)
    if not holds:
        failed.append(name)


def run(length: int, *words: str) -> tuple[int, str]:
    """Runs `coil` with a home whose path has `length` characters."""
    home = str(scratch / ("h" * (length - len(str(scratch)) - 1)))
    assert len(home) == length, (home, length)
    environment = {name: value for name, value in os.environ.items() if name == "COIL_PLACES" or not name.startswith("COIL_")}
    done = subprocess.run(
        [str(coil), *words], env=environment | {"COIL_HOME": home}, cwd=scratch, capture_output=True, encoding="utf-8",
        errors="replace",
    )
    return done.returncode, done.stdout + done.stderr


assert len(str(scratch)) < 60, f"{scratch}: give a folder with a shorter path"
scratch.mkdir(parents=True, exist_ok=True)
for words in (("prepare",), ("trial", "lines"), ("build", "lines"), ("exe", "lines", "lines.exe")):
    code, said = run(LONGEST + 1, *words)
    told = f"{LONGEST + 1} characters" in said and f"at most {LONGEST}:" in said
    check(f"{words[0]} is refused in a folder of {LONGEST + 1} characters, by the limit", code == 2 and told, f"{code} {said[-600:]}")
    code, said = run(LONGEST, *words)
    check(f"{words[0]} isn't refused for its path at {LONGEST}", "coil works below" not in said, f"{code} {said[-600:]}")
for words in (("version",), ("help",), ("new", "lines")):
    code, said = run(200, *words)
    check(f"{words[0]} works from any folder", code == 0, f"{code} {said[-600:]}")

print(f"{len(failed)} failed")
sys.exit(1 if failed else 0)
