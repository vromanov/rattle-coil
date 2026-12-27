"""The pack that `coil prepare` makes: read here by the format alone, and compared with the files.

    py -I tests/pack.py COIL PROJECT SCRATCH TOOLCHAIN [SHARED]

PROJECT has `steps`, `buffer` and `words`. SCRATCH is an empty folder. The shared part is proved anew into SHARED,
without it into SCRATCH, which takes about 10 minutes. TOOLCHAIN has a prover that reads packs.
"""

import hashlib
import os
import pathlib
import shutil
import struct
import subprocess
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from aside import discard  # noqa: E402

coil, project, scratch, toolchain = (pathlib.Path(word).resolve() for word in sys.argv[1:5])
# A test's coil that stands stops every run on what it shares, so a test takes a toolchain of its own.
for given in (toolchain,):
    if given.parent.name == "toolchains" and (given.parent.parent / "current").is_file():
        sys.exit(f"{given} is the installed toolchain that all runs use: give this test a toolchain of its own")
shared = pathlib.Path(sys.argv[5]).resolve() if sys.argv[5:] else scratch / "shared"
environment = {name: value for name, value in os.environ.items() if not name.startswith("COIL_")}
environment |= {"COIL_HOME": str(scratch), "COIL_SHARED": str(shared), "COIL_TOOLCHAIN": str(toolchain)}
# No clean-up goes on after a run: the test looks at its folders, and deletes them.
environment["COIL_SWEEP_WAIT"] = "1"
failed = []


def check(name: str, holds: bool, detail: str = "") -> None:
    print(f"{'ok  ' if holds else 'FAIL'} {name}{'' if holds else ': ' + detail}", flush=True)
    if not holds:
        failed.append(name)


done = subprocess.run([str(coil), "prepare"], env=environment, capture_output=True, encoding="utf-8", errors="replace")
check("prepare passes and says what it packed", done.returncode == 0 and "packed: " in done.stdout, done.stdout[-600:])
(part,) = [one for one in shared.iterdir() if (one / "pack/external.pack").is_file()]
path = part / "pack/external.pack"
data = path.read_bytes()

magic, count, names, length = struct.unpack_from("<8sQQQ", data, 0)
check("the header", magic == b"RTPACK1\0" and names == 32 + 32 * count and length == len(data), f"{magic} {length} {len(data)}")
entries = [struct.unpack_from("<IIQQQ", data, 32 + 32 * number) for number in range(count)]
named = [data[at : at + size] for at, size, *_ in entries]
check("the root is a folder with no name", entries[0][2] == 1 and named[0] == b"")

files: dict[str, tuple[int, int]] = {}
waiting = [(0, "")]
next_child, sorted_, plain, aligned = 1, True, True, True
while waiting:
    number, name = waiting.pop(0)
    _, _, kind, first, size = entries[number]
    if kind == 0:
        files[name] = (first, size)
        aligned &= first % 8 == 0 and first + size <= length
        continue
    # Each folder's children come one after the other, in the order in which the folders do.
    plain &= first == next_child and first > number
    next_child += size
    children = named[first : first + size]
    sorted_ &= all(one < two for one, two in zip(children, children[1:]))
    plain &= all(child and b"/" not in child for child in children)
    waiting += [(first + at, f"{name}/{child.decode()}".lstrip("/")) for at, child in enumerate(children)]
check("children follow their folders, each entry once", plain and next_child == count, f"{next_child} {count}")
check("names rise by bytes in each folder", sorted_)
check("each file begins at a multiple of 8 and ends in the pack", aligned)


def source(name: str) -> pathlib.Path:
    """Where `coil` has the file of this name below `external`."""
    proved = part / ("checked" if name.startswith("rattle+/bazel/checked") else "store") / "external" / name
    return proved if proved.is_file() else toolchain / "external" / name


different = [name for name, (at, size) in files.items() if source(name).read_bytes() != data[at : at + size]]
check(f"each of the {len(files)} files has the bytes of its source", not different, str(different[:5]))

kept = (part / "pack/external.pack.kept").read_text().split()
status = path.stat()
check("its digest is kept", kept[0] == hashlib.sha256(data).hexdigest(), kept[0])
check("and its size", int(kept[1]) == status.st_size, str(kept))

# What a trial of `words` reads below `external`, as `coil` plans it, is all in the pack. So is what a build reads.
root = scratch / "planned"
for library in ("steps", "buffer", "words"):
    shutil.copytree(project / library, root / "crates" / library)
subprocess.run(["cmd", "/c", "mklink", "/J", str(root / "external"), str(toolchain / "external")], check=True, capture_output=True)
needed: set[str] = set()
words = [str(coil), "plan-trial", str(toolchain / "toolchain.txt"), "", "8", "crates/words"]
plan = subprocess.run(words, cwd=root, env=environment, capture_output=True, encoding="utf-8", check=True).stdout
for step in plan.split("\nstep "):
    lines = step.splitlines()
    if any(line.startswith("o crates/") for line in lines):
        needed |= {line.removeprefix("i external/") for line in lines if line.startswith("i external/")}
os.rmdir(root / "external")
discard(root)
missing = [name for name in needed if name not in files and not any(one.startswith(name.rstrip("/") + "/") for one in files)]
check(f"all {len(needed)} inputs of `words` below external are there", bool(needed) and not missing, str(missing[:5]))
check("and the two large contracts", all(any(one.endswith(f"/{name}") for one in files) for name in ("core.contracts", "std.contracts")))

print(f"{len(failed)} failed")
sys.exit(1 if failed else 0)
