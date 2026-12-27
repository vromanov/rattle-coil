"""A toolchain at a new place, as one unpacked from a release, and two first runs at once.

    py -I tests/place.py COIL PROJECT SCRATCH TOOLCHAIN

PROJECT has `steps`. SCRATCH doesn't exist yet, lies on the disk of TOOLCHAIN and is deleted by nobody. TOOLCHAIN is a
proved toolchain of the test's own, never an installed one: the copies here are of second names, so they share its
files and their rights. Nothing of it is proved again. The test copies it once, 5 GB.
"""

import ctypes
import os
import pathlib
import shutil
import subprocess
import sys
import time

# `-I` leaves the script's folders off the path.
sys.dont_write_bytecode = True
TESTS = pathlib.Path(__file__).resolve().parent
# `release` first: a test beside this one is named `archive.py` too.
sys.path[:0] = [str(TESTS.parent / "release"), str(TESTS)]
from archive import noted as zipped_files  # noqa: E402
from reading import read_now  # noqa: E402

coil, project, scratch, toolchain = (pathlib.Path(word).resolve() for word in sys.argv[1:])
# What a test writes into is its own. Never the toolchain that a home's `current` names: every run reads that one.
for above in (toolchain, *toolchain.parents):
    if above.parent.name == "toolchains" and (above.parent.parent / "current").is_file():
        sys.exit(f"{above} is the installed toolchain that all runs use: give this test a copy of its own")
base = {name: value for name, value in os.environ.items() if not name.startswith("COIL_")}
failed = []
# What a run writes, and what says where the toolchain is: no copy takes them over.
MADE_HERE = {"lock", "used", "digests", "contents", "placed", "placing"}


def check(name: str, holds: bool, detail: str = "") -> None:
    print(f"{'ok  ' if holds else 'FAIL'} {name}{'' if holds else ': ' + detail}", flush=True)
    if not holds:
        failed.append(name)


def environment(of: pathlib.Path, **more: str) -> dict[str, str]:
    return base | {"COIL_HOME": str(scratch / "home"), "COIL_TOOLCHAIN": str(of), "COIL_SWEEP_WAIT": "1"} | more


def run(of: pathlib.Path, *words: str) -> tuple[int, str]:
    done = subprocess.run(
        [str(coil), *words], env=environment(of, COIL_TIMES="1"), capture_output=True, encoding="utf-8", errors="replace"
    )
    return done.returncode, done.stdout + done.stderr


def linked(to: pathlib.Path, of: pathlib.Path) -> pathlib.Path:
    """A copy by second names, with a `toolchain.txt` of its own: to `coil` it is at a new place."""
    for here, _, files in os.walk(of):
        there = to / pathlib.Path(here).relative_to(of)
        there.mkdir(parents=True, exist_ok=True)
        for name in files:
            if name not in MADE_HERE - {"contents", "placed"}:
                os.link(pathlib.Path(here, name), there / name)
    replaced(to / "toolchain.txt", (of / "toolchain.txt").read_bytes())
    return to


def replaced(file: pathlib.Path, data: bytes) -> None:
    """A file of its own in place of a second name, so that what the other names have stays."""
    file.unlink(missing_ok=True)
    file.write_bytes(data)


shutil.copytree(project / "steps", scratch / "project/steps")
(key,) = [part.name for part in (toolchain / "proved").iterdir() if (part / "granted").is_file()]

# The list is noted by a `prepare` of a toolchain that is prepared.
noted = scratch / "noted"
for here, _, files in os.walk(toolchain):
    there = noted / pathlib.Path(here).relative_to(toolchain)
    there.mkdir(parents=True, exist_ok=True)
    for name in files:
        if name not in MADE_HERE:
            os.link(pathlib.Path(here, name), there / name)
code, said = run(noted, "prepare")
check("a prepare of a prepared toolchain notes its files", code == 0 and "prepared already" in said, said[-600:])
listed = (noted / "contents").read_text().splitlines() if (noted / "contents").is_file() else []
check("the list has the proofs too", any(f" proved/{key}/store/" in line for line in listed), f"{len(listed)} lines")

# `authors` writes the pack into a prepared toolchain, whose copies are still taken over.
(scratch / "port/rattle/docs").mkdir(parents=True)
(scratch / "port/rattle/docs/GUIDE.md").write_text("# A guide\n")
(noted / "authors.pack").unlink(missing_ok=True)
code, said = run(noted, "authors", str(scratch / "port"), str(noted))
check("the authors' pack is written anew into it", code == 0, said[-600:])

# As a release is unpacked: each file is new, and none has the rights that the prover needs.
unpacked = scratch / "unpacked"
# It has the files that the zip holds, and only the folders that those lie in.
for name in zipped_files(noted):
    (unpacked / name).parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(noted / name, unpacked / name)
code, said = run(unpacked, "build", str(scratch / "project/steps"))
check("a build there takes the toolchain over, and says so", "new at its place" in said, said[-900:])
check("and it passes: the prover reads the proofs", code == 0 and "verdict: the whole crate is proved" in said, said[-900:])
check("nothing of the shared part is proved again", "the program of core." not in said and "the program of std." not in said, said[-900:])
code, said = run(unpacked, "build", str(scratch / "project/steps"), "--again")
check("the next run doesn't look again", code == 0 and "new at its place" not in said, said[-600:])
code, said = run(noted, "build", str(scratch / "project/steps"))
check("an answer kept with a copy of the toolchain counts here", code == 0 and "Known since" in said, said[-600:])
code, said = run(unpacked, "prepare")
check("a prepare there ends well, and proves nothing", code == 0 and "the program of core." not in said, said[-900:])
if "prepared already" not in said:
    check("and says that nothing was proved", "nothing was proved" in said, said[-900:])
if (toolchain / "proved" / key / "pack/external.pack.kept").is_file():
    check("and writes the pack that the zip leaves out", (unpacked / "proved" / key / "pack/external.pack").is_file(), said[-900:])
    code, said = run(unpacked, "prepare")
    check("then it is prepared", code == 0 and "prepared already" in said, said[-600:])
    code, said = run(unpacked, "trial", str(scratch / "project/steps"))
    stage = next((scratch / "home/states").glob("*/stage/steps/trial/external"), None)
    taken = stage is None or not any(files for _, _, files in os.walk(stage))
    check("a trial takes the pack there", code == 0 and taken, said[-600:])

# What differs is refused by its name, and nothing is deleted or marked.
proof = next(line.split(" ", 1)[1] for line in listed if f" proved/{key}/store/" in line)
program = next(line.split(" ", 1)[1] for line in listed if " external/" in line)
for what, name, change in (
    ("a changed file", proof, lambda file: replaced(file, b"changed")),
    ("a missing file", program, lambda file: file.unlink()),
    ("a file that wasn't there", "external/planted", lambda file: file.write_bytes(b"planted")),
):
    bad = linked(scratch / what.replace(" ", "-").replace("'", ""), noted)
    change(bad / name)
    before = (bad / "placed").read_bytes()
    code, said = run(bad, "build", str(scratch / "project/steps"))
    check(f"{what} is refused by its name", code != 0 and name in said, f"{code} {said[-600:]}")
    check(f"{what}: nothing is marked", (bad / "placed").read_bytes() == before, "placed was written")
    check(f"{what}: the proofs stay", (bad / "proved" / key / "granted").is_file() and (bad / proof).exists(), "")

# Two first runs of a toolchain at a new place: one takes it over.
both = linked(scratch / "both", noted)
words = [str(coil), "trial", str(scratch / "project/steps")]
# Each has a state of its own, or the second would wait for the project before it looks at the toolchain.
runs = [
    subprocess.Popen(words, env=environment(both, COIL_STATE=str(scratch / f"state-both-{number}")), stdout=subprocess.PIPE,
                     stderr=subprocess.STDOUT, text=True, errors="replace")
    for number in range(2)
]
said = [all_said() for all_said in [read_now(one) for one in runs]]
check("two runs at once both pass", all(one.returncode == 0 for one in runs), said[0][-300:] + said[1][-300:])
check("one of them takes it over", sum("reading its" in output for output in said) == 1, said[0][-400:] + said[1][-400:])

# Two first runs where nothing is shared yet: one makes the folder, and the other waits. Held from outside, the lock
# shows the second one: without it a run makes the folder whatever another does.
kernel = ctypes.WinDLL("kernel32", use_last_error=True)
kernel.CreateFileW.restype = ctypes.c_void_p
shared = scratch / "made"
shared.mkdir()
holding = kernel.CreateFileW(str(shared / f"{key}.lock"), 0x40000000, 0, None, 4, 0x80, None)
log = scratch / "waits.log"
with log.open("w") as out:
    waits = subprocess.Popen(words, env=environment(noted, COIL_SHARED=str(shared)), stdout=out, stderr=subprocess.STDOUT)
    until = time.monotonic() + 120
    while "makes the folder" not in log.read_text(errors="replace") and waits.poll() is None and time.monotonic() < until:
        time.sleep(0.2)
    check("a run waits while another makes the folder", "makes the folder" in log.read_text(errors="replace"), log.read_text(errors="replace")[-600:])
    check("and makes nothing meanwhile", not (shared / key).exists(), str(shared / key))
    kernel.CloseHandle(ctypes.c_void_p(holding))
    # It would prove everything from here: it is ended once it has made the folder.
    while not (shared / key / "granted").is_file() and waits.poll() is None and time.monotonic() < until:
        time.sleep(0.2)
    check("then it makes it", (shared / key / "granted").is_file(), log.read_text(errors="replace")[-600:])
    waits.kill()
    waits.communicate()

# And five times two at once, from nothing: neither fails on the other's files.
for turn in range(5):
    shared = scratch / f"at-once-{turn}"
    logs = [scratch / f"at-once-{turn}-{number}.log" for number in range(2)]
    outs = [log.open("w") for log in logs]
    runs = [
        subprocess.Popen(words, env=environment(noted, COIL_SHARED=str(shared), COIL_STATE=str(scratch / f"state-{turn}-{number}")),
                         stdout=out, stderr=subprocess.STDOUT)
        for number, out in enumerate(outs)
    ]
    until = time.monotonic() + 120
    said = []
    while time.monotonic() < until and all(one.poll() is None for one in runs):
        said = [log.read_text(errors="replace") for log in logs]
        if any("another run that proves what all projects share" in output for output in said):
            break
        time.sleep(0.2)
    said = [log.read_text(errors="replace") for log in logs]
    alive = all(one.poll() is None for one in runs)
    for one, out in zip(runs, outs):
        one.kill()
        one.communicate()
        out.close()
    one_waits = sum("another run that proves what all projects share" in output for output in said) == 1
    check(f"two from nothing, turn {turn + 1}: one proves and one waits", alive and one_waits, said[0][-400:] + said[1][-400:])

print(f"{len(failed)} failed")
sys.exit(1 if failed else 0)
