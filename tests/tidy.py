"""The limit of the states: what goes, what stays, and that it is said.

    py -I tests/tidy.py COIL PROJECT SCRATCH TOOLCHAIN

SCRATCH is an empty folder that stands for the folder of `coil`, `COIL_HOME`: the states are made under it, so no real one
is touched.
PROJECT has `steps`. The big files are sparse: they have a size and take no disk.
"""

import os
import shutil
import pathlib
import subprocess
import sys
import time

coil, project, scratch, toolchain = (pathlib.Path(word).resolve() for word in sys.argv[1:])
root = scratch / "states"
environment = {name: value for name, value in os.environ.items() if not name.startswith("COIL_")}
parts = scratch / "parts"
environment |= {"COIL_HOME": str(scratch), "COIL_TOOLCHAIN": str(toolchain), "COIL_SHARED": str(parts)}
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
    big.write_bytes(b"")
    subprocess.run(["fsutil", "sparse", "setflag", str(big)], check=True, capture_output=True)
    os.truncate(big, size)
    for number in range(1, names):
        os.link(big, folder / f"store/big{number}")
    return folder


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
check("a state that no run used for 14 days goes", not old.exists())
check("and it is said, with its project and size", "C:/projects/old (1.0 GB): no run used it for 20 days" in said, said)
check("one that a run holds stays", (held / "store/big").exists())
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
linked = state("linked", 3, 2 * GB, names=5)
said = run(COIL_LIMIT_GB="5", COIL_DAYS="1000")
check("over the limit the one used longest ago goes", not other.exists() and "C:/projects/other" in said, said)
check("a file counts once, however many names it has", linked.exists(), said)
check("the newer ones stay", recent.exists())

(own / "tidied").unlink()
lately = state("lately", 0, 1000)
said = run(COIL_LIMIT_GB="0", COIL_DAYS="1000")
check("one that was used in the last hour stays, whatever the limit", lately.exists(), said)
check("with no room the others go", not linked.exists() and not recent.exists() and not held.exists(), said)
check("the state of the run stays", (own / "store/crates/steps").is_dir())
check("its spare parts go, and it is said", not (own / "earlier").exists() and "deleted" in said, said)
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
