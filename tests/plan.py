"""`coil plan` and `coil plan-trial` take the folders that every other command takes, and `coil all` refuses one that
holds no library.

    py -I tests/plan.py COIL SCRATCH TOOLCHAIN

COIL is a `coil.exe` of this repository. SCRATCH is an empty folder. TOOLCHAIN gives the logic and the libraries.
"""

import os
import pathlib
import subprocess
import sys

coil, scratch, toolchain = (pathlib.Path(word).resolve() for word in sys.argv[1:])
environment = {name: value for name, value in os.environ.items() if not name.startswith("COIL_")}
environment |= {"COIL_HOME": str(scratch / "home"), "COIL_TOOLCHAIN": str(toolchain), "COIL_SWEEP_WAIT": "1"}
failed = []


def check(name: str, holds: bool, detail: str = "") -> None:
    print(f"{'ok  ' if holds else 'FAIL'} {name}{'' if holds else ': ' + detail}", flush=True)
    if not holds:
        failed.append(name)


def run(folder: pathlib.Path, *words: str) -> tuple[int, str]:
    done = subprocess.run([str(coil), *words], cwd=folder, env=environment, capture_output=True, encoding="utf-8")
    return done.returncode, done.stdout + done.stderr


def steps(said: str) -> list[str]:
    return [line for line in said.splitlines() if line.startswith("step ")]


one, other = scratch / "one", scratch / "other"
for project in (one, other):
    project.mkdir(parents=True)
code, said = run(one, "new", "fresh")
check("a new library is made", code == 0, said)
code, said = run(other, "new", "second")
check("and one in another folder", code == 0, said)

code, build = run(one, "plan", "fresh")
check("its build is planned", code == 0 and len(steps(build)) > 1, f"{code} {build[-400:]}")
code, trial = run(one, "plan-trial", "fresh")
check("its trial is a shorter plan", code == 0 and 0 < len(steps(trial)) < len(steps(build)), f"{code} {trial[-400:]}")
code, said = run(scratch, "plan", str(one / "fresh"))
check("the folder it is asked from changes nothing", code == 0 and said == build, f"{code} {said[-400:]}")
code, said = run(one, "plan", "fresh/", "steps")
check("two libraries of a project share their steps", code == 0 and len(steps(said)) == len(steps(build)), f"{code} {said[-400:]}")

code, said = run(one, "plan", "fresh", "../other/second")
check("libraries of two projects are refused", code == 2 and "ask for each project alone" in said, f"{code} {said[-400:]}")
code, said = run(one, "plan", "nowhere")
check("a folder that isn't there is named", code == 2 and "there is no folder" in said and "nowhere" in said, f"{code} {said[-400:]}")
code, said = run(one, "plan")
check("without a folder the usage is shown", code == 2 and "coil plan FOLDER..." in said, f"{code} {said[-400:]}")

(scratch / "empty").mkdir()
code, said = run(scratch, "all", "one", "empty")
check("`all` refuses a folder without libraries beside another", code == 2 and "no library in empty" in said, f"{code} {said[-400:]}")
(scratch / "whole").mkdir()
other.rename(scratch / "whole" / "crates")
code, said = run(scratch, "all", "one", "whole")
check("and says where they lie", code == 2 and "no library in whole: its libraries lie in whole/crates" in said, f"{code} {said[-400:]}")

print(f"{len(failed)} failed")
sys.exit(1 if failed else 0)
