"""The second names that `coil` gives: no run changes a file through one.

    py -I tests/twins.py COIL SCRATCH TOOLCHAIN

The project is a copy of `tests/libs`, made in SCRATCH, which doesn't exist yet or is empty. A planted bug's cache of AnTT
names the compiled modules of the healthy library's. In a stage, the inputs that are not the project's are second names
of the kept files and of the toolchain's: the container may only read those.
"""

import hashlib
import os
import pathlib
import shutil
import subprocess
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from stand_in import slow  # noqa: E402

coil, scratch, toolchain = (pathlib.Path(word).resolve() for word in sys.argv[1:])
project, state = scratch / "project", scratch / "state"
shutil.copytree(pathlib.Path(__file__).resolve().parent / "libs", project)
# A test's coil that stands stops every run on what it shares, so a test takes a toolchain of its own.
for given in (toolchain,):
    if given.parent.name == "toolchains" and (given.parent.parent / "current").is_file():
        sys.exit(f"{given} is the installed toolchain that all runs use: give this test a toolchain of its own")
environment = {name: value for name, value in os.environ.items() if name == "COIL_PLACES" or not name.startswith("COIL_")}
environment |= {"COIL_STATE": str(state), "COIL_TOOLCHAIN": str(toolchain), "COIL_HOME": f"{state}-home"}
# No clean-up goes on after a run: the test looks at its folders, and deletes them.
environment["COIL_SWEEP_WAIT"] = "1"
words = project / "words"
two = ["digit_lost", "leading_zero"]
failed = []


def check(name: str, holds: bool, detail: str = "") -> None:
    print(f"{'ok  ' if holds else 'FAIL'} {name}{'' if holds else ': ' + detail}", flush=True)
    if not holds:
        failed.append(name)


def run(command: str, *bugs: str) -> tuple[int, str]:
    # Bugs are made to run each time: a kept answer runs none.
    again = ["--again"] if command == "bugs" else []
    done = subprocess.run(
        [str(coil), command, str(words), *bugs, *again], env=environment, capture_output=True, encoding="utf-8", errors="replace"
    )
    return done.returncode, done.stdout + done.stderr


def modules(bugs: bool) -> list[pathlib.Path]:
    """The compiled modules in the caches of the trials of `words`: the healthy library's, or those of the bugs' copies."""
    root = state / "stage/words"
    return [
        pathlib.Path(folder) / file
        for folder, _, files in os.walk(root)
        if any(part.endswith(".trial.cache") for part in pathlib.Path(folder).parts)
        and pathlib.Path(folder).relative_to(root).parts[0].startswith("bug") == bugs
        for file in files
        if file.endswith(".oantt") and "carried" not in pathlib.Path(folder).parts
    ]


def digests(files: list[pathlib.Path]) -> dict[pathlib.Path, str]:
    return {file: hashlib.sha256(file.read_bytes()).hexdigest() for file in files}


code, said = run("trial")
check("the library passes", code == 0, said[-400:])
healthy = digests(modules(bugs=False))
check("its trial left compiled modules", bool(healthy), "none under stage/words")

code, said = run("bugs", *two)
check("both bugs are refused", code == 0 and "2 of 2 bugs are refused" in said, said[-600:])
(line,) = [line for line in (state / "logs/times.log").read_text().splitlines() if "the caches of the copies:" in line][-1:]
linked = int(line.split("copies:")[1].split()[0])
check("the copies name the healthy modules", linked > 0, line)
check("and the healthy modules are as they were", digests(modules(bugs=False)) == healthy)

# What a prover that writes a module in place would do: the run must see it and give no answer.
# The copies take long enough to be found at work on a loaded computer: they end two seconds after their caches are there.
slow(toolchain, 2000)
running = subprocess.Popen(
    [str(coil), "bugs", str(words), *two, "--again"], env=environment, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
    encoding="utf-8", errors="replace",
)
while not any((state / "stage/words").glob("bug*/**/*.oantt")) and running.poll() is None:
    time.sleep(0.05)
if running.poll() is None:
    with modules(bugs=False)[0].open("ab") as module:
        module.write(b"x")
said = running.communicate()[0]
slow(toolchain, 0)
check(
    "a changed healthy module ends the run with no answer",
    running.returncode == 2 and "changed the healthy library's cache" in said, f"{running.returncode} {said[-600:]}",
)
code, said = run("bugs", *two)
check("run again, both are refused", code == 0 and "2 of 2 bugs are refused" in said, f"{code} {said[-600:]}")

# The files of a stage that have another name: what the container may do with each.
other = [
    pathlib.Path(folder) / file
    for folder, _, files in os.walk(state / "stage")
    for file in files
    if not file.endswith(".oantt") and os.stat(pathlib.Path(folder) / file).st_nlink > 1
]
listed = "\n".join(
    subprocess.run(["icacls", str(file)], capture_output=True, encoding="oem", errors="replace").stdout for file in other
)
# A grant to a container or a capability, and what it holds: only reading and running.
grants = [line.strip().split(":", 1)[1] for line in listed.splitlines() if "S-1-15-" in line or "APPLICATION PACKAGE" in line]
check("stages name files of others", len(other) > 100, str(len(other)))
check("the container has grants on them", bool(grants), listed[-600:])
writable = sorted({grant for grant in grants if not grant.endswith("(RX)")})
check("and each is to read, none to change", not writable, str(writable))

print(f"{len(failed)} failed")
sys.exit(1 if failed else 0)
