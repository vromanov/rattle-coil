"""The steps of `build` and `all` read the toolchain from the pack only while it is the one that was written for it.

    py -I tests/pack_build.py COIL PROJECT SCRATCH TOOLCHAIN

TOOLCHAIN is a prepared toolchain that this test alone uses: it damages its pack and puts it back. PROJECT has the
crates `steps`, `buffer` and `words` of rattle-base. SCRATCH doesn't exist yet and is deleted at the end. A run takes
some minutes.
"""

import os
import pathlib
import shutil
import subprocess
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from aside import discard  # noqa: E402

coil, project, scratch, toolchain = (pathlib.Path(word).resolve() for word in sys.argv[1:])
for given in (toolchain,):
    if given.parent.name == "toolchains" and (given.parent.parent / "current").is_file():
        sys.exit(f"{given} is the installed toolchain that all runs use: give this test a toolchain of its own")
[pack] = toolchain.glob("proved/*/pack/external.pack")
record = pack.with_name("external.pack.kept")
environment = {name: value for name, value in os.environ.items() if not name.startswith("COIL_")}
environment |= {"COIL_TOOLCHAIN": str(toolchain), "COIL_SWEEP_WAIT": "1"}
failed: list[str] = []


def check(name: str, holds: bool, detail: str = "") -> None:
    print(("ok   " if holds else "FAIL ") + name + ("" if holds else f": {detail[-900:]}"), flush=True)
    if not holds:
        failed.append(name)


def build(state: str, *words: str) -> tuple[str, bool, str]:
    """What a build says, whether its theorem of `words` was made with the pack, and its verdict. Each state has a
    home of its own, so that no kept answer stands for the build."""
    own = environment | {"COIL_HOME": str(scratch / f"home-{state}"), "COIL_STATE": str(scratch / state)}
    done = subprocess.run(
        [str(coil), "build", str(project / "words"), *words], env=own, capture_output=True, encoding="utf-8", errors="replace"
    )
    said = done.stdout + done.stderr
    kept = scratch / state / "kept" / "crates" / "words" / "words.theorem"
    is_packed = kept.is_file() and b"pack:external" in kept.read_bytes()
    verdict = "\n".join(line for line in said.splitlines() if line.startswith(("verdict", "error")))
    return said, is_packed, f"{done.returncode} {verdict}"


def every(state: str, *words: str) -> tuple[str, bool, str]:
    """The same for `all` of the sample, which proves in one pool what a build proves step by step, and runs one bug."""
    own = environment | {"COIL_HOME": str(scratch / f"home-{state}"), "COIL_STATE": str(scratch / state)}
    done = subprocess.run(
        [str(coil), "all", "--sample", str(sample), *words], env=own, capture_output=True, encoding="utf-8", errors="replace"
    )
    said = done.stdout + done.stderr
    kept = scratch / state / "kept" / "crates" / "words" / "words.theorem"
    is_packed = kept.is_file() and b"pack:external" in kept.read_bytes()
    verdict = "; ".join(line for line in said.splitlines() if line.startswith(("build ", "bugs ")))
    return said, is_packed, f"{done.returncode} {verdict}"


def records(state: str) -> dict[str, int]:
    """When each step's record was written. A step that runs again writes its record again."""
    kept = scratch / state / "kept" / "crates"
    return {str(file.relative_to(kept)): file.stat().st_mtime_ns for file in kept.glob("*/*") if file.suffix != ".cache"}


def put(at: int, byte: bytes) -> None:
    """Writes one byte of the pack and leaves its size and time as they were."""
    state = pack.stat()
    with pack.open("r+b") as file:
        file.seek(at)
        file.write(byte)
    os.utime(pack, ns=(state.st_atime_ns, state.st_mtime_ns))


scratch.mkdir(parents=True)
# A copy of the crates in which `words` has one bug, marked as the sample of `all`.
shutil.copytree(project, scratch / "sample" / "crates")
sample = scratch / "sample" / "crates" / "words"
first = (sample / "bugs.toml").read_bytes().split(b"[[bug]]")[1]
(sample / "bugs.toml").write_bytes(b"sample = true\n\n[[bug]]" + first)
wanted = "0 build words: as wanted; bugs words: as wanted"

said, is_packed, pooled = every("all")
check("all takes the pack that prepare wrote", is_packed and pooled == wanted, said)
times = (scratch / "all" / "logs" / "times.log").read_text(encoding="utf-8")
check("and reads it whole once in its run", times.count("the pack:") == 1, times[:900])

was_written = records("all")
said, _, _ = build("all")
check("a build takes over what all made with the pack", records("all") == was_written, said)

said, is_packed, again = every("all", "--again")
check("with --again the steps of all read the files, and say the same", not is_packed and again == pooled, said)

said, is_packed, _ = build("mixed")
was_written = records("mixed")
said, is_packed, taken = every("mixed")
now = records("mixed")
ran = sorted(name for name, at in was_written.items() if now[name] != at)
check("all takes over what a build made with the pack", not ran, f"these steps ran again: {ran}")
check("and says the same", taken.replace(", known", "") == pooled, said)

said, is_packed, proved = build("whole")
check("a build takes the pack that prepare wrote", is_packed and proved.startswith("0 verdict"), said)

said, is_packed, again = build("whole", "--again")
check("with --again the steps read the files, and say the same", not is_packed and again == proved, said)

said, is_packed, after = build("whole")
check("what was made without the pack is taken over", not is_packed and after == proved, said)

at = pack.stat().st_size - 40
with pack.open("rb") as file:
    file.seek(at)
    was = file.read(1)
put(at, bytes([was[0] ^ 1]))
try:
    said, is_packed, damaged = build("damaged")
    check("a build doesn't take a pack with one byte changed", not is_packed and "isn't what was written" in said, said)
    check("and says the same without it", damaged == proved, said)
    said, is_packed, damaged = every("all-damaged")
    check("all doesn't take it either", not is_packed and "isn't what was written" in said, said)
    check("and says the same", damaged == pooled, said)
finally:
    put(at, was)

# The record of a pack that was written for another toolchain's shared part.
kept = record.read_bytes()
part = pack.parent.parent.name.encode()
assert b"of:" + part in kept
record.write_bytes(kept.replace(b"of:" + part, b"of:0000000000000000"))
try:
    said, is_packed, other = build("other")
    check("a build doesn't take the pack of another toolchain", not is_packed and other == proved, said)
    said, is_packed, other = every("all-other")
    check("and all doesn't", not is_packed and other == pooled, said)
finally:
    record.write_bytes(kept)

said, is_packed, restored = build("restored")
check("and takes the pack again when it is as it was written", is_packed and restored == proved, said)

if failed:
    print(f"{len(failed)} cases failed; {scratch} is kept")
    sys.exit(1)
discard(scratch)
print("all cases hold")
