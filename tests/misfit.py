"""A bugs.toml with a fault is told before anything is proved: the bug, the file and the text that is missing.

    py -I tests/misfit.py COIL PROJECT SCRATCH TOOLCHAIN

PROJECT has `steps`, `buffer` and `words`. SCRATCH doesn't exist yet. TOOLCHAIN is a proved one.
"""

import os
import pathlib
import shutil
import subprocess
import sys

coil, project, scratch, toolchain = (pathlib.Path(word).resolve() for word in sys.argv[1:])
# A test's coil that stands stops every run on what it shares, so a test takes a toolchain of its own.
for given in (toolchain,):
    if given.parent.name == "toolchains" and (given.parent.parent / "current").is_file():
        sys.exit(f"{given} is the installed toolchain that all runs use: give this test a toolchain of its own")
base = {name: value for name, value in os.environ.items() if not name.startswith("COIL_")}
environment = base | {"COIL_HOME": str(scratch / "home"), "COIL_TOOLCHAIN": str(toolchain)}
# No clean-up goes on after a run: the test looks at its folders, and deletes them.
environment["COIL_SWEEP_WAIT"] = "1"
failed = []


def check(name: str, holds: bool, detail: str = "") -> None:
    print(f"{'ok  ' if holds else 'FAIL'} {name}{'' if holds else ': ' + detail}", flush=True)
    if not holds:
        failed.append(name)


def run(*words: str) -> tuple[int, str]:
    done = subprocess.run(
        [str(coil), *words], env=environment, capture_output=True, encoding="utf-8", errors="replace"
    )
    return done.returncode, (done.stdout + done.stderr).replace("\r\n", "\n")


for library in ("steps", "buffer", "words"):
    shutil.copytree(project / library, scratch / "project" / library)
words = scratch / "project/words"
healthy = (words / "bugs.toml").read_text(encoding="utf-8")


def bug(name: str, old: str, more: str = "") -> str:
    return f'\n[[bug]]\nname = "{name}"\nmeaning = "planted"\nold = "{old}"\nnew = "x"\n{more}'


def told(added: str, *asked: str) -> tuple[int, str]:
    (words / "bugs.toml").write_text(healthy + added, encoding="utf-8", newline="\n")
    return run("bugs", str(words), *asked)


code, said = told(bug("gone", "no such text\\nnor this line"))
check("a missing text ends with 1", code == 1, f"{code} {said[-600:]}")
check("the bug and the file are named", "the `old` of gone is not in src/lib.rt" in said, said[-600:])
check("the missing text is shown, line by line", "    no such text\n    nor this line" in said, said[-600:])
check("nothing is opened or proved", not (scratch / "home/states").exists(), "a state was made")
check("nobody blames the machine", "machine" not in said and "no answer" not in said, said[-600:])

code, said = told(bug("twice", "fn "))
check("a text that stands twice is told so", code == 1 and "of twice stands more than once" in said, f"{code} {said[-600:]}")

code, said = told(bug("nowhere", "a", 'file = "src/none.rt"\n'))
check("a file that isn't there is named", code == 1 and "src/none.rt" in said and "nowhere" in said, f"{code} {said[-600:]}")

code, said = told("\n[[bug]]\nname = \"half\"\n")
check("a bug without its keys ends with 1", code == 1 and "half has no `meaning`" in said, f"{code} {said[-600:]}")

(words / "bugs.toml").write_text(healthy + bug("gone", "no such text"), encoding="utf-8", newline="\n")
code, said = run("all", str(scratch / "project"))
check("`all` tells it first", said.startswith("bugs words: NOT as wanted: "), said[:600])
check("`all` ends with 1", code == 1, f"{code} {said[-900:]}")
check("its bugs are not run, the builds are", "bugs words: no answer" not in said and "build words: as wanted" in said, said[-900:])
check("the other library's bugs run", "bugs steps: as wanted" in said, said[-900:])
check("the summary counts it", "bugs: 2 of 3 as wanted" in said, said[-900:])
check("`all` doesn't run it again", "no answer" not in said and "machine" not in said, said[-900:])

code, said = told(bug("gone", "no such text"), "digit_lost")
check("a named bug that fits runs", code == 0 and "1 of 1 bugs are refused" in said, f"{code} {said[-600:]}")

print(f"{len(failed)} failed")
sys.exit(1 if failed else 0)
