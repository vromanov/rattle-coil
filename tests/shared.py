"""What all projects share: proved by one run at a time, nothing believed of a run that was killed, and read only.

    py -I tests/shared.py COIL SCRATCH TOOLCHAIN

The project is `steps` of `tests/libs`. SCRATCH is an empty folder on the toolchain's disk: the states and the shared part are
made under it, so none that is in use is touched. Trials only, whose shared steps take about a minute.
"""

import os
import pathlib
import re
import shutil
import subprocess
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from reading import read_now  # noqa: E402
from stand_in import slow  # noqa: E402

coil, scratch, toolchain = (pathlib.Path(word).resolve() for word in sys.argv[1:])
project = pathlib.Path(__file__).resolve().parent / "libs"
# A test's coil that stands stops every run on what it shares, so a test takes a toolchain of its own.
for given in (toolchain,):
    if given.parent.name == "toolchains" and (given.parent.parent / "current").is_file():
        sys.exit(f"{given} is the installed toolchain that all runs use: give this test a toolchain of its own")
base = {name: value for name, value in os.environ.items() if name == "COIL_PLACES" or not name.startswith("COIL_")}
base |= {"COIL_TOOLCHAIN": str(toolchain), "COIL_TIMES": "1", "COIL_SWEEP_WAIT": "1"}
failed = []
# Two worktrees of one project, each with its own state.
for tree in ("one", "two"):
    shutil.copytree(project / "steps", scratch / tree / "steps")


def environment(tree: str, shared: str) -> dict[str, str]:
    return base | {"COIL_STATE": str(scratch / f"state-{shared}-{tree}"), "COIL_SHARED": str(scratch / shared)}


def start(tree: str, shared: str) -> subprocess.Popen:
    return subprocess.Popen(
        [str(coil), "trial", str(scratch / tree / "steps")],
        env=environment(tree, shared), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8",
    )


def steps_run(said: str) -> set[str]:
    """The shared steps whose program ran."""
    return {name for name in re.findall(r"the program of (\S+):", said) if not name.startswith("steps")}


def check(name: str, holds: bool, detail: str = "") -> None:
    print(f"{'ok  ' if holds else 'FAIL'} {name}{'' if holds else ': ' + detail}", flush=True)
    if not holds:
        failed.append(name)


# A run has to be long enough to be met by a second one, and to be killed in the middle.
slow(toolchain, 500)
first = start("one", "together")
first_said = read_now(first)
time.sleep(1)
second = start("two", "together")
said = [all_said() for all_said in (first_said, read_now(second))]
for number, output in enumerate(said, 1):
    (scratch / f"said-together-{number}.txt").write_text(output, encoding="utf-8")
check("two runs at once both pass", first.returncode == 0 and second.returncode == 0, said[0][-300:] + said[1][-300:])
# The lock is held to prove one step. So either run can prove a step and the other waits, but none is proved twice.
check("they meet, and the one that waits says so", any("waiting for another run" in output for output in said),
      said[0][-600:] + said[1][-600:])
both = steps_run(said[0]) & steps_run(said[1])
check("no shared step is proved by both", not both, str(both))
everything = steps_run(said[0]) | steps_run(said[1])
check("and between them they prove what they share", len(everything) > 5, str(everything))

# A run that is killed while a shared step's program runs.
killed = start("one", "killed")
seen = []
while len(seen) < 4:
    line = killed.stdout.readline()
    assert line, "the run ended before it was killed"
    if re.search(r"the program of \S+:", line):
        seen.append(line)
time.sleep(1)
killed.kill()
rest = killed.communicate()[0]
after = start("two", "killed")
said_after = after.communicate()[0]
(scratch / "said-after-the-kill.txt").write_text(said_after, encoding="utf-8")
ran = steps_run(said_after)
done = steps_run("".join(seen) + rest)
check("after a killed run the next passes", after.returncode == 0, said_after[-600:])
check("it takes what was finished", not (ran & done), str(ran & done))
check("and runs all that wasn't", ran == everything - done, f"ran {len(ran)}, finished before {len(done)}, all {len(everything)}")

slow(toolchain, 0)

# The container may read the shared part, and nothing more.
(part,) = [folder for folder in (scratch / "together").iterdir() if (folder / "used").exists()]
for path in (part / "store", next(path for path in (part / "store").rglob("*.rti"))):
    rights = subprocess.run(["icacls", str(path)], capture_output=True, text=True, errors="replace").stdout
    containers = [line for line in rights.splitlines() if "S-1-15-" in line]
    check(
        f"only a read is granted on {path.name}",
        bool(containers) and all(re.search(r"\(RX\)\s*$", line) for line in containers),
        rights,
    )

print(f"{len(failed)} failed")
sys.exit(1 if failed else 0)
