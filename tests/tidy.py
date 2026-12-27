"""The limit of the states: what goes, what stays, and that it is said.

    py -I tests/tidy.py COIL PROJECT SCRATCH TOOLCHAIN

SCRATCH is an empty folder that stands for the folder of `coil`, `COIL_HOME`: the states are made under it, so no real one
is touched.
PROJECT has the crates `steps`, `buffer` and `words` of rattle-base. The big files are allocated and never written: they take room on the disk, and no time.
"""

import ctypes
import os
import shutil
import pathlib
import subprocess
import sys
import time

coil, project, scratch, toolchain = (pathlib.Path(word).resolve() for word in sys.argv[1:])
# A test's coil that stands stops every run on what it shares, so a test takes a toolchain of its own.
for given in (toolchain,):
    if given.parent.name == "toolchains" and (given.parent.parent / "current").is_file():
        sys.exit(f"{given} is the installed toolchain that all runs use: give this test a toolchain of its own")
root = scratch / "states"
environment = {name: value for name, value in os.environ.items() if not name.startswith("COIL_")}
parts = scratch / "parts"
environment |= {"COIL_HOME": str(scratch), "COIL_TOOLCHAIN": str(toolchain), "COIL_SHARED": str(parts), "COIL_SWEEP_WAIT": "1"}
failed = []
GB = 1_000_000_000


def state(name: str, days: int, size: int, names: int = 1) -> pathlib.Path:
    """A state that a run used `days` ago, with a file of `size` bytes under `names` names."""
    folder = root / name
    (folder / "logs").mkdir(parents=True)
    (folder / "lock").write_bytes(b"")
    (folder / "project").write_text(f"C:/projects/{name}")
    log = folder / "logs/times.log"
    log.write_text("a run\n")
    then = time.time() - days * 86_400 - 60
    os.utime(log, (then, then))
    big = folder / "store/big"
    big.parent.mkdir()
    # It gets its clusters and nothing is written into them.
    subprocess.run(["fsutil", "file", "createnew", str(big), str(size)], check=True, capture_output=True)
    for number in range(1, names):
        os.link(big, folder / f"store/big{number}")
    return folder


kernel = ctypes.WinDLL("kernel32", use_last_error=True)
kernel.CreateFileW.restype = ctypes.c_void_p


def on_disk(path: pathlib.Path) -> tuple[int, int]:
    """The number of a file or folder and the bytes that the disk has given it."""
    handle = kernel.CreateFileW(f"\\\\?\\{path}", 0, 7, None, 3, 0x02200000, None)
    standard, by_handle = (ctypes.c_longlong * 3)(), (ctypes.c_ulong * 13)()
    kernel.GetFileInformationByHandleEx(ctypes.c_void_p(handle), 1, standard, ctypes.sizeof(standard))
    kernel.GetFileInformationByHandle(ctypes.c_void_p(handle), by_handle)
    kernel.CloseHandle(ctypes.c_void_p(handle))
    return by_handle[11] << 32 | by_handle[12], standard[0]


def takes(folder: pathlib.Path, seen: set[int]) -> int:
    """What the test itself finds that a folder takes: coil's count, made anew. A file of `seen` doesn't count."""
    total = 0
    for here, _, files in os.walk(folder):
        total += on_disk(pathlib.Path(here))[1]
        for name in files:
            number, bytes_of_it = on_disk(pathlib.Path(here, name))
            if number not in seen and name != "taken":
                seen.add(number)
                total += bytes_of_it
    return total


# The toolchain's own proved part, by second names of its files: nothing of it is proved again.
(made,) = [part for part in (toolchain / "proved").iterdir() if part.is_dir()]
for part in ("store", "checked", "kept", "pack"):
    (parts / made.name / part).mkdir(parents=True)
    if part != "kept":
        # The right that coil gives each of its containers to read what is shared.
        subprocess.run(
            ["icacls", str(parts / made.name / part), "/grant",
             "*S-1-15-3-1024-1256325524-391480191-2968149510-1370344968-1650097564-3782495970-367715951-2193836150:"
             "(OI)(CI)(RX)"], check=True, capture_output=True,
        )
    for here, folders, files in os.walk(made / part):
        there = parts / made.name / part / pathlib.Path(here).relative_to(made / part)
        for name in folders:
            (there / name).mkdir(exist_ok=True)
        for name in files:
            os.link(pathlib.Path(here, name), there / name)
(parts / made.name / "lock").write_bytes(b"")
(parts / made.name / "granted").write_bytes(b"")


def noted(folder: pathlib.Path) -> int:
    """What coil noted that a state takes: the sum of its parts."""
    return sum(int(line.split()[0]) for line in (folder / "taken").read_text().splitlines())


def run(command: str = "trial", **limits: str) -> str:
    done = subprocess.run(
        [str(coil), command, str(project / "steps")], env=environment | limits, capture_output=True, text=True
    )
    check(f"coil {command} passes", done.returncode == 0, done.stdout[-600:] + done.stderr[-600:])
    return "\n".join(line for line in done.stdout.splitlines() if line.startswith("coil:"))


def check(name: str, holds: bool, detail: str = "") -> None:
    print(f"{'ok  ' if holds else 'FAIL'} {name}{'' if holds else ': ' + detail}")
    if not holds:
        failed.append(name)


assert not root.exists(), f"{root} is there already"
old = state("old", 20, GB)
held = state("held", 30, GB)
recent = state("recent", 2, 1000)
# Many small files: what counts is what the disk gives them, whole clusters, and the folder that lists them.
small = root / "small"
(small / "logs").mkdir(parents=True)
(small / "lock").write_bytes(b"")
(small / "project").write_text("C:/projects/small")
(small / "logs/times.log").write_text("a run\n")
(small / "many").mkdir()
for number in range(100):
    (small / f"many/{number:03}-of-a-name-that-takes-room-in-the-list").write_bytes(b"x" * 2000)
# The shared part of a toolchain that was replaced, as a run left it 20 days ago.
older = parts / "0123456789abcdef"
older.mkdir(parents=True)
(older / "lock").write_bytes(b"")
(older / "used").write_bytes(b"")
os.utime(older / "used", (time.time() - 20 * 86_400 - 60,) * 2)
(older / "proof").write_bytes(b"x" * 1000)
stranger = root / "not-a-state"
stranger.mkdir(parents=True)
(stranger / "file").write_text("somebody's")
holding = (held / "lock").open("a")

said = run()
(own,) = [folder for folder in root.iterdir() if (folder / "store/crates/steps").is_dir()]
# What coil noted for the run's own state is near what the test finds there: the stage's names of toolchain files are
# no part of either.
apart: set[int] = set()
takes(toolchain / "external", apart)
takes(parts, apart)
counted_own, found_own = noted(own), takes(own, apart)
check("the run's own state is counted as it is", abs(counted_own - found_own) < found_own // 5, f"{counted_own} of {found_own}")
check("a state that no run used for 14 days goes", not old.exists())
check("and it is said, with its project and size", "C:/projects/old (1.0 GB): no run used it for 20 days" in said, said)
check("one that a run holds stays", (held / "store/big").exists())
counted, found_here = noted(small), takes(small, set())
# The 100 files hold 200,000 bytes, and take a cluster each, and their folder's list takes one more.
check("a file counts by its clusters, and a folder too", abs(counted - found_here) < 4096, f"{counted} of {found_here}")
check("one that was used lately stays", recent.exists())
check("a folder that is no state stays", (stranger / "file").exists())
check("what an older toolchain proved goes, and it is said", not older.exists() and "older toolchain" in said, said)
(shared,) = [part for part in parts.iterdir() if (part / "used").exists()]
check("what this one proved stays", (shared / "store").is_dir())

holding.close()
said = run(COIL_DAYS="1")
check("a trial doesn't look again within a day", recent.exists() and held.exists() and not said, said)

# A file that another program has open, in a state that is due to go: tidying fails there, and the check doesn't.
stuck = state("stuck", 20, 1000)
(own / "tidied").unlink()
with (stuck / "store/big").open("rb"):
    run()
    check("a state that can't be deleted whole stays a state", (stuck / "lock").exists())
shutil.rmtree(stuck)

(own / "tidied").unlink()
other = state("other", 5, 4 * GB)
linked = state("linked", 3, GB, names=5)
# Room for what the run itself takes, its state and what it shares, and for 3 to 4 GB of others.
seen: set[int] = set()
takes(toolchain / "external", seen)  # A stage only names these, so they don't count.
taken_by_run = takes(parts, seen) + takes(own, seen)
limit = taken_by_run // GB + 4
said = run(COIL_LIMIT_GB=str(limit), COIL_DAYS="1000")
check("over the limit the one used longest ago goes", not other.exists() and "C:/projects/other" in said, said)
check("a file counts once, however many names it has", linked.exists(), said)
check("the newer ones stay", recent.exists())

(own / "tidied").unlink()
lately = state("lately", 0, 1000)
# The stage of another library of the run's project, which the next command there takes.
(own / "stage/another/trial").mkdir(parents=True)
said = run(COIL_LIMIT_GB="0", COIL_DAYS="1000")
check("one that was used in the last hour stays, whatever the limit", lately.exists(), said)
check("with no room the others go", not linked.exists() and not recent.exists() and not held.exists(), said)
check("the state of the run stays", (own / "store/crates/steps").is_dir())
check("with the stages of its other libraries", (own / "stage/another/trial").is_dir())
check("the outputs of earlier texts go, and it is said", not (own / "earlier").exists() and "earlier" in said, said)
check("and what it still takes is said", "the state of this project and what it shares take" in said, said)
check("a folder that is no state still stays", (stranger / "file").exists())
check("what the run shares stays", (shared / "store").is_dir())
said = run()
check("the state works after that", not said, said)

# Last, since a build proves what is shared, which takes gigabytes: a check works in its state while another tidies with
# no room at all. Its project is a folder of its own, so the two
# states are two.
elsewhere = scratch / "elsewhere"
for name in ("steps", "buffer", "words"):
    shutil.copytree(project / name, elsewhere / name)
# It takes what the toolchain itself has proved: from nothing, that would be the standard library's ten minutes.
beside = subprocess.Popen(
    [str(coil), "build", str(elsewhere / "words"), "--again"],
    env={name: value for name, value in environment.items() if name != "COIL_SHARED"}, stdout=subprocess.PIPE,
    stderr=subprocess.STDOUT, text=True, errors="replace",
)
count = 0
while beside.poll() is None:
    (own / "tidied").unlink(missing_ok=True)
    run(COIL_LIMIT_GB="0", COIL_DAYS="1000")
    count += 1
said_beside = beside.communicate()[0]
check(
    f"a build passes while {count} trials tidy beside it",
    beside.returncode == 0 and "verdict: the whole crate is proved" in said_beside, said_beside[-900:],
)

print(f"{len(failed)} failed")
sys.exit(1 if failed else 0)
