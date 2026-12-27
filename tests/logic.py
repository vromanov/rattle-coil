"""New digests of the logic drop the trial's cache, also when the steps below the trial ran first.

    py -I tests/logic.py COIL PROJECT SCRATCH TOOLCHAIN

PROJECT has `steps`, `buffer` and `words`. SCRATCH is an empty folder. The test makes the list of the logic's digests
in the shared part of TOOLCHAIN stale, and `coil` writes it anew: give it a toolchain that no other run takes
meanwhile. A file that the test puts into the trial's cache stays while the logic is the same, and is gone once the
list was stale: else the trial started from a cache of other logic.
"""

import os
import pathlib
import shutil
import subprocess
import sys
import tomllib

coil, project, scratch, toolchain = (pathlib.Path(word).resolve() for word in sys.argv[1:])
# A test's coil that stands stops every run on what it shares, so a test takes a toolchain of its own.
for given in (toolchain,):
    if given.parent.name == "toolchains" and (given.parent.parent / "current").is_file():
        sys.exit(f"{given} is the installed toolchain that all runs use: give this test a toolchain of its own")
environment = {name: value for name, value in os.environ.items() if not name.startswith("COIL_")}
environment |= {"COIL_HOME": str(scratch), "COIL_TOOLCHAIN": str(toolchain)}
# No clean-up goes on after a run: the test looks at its folders, and deletes them.
environment["COIL_SWEEP_WAIT"] = "1"
failed = []


def check(name: str, holds: bool, detail: str = "") -> None:
    print(f"{'ok  ' if holds else 'FAIL'} {name}{'' if holds else ': ' + detail}", flush=True)
    if not holds:
        failed.append(name)


for library in ("steps", "buffer", "words"):
    shutil.copytree(project / library, scratch / "project" / library)
words = scratch / "project/words"
bug = tomllib.loads((words / "bugs.toml").read_text())["bug"][0]["name"]


def bugs(what: str, *more: str) -> None:
    done = subprocess.run(
        [str(coil), "bugs", str(words), bug, *more], env=environment, capture_output=True, encoding="utf-8",
        errors="replace",
    )
    check(what, done.returncode == 0, f"{done.returncode} {(done.stdout + done.stderr)[-500:]}")


bugs("a first run of a bug")
caches = list(scratch.glob("states/*/stage/words/trial/crates/words/words.trial.cache"))
check("the trial left one cache", len(caches) == 1, str(caches))
listings = list(toolchain.glob("proved/*/store/external/rattle+/bazel/logic.hashes"))
check("the toolchain has the list of the logic's digests", bool(listings), str(toolchain))
if failed:
    sys.exit(1)
planted = caches[0] / "planted"
planted.write_bytes(b"of the earlier logic")
bugs("the same logic, checked anew", "--again")
check("the cache is the same one", planted.exists(), str(planted))

lists = {path: path.read_bytes() for path in listings}
for path, listed in lists.items():
    path.write_bytes(listed + b"stale\n")
bugs("a stale list of the logic's digests", "--again")
check("the list is written anew", all(path.read_bytes() == listed for path, listed in lists.items()))
check("the trial's cache of the earlier logic is gone", not planted.exists(), str(planted))
for path, listed in lists.items():
    path.write_bytes(listed)

print(f"{len(failed)} failed")
sys.exit(1 if failed else 0)
