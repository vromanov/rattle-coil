"""A step's record names a folder of the logic by the digest that the list of the logic's digests has.

    py -I tests/digests.py COIL SCRATCH TOOLCHAIN

The project is a copy of `tests/libs`, and what all projects share is proved into SCRATCH, which doesn't exist yet. A
`prepare` records the list's digest, since it holds the lock of the shared part for all its steps. A step that a run
proves under a lock of its own must record the same one: else, on a prepared toolchain, the first step that runs again
has each step after it proved again, though every output is as it was.
"""

import os
import pathlib
import shutil
import subprocess
import sys

coil, scratch, toolchain = (pathlib.Path(word).resolve() for word in sys.argv[1:])
project = pathlib.Path(__file__).resolve().parent / "libs"
base = {name: value for name, value in os.environ.items() if name == "COIL_PLACES" or not name.startswith("COIL_")}
environment = base | {
    "COIL_HOME": str(scratch / "home"), "COIL_SHARED": str(scratch / "shared"), "COIL_TOOLCHAIN": str(toolchain),
    "COIL_SWEEP_WAIT": "1",
}
failed = []


def check(name: str, holds: bool, detail: str = "") -> None:
    print(f"{'ok  ' if holds else 'FAIL'} {name}{'' if holds else ': ' + detail}", flush=True)
    if not holds:
        failed.append(name)


for library in ("steps", "buffer", "words"):
    shutil.copytree(project / library, scratch / "project" / library)
done = subprocess.run(
    [str(coil), "all", str(scratch / "project")], env=environment, capture_output=True, encoding="utf-8", errors="replace"
)
check("the project passes", done.returncode == 0, f"{done.returncode} {(done.stdout + done.stderr)[-900:]}")

# The folder of each library of the logic by its name, and the digest that each list gives that name.
lines = (toolchain / "toolchain.txt").read_text(encoding="utf-8").splitlines()
folders = dict(line.split(" ", 1)[1].split("=", 1) for line in lines if line.startswith(("logic ", "linux ")))
listed: dict[bytes, set[bytes]] = {}
for of_logic in (scratch / "shared").glob("*/store/external/rattle+/bazel/*.hashes"):
    for line in of_logic.read_bytes().splitlines():
        name, digest = line.split()[:2]
        listed.setdefault(f"{folders[name.decode()]}/".encode(), set()).add(digest)
# A record is the names and digests of a step's inputs, and more: a folder's name ends in `/`, its digest is next.
seen, other = 0, []
for record in (scratch / "shared").glob("*/kept/**/*"):
    if record.is_file():
        fields = record.read_bytes().split(b"\0")
        for name, digest in zip(fields, fields[1:]):
            if name in listed:
                seen += 1
                if digest not in listed[name]:
                    other.append(f"{record.name} {name.decode()}")
check("the records of the shared part name folders of the logic", seen > 0, "none does")
check("each by the digest that the list has", not other, f"{len(other)} of {seen} don't, such as {other[:2]}")

sys.exit(1 if failed else 0)
