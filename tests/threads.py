"""What the pool does on threads changes nothing that `all` says, and a file that a thread can't read is an error of
the run, for which no earlier digest stands in.

    py -I tests/threads.py COIL SCRATCH TOOLCHAIN

The project is a copy of `tests/libs`. SCRATCH doesn't exist yet. TOOLCHAIN is a proved one of the test's own: the test
takes the right to read one of its shared files away for the time of a run.
"""

import os
import pathlib
import re
import shutil
import subprocess
import sys

coil, scratch, toolchain = (pathlib.Path(word).resolve() for word in sys.argv[1:])
project = pathlib.Path(__file__).resolve().parent / "libs"
# A test's coil that stands stops every run on what it shares, so a test takes a toolchain of its own.
for given in (toolchain,):
    if given.parent.name == "toolchains" and (given.parent.parent / "current").is_file():
        sys.exit(f"{given} is the installed toolchain that all runs use: give this test a toolchain of its own")
base = {name: value for name, value in os.environ.items() if name == "COIL_PLACES" or not name.startswith("COIL_")}
crates = scratch / "project"
failed = []


def check(name: str, holds: bool, detail: str = "") -> None:
    print(f"{'ok  ' if holds else 'FAIL'} {name}{'' if holds else ': ' + detail}", flush=True)
    if not holds:
        failed.append(name)


def run(home: str, threads: int) -> tuple[int, str]:
    environment = base | {
        "COIL_HOME": str(scratch / home), "COIL_TOOLCHAIN": str(toolchain), "COIL_THREADS": str(threads),
        "COIL_SWEEP_WAIT": "1",
    }
    done = subprocess.run(
        [str(coil), "all", str(crates)], env=environment, capture_output=True, encoding="utf-8", errors="replace"
    )
    return done.returncode, (done.stdout + done.stderr).replace("\r\n", "\n")


def without_times(said: str, home: str) -> str:
    """What a run said, with the name of its home, its seconds and its notes of a wait taken out: a busy computer waits."""
    told = "".join(line for line in said.splitlines(keepends=True) if not line.startswith("coil: waiting for "))
    return re.sub(r"\b\d+(\.\d+)? s\b", "N s", told.replace(home, "HOME"))


for library in ("steps", "buffer", "words"):
    shutil.copytree(project / library, crates / library)

# The first run proves what all projects share, so that the two that are compared begin alike.
code, said = run("warm", 4)
check("the project passes", code == 0, f"{code} {said[-900:]}")
one_code, one = run("one", 1)
many_code, many = run("many", 16)
check("1 thread and 16 give the same status", one_code == many_code == 0, f"{one_code} {many_code} {many[-600:]}")
first, second = without_times(one, "one"), without_times(many, "many")
differ = next((f"{a!r} / {b!r}" for a, b in zip(first.splitlines(), second.splitlines()) if a != b), "one is longer")
check("1 thread and 16 say the same", first == second, differ[:900])

# A large shared file is written anew, so that what was read of it counts no more, and may then not be read. A file that
# another program holds would be waited for, in each command that reads it: that is another test's matter.
[held] = toolchain.glob("proved/*/store/external/rattle+/library/core/core.theorem")
os.utime(held)
shutil.rmtree(scratch / "one" / "answers")
everybody = "*S-1-1-0"
subprocess.run(["icacls", str(held), "/deny", f"{everybody}:(RD)"], check=True, capture_output=True)
try:
    code, said = run("one", 4)
finally:
    subprocess.run(["icacls", str(held), "/remove:d", everybody], check=True, capture_output=True)
told = [line for line in said.splitlines() if "isn't proved side by side" in line]
check("the pool says which file it couldn't read", any("core.theorem can't be read" in line for line in told), said[-900:])
check("the run ends as failed", code != 0, f"{code} {said[-900:]}")
code, said = run("one", 4)
check("once the file can be read, the run passes", code == 0, f"{code} {said[-900:]}")

print(f"{len(failed)} failed")
sys.exit(1 if failed else 0)
