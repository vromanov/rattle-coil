"""A trial that takes the pack: it passes and refuses as one from disk does, and its stage leaves the packed files out.

    py -I tests/packed.py COIL PROJECT SCRATCH TOOLCHAIN SHARED

PROJECT has `steps`, `buffer` and `words`. SCRATCH is an empty folder. SHARED is a shared part that `coil prepare` made
with its pack, as `tests/pack.py` leaves one. The pack's time of last write is changed and put back.
"""

import os
import pathlib
import subprocess
import sys

coil, project, scratch, toolchain, shared = (pathlib.Path(word).resolve() for word in sys.argv[1:])
environment = {name: value for name, value in os.environ.items() if not name.startswith("COIL_")}
environment |= {"COIL_HOME": str(scratch), "COIL_SHARED": str(shared), "COIL_TOOLCHAIN": str(toolchain)}
# No clean-up goes on after a run: the test looks at its folders, and deletes them.
environment["COIL_SWEEP_WAIT"] = "1"
# What a test writes into is its own. Never the toolchain that a home's `current` names: every run reads that one.
for above in (shared, *shared.parents):
    if above.parent.name == "toolchains" and (above.parent.parent / "current").is_file():
        sys.exit(f"{above} is the installed toolchain that all runs use: give this test a copy of its own")
words = project / "words"
(pack,) = shared.glob("*/pack/external.pack")
failed = []


def check(name: str, holds: bool, detail: str = "") -> None:
    print(f"{'ok  ' if holds else 'FAIL'} {name}{'' if holds else ': ' + detail}", flush=True)
    if not holds:
        failed.append(name)


def run(state: str, command: str, *more: str) -> tuple[int, str]:
    done = subprocess.run(
        [str(coil), command, str(words), *more], env=environment | {"COIL_STATE": str(scratch / state)},
        capture_output=True, encoding="utf-8", errors="replace",
    )
    return done.returncode, done.stdout + done.stderr


def linked(state: str) -> tuple[int, int]:
    """How many files and folders the stage of the trial has below `external`."""
    found = list(os.walk(scratch / state / "stage/words/trial/external"))
    return sum(len(files) for _, _, files in found), sum(len(folders) for _, folders, _ in found)


code, said = run("packed", "trial")
check("a trial passes", code == 0 and "passes its trial" in said, said[-600:])
files, folders = linked("packed")
check("its stage leaves the packed files out", files == 0, str(files))
check("and makes no folders for them", folders < 100, str(folders))
code, said = run("packed", "bugs", "digit_lost", "leading_zero", "--again")
check("and its bugs are refused", code == 0 and "2 of 2 bugs are refused" in said, said[-600:])
copies = [path.name for path in (scratch / "packed/stage/words").glob("bug*")]
check("the stages of the copies are gone after `bugs`", not copies, str(copies))

status = pack.stat()
os.utime(pack, ns=(status.st_atime_ns, status.st_mtime_ns + 1_000_000_000))
code, said = run("disk", "trial")
os.utime(pack, ns=(status.st_atime_ns, status.st_mtime_ns))
check("a pack that was written since is not taken", code == 0 and linked("disk")[0] > 4000, f"{linked('disk')} {said[-600:]}")

source = words / "src/lib.rt"
original = source.read_bytes()
source.write_bytes(original + b"\n// another text\n")
code, said = run("disk", "trial")
check("the state that ran from disk takes the pack again", code == 0 and linked("disk")[0] == 0, f"{linked('disk')} {said[-600:]}")
source.write_bytes(original)

print(f"{len(failed)} failed")
sys.exit(1 if failed else 0)
