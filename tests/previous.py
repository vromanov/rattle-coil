"""Which toolchains go when a prepared one is taken into use: the one before it is the way back, and stays.

    py -I tests/previous.py COIL SCRATCH TOOLCHAIN

SCRATCH doesn't exist yet, lies on the disk of TOOLCHAIN and is deleted at the end. TOOLCHAIN is a prepared toolchain of
the test's own, never an installed one: the test takes second names of its files, which share their rights. Nothing is
proved: a prepare that has nothing to do switches too.
"""

import os
import pathlib
import subprocess
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from aside import discard  # noqa: E402

coil, scratch, toolchain = (pathlib.Path(word).resolve() for word in sys.argv[1:])
if toolchain.parent.name == "toolchains" and (toolchain.parent.parent / "current").is_file():
    sys.exit(f"{toolchain} belongs to an installed coil: give this test a toolchain of its own")
folders = scratch / "home" / "toolchains"
current = scratch / "home" / "current"
new = folders / "new"
environment = {name: value for name, value in os.environ.items() if not name.startswith("COIL_")}
environment |= {"COIL_HOME": str(scratch / "home"), "COIL_SWEEP_WAIT": "1"}
# What a run writes in place, and what this test changes: copies, and no second names.
OWN = {"toolchain.txt", "lock", "used", "digests", "contents", "placed", "placing", "name"}
failed: list[str] = []


def check(name: str, holds: bool, detail: str) -> None:
    print(("ok   " if holds else "FAIL ") + name + ("" if holds else f": {detail[-600:]}"), flush=True)
    if not holds:
        failed.append(name)


def made(name: str, called: str | None = None, is_prepared: bool = True) -> None:
    (folders / name / "proved").mkdir(parents=True, exist_ok=True)
    (folders / name / "toolchain.txt").write_text("")
    if called:
        (folders / name / "name").write_text(called + "\n")
    if is_prepared:
        (folders / name / "proved" / "prepared-0").write_text("")


def switched(before: str) -> tuple[set[str], str]:
    """Takes `new` into use where `current` says this, and gives the folders that are left."""
    current.write_text(before)
    done = subprocess.run(
        [str(coil), "prepare", str(new)], env=environment, capture_output=True, encoding="utf-8", errors="replace"
    )
    said = done.stdout + done.stderr
    check("the prepare ends well, with nothing to prove", done.returncode == 0 and "prepared already" in said, said)
    return {path.name for path in folders.iterdir()}, said


for here, _, files in os.walk(toolchain):
    there = new / pathlib.Path(here).relative_to(toolchain)
    there.mkdir(parents=True, exist_ok=True)
    for name in files:
        if name in OWN:
            (there / name).write_bytes(pathlib.Path(here, name).read_bytes())
        else:
            os.link(pathlib.Path(here, name), there / name)
(new / "name").unlink(missing_ok=True)

made("last")
made("older")
made("raw", is_prepared=False)
made("called", called="kept by hand")
left, said = switched("last\n")
check("the one before stays", "last" in left, f"{left} {said}")
check("an older one goes", "older" not in left, f"{left} {said}")
check("one that isn't prepared stays", "raw" in left, f"{left} {said}")
check("one with a name stays, and is named", "called" in left and "(kept by hand)" in said, f"{left} {said}")
check("`current` has both", current.read_text().split() == ["new", "last"], current.read_text())

for written in ("last/\n", "last\\\n", "new/\nlast/\n"):
    made("older")
    left, said = switched(written)
    check(f"the one before stays, written as {written!r}", "last" in left and "older" not in left, f"{left} {said}")

made("older")
(new / "name").write_text("a candidate\n")
left, said = switched("last\n")
check("one with a name isn't taken into use", current.read_text() == "last\n" and "a candidate" in said, f"{current.read_text()!r} {said}")
check("and nothing goes for it", "older" in left, f"{left} {said}")
(new / "name").unlink()
left, said = switched("last\n")
check("without its name it is", current.read_text().split() == ["new", "last"] and "older" not in left, f"{left} {said}")

made("older")
left, said = switched("nowhere\n")
check("nothing goes if the one before isn't there", {"last", "older"} <= left and "no toolchain is deleted" in said, f"{left} {said}")

made("older")
with (folders / "older" / "toolchain.txt").open("rb"):
    left, said = switched("last\n")
    check("one that a run holds stays", "older" in left, f"{left} {said}")
left, said = switched("last\n")
check("it goes once nobody holds it", "older" not in left, f"{left} {said}")

discard(scratch)
print(f"{len(failed)} failed" if failed else "all as wanted")
sys.exit(1 if failed else 0)
