"""`trial --cost` names the dearest declarations, checked anew each time, and leaves a plain trial as it was.

    py -I tests/trial_cost.py COIL SCRATCH TOOLCHAIN

SCRATCH is a folder that doesn't exist yet. TOOLCHAIN is a proved one, whose `antt.dll` knows RATTLE_TIMES.
"""

import os
import pathlib
import subprocess
import sys

coil, scratch, toolchain = (pathlib.Path(word).resolve() for word in sys.argv[1:4])
# A test's coil that stands stops every run on what it shares, so a test takes a toolchain of its own.
for given in (toolchain,):
    if given.parent.name == "toolchains" and (given.parent.parent / "current").is_file():
        sys.exit(f"{given} is the installed toolchain that all runs use: give this test a toolchain of its own")
scratch.mkdir()
environment = dict(os.environ, COIL_STATE=str(scratch / "state"), COIL_TOOLCHAIN=str(toolchain), COIL_HOME=str(scratch / "home"))
# No clean-up goes on after a run: the test looks at its folders, and deletes them.
environment["COIL_SWEEP_WAIT"] = "1"
environment.pop("RATTLE_TIMES", None)
failed = []

HEAD = "million checking steps"
COLUMNS = "  million  share  clock  declaration"


def check(name: str, holds: bool, detail: str = "") -> None:
    print(f"{'ok  ' if holds else 'FAIL'} {name}{'' if holds else ': ' + detail[-700:]}", flush=True)
    if not holds:
        failed.append(name)


def run(*words: str) -> tuple[int, str]:
    done = subprocess.run([str(coil), *words], cwd=scratch, env=environment, capture_output=True, encoding="utf-8", errors="replace")
    return done.returncode, done.stdout + done.stderr


def table(said: str) -> list[str]:
    lines = said.splitlines()
    # The rows are indented, and what follows the table is not.
    return [line for line in lines[lines.index(COLUMNS) + 1:] if line.startswith("  ")] if COLUMNS in lines else []


code, said = run("new", "crates/counter")
check("a new crate is made", code == 0, said)

code, first = run("trial", "crates/counter", "--cost")
check("--cost passes as a trial does", code == 0, first)
check("--cost says the steps in all", HEAD in first, first)
check("--cost names at most 10 declarations", 0 < len(table(first)) <= 10, first)
check("--cost prints no line of the checker's", "TIME\t" not in first, first)

code, plain = run("trial", "crates/counter")
check("a plain trial after it passes", code == 0, plain)
check("a plain trial says nothing of costs", "TIME\t" not in plain and HEAD not in plain, plain)

code, again = run("trial", "crates/counter", "--cost")
steps = [line.split()[0] for line in table(first)]
check("--cost checks anew, with the same steps", code == 0 and [line.split()[0] for line in table(again)] == steps, again)

print(f"{len(failed)} failed")
sys.exit(1 if failed else 0)
