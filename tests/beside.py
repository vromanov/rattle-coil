"""`all` proves the steps of its libraries side by side, within one limit for the whole computer.

    py -I tests/beside.py COIL PROJECT SCRATCH TOOLCHAIN

PROJECT has `steps`, `buffer`, `words`, `disk`, `handover` and `kept`. SCRATCH doesn't exist yet. TOOLCHAIN is a proved
one. Other runs of `coil` on this computer may slow it, and can make it wait, which it says.
"""

import ctypes
import os
import pathlib
import shutil
import subprocess
import sys
import time

coil, project, scratch, toolchain = (pathlib.Path(word).resolve() for word in sys.argv[1:])
base = {name: value for name, value in os.environ.items() if not name.startswith("COIL_")}
# Places of this test's own: it holds all of them, which would stop all other work of the computer.
base["COIL_PLACES"] = "tests-beside"
crates = scratch / "project"
failed = []


def check(name: str, holds: bool, detail: str = "") -> None:
    print(f"{'ok  ' if holds else 'FAIL'} {name}{'' if holds else ': ' + detail}", flush=True)
    if not holds:
        failed.append(name)


def environment(home: str) -> dict[str, str]:
    return base | {"COIL_HOME": str(scratch / home), "COIL_TOOLCHAIN": str(toolchain)}


def run(home: str, *words: str) -> tuple[int, str]:
    done = subprocess.run(
        [str(coil), *words], env=environment(home), capture_output=True, encoding="utf-8", errors="replace"
    )
    return done.returncode, (done.stdout + done.stderr).replace("\r\n", "\n")


def times(home: str) -> str:
    return "".join(log.read_text(encoding="utf-8", errors="replace") for log in (scratch / home).glob("states/*/logs/times.log"))


for library in ("steps", "buffer", "words", "disk", "handover", "kept"):
    shutil.copytree(project / library, crates / library)
source = crates / "words/src/lib.rt"
healthy = source.read_text(encoding="utf-8")
old, new = "        rest = rest / 10;\n        if rest == 0 {", "        rest = rest / 10;\n        if rest < 10 {"
assert healthy.count(old) == 1

# One library's proof is refused: the others are proved side by side, and `build` tells the refusal.
source.write_text(healthy.replace(old, new), encoding="utf-8", newline="\n")
code, said = run("home", "all", str(crates))
told = times("home")
check("steps are proved beside others", told.count(": proved beside ") > 10, told[-900:])
took = [line for line in told.splitlines() if "side by side: " in line]
check("and the run says what that took", len(took) == 1 and "processors busy" in took[0] and "GB at most" in took[0], str(took))
print(f"     {took[0].strip() if took else ''}")
check("the refused library is told", code == 1 and "build words: NOT as wanted" in said, f"{code} {said[-900:]}")
others = [f"build {name}: as wanted" for name in ("buffer", "disk", "handover", "kept", "steps")]
check("the others are as wanted", all(line in said for line in others), said[-900:])
source.write_text(healthy, encoding="utf-8", newline="\n")

# The builds found the steps made: none of them ran a prover.
(crates / "words/src/lib.rt").write_text(healthy + "\n// another line\n", encoding="utf-8", newline="\n")
code, said = run("home", "all", str(crates))
check("and after the repair all is as wanted", code == 0 and "builds: 6 of 6 as wanted" in said, f"{code} {said[-900:]}")

# The places of the computer are all held here: a run of another home waits, says for whom, and goes on when they are
# free. The names are those of `slots.rt`.
kernel = ctypes.WinDLL("kernel32", use_last_error=True)
kernel.CreateMutexW.restype = ctypes.c_void_p
kernel.CreateNamedPipeW.restype = ctypes.c_void_p
held = []
for number in range(16):
    mutex = kernel.CreateMutexW(None, False, f"Global\\coil.place.tests-beside.{number}")
    deadline = time.monotonic() + 900
    while kernel.WaitForSingleObject(ctypes.c_void_p(mutex), 200) not in (0, 0x80) and time.monotonic() < deadline:
        pass
    pipe = kernel.CreateNamedPipeW(f"\\\\.\\pipe\\coil.slot.tests-beside.{number}|`the test` since now", 3, 0, 1, 0, 0, 0, None)
    held.append((mutex, pipe))
waiting = subprocess.Popen(
    [str(coil), "trial", str(crates / "words")], env=environment("other"), stdout=subprocess.PIPE,
    stderr=subprocess.STDOUT, encoding="utf-8", errors="replace",
)
time.sleep(30)
check("a run waits while all places are held", waiting.poll() is None, "it ended")
for mutex, pipe in held:
    kernel.CloseHandle(ctypes.c_void_p(pipe))
    kernel.ReleaseMutex(ctypes.c_void_p(mutex))
    kernel.CloseHandle(ctypes.c_void_p(mutex))
said = waiting.communicate(timeout=900)[0].replace("\r\n", "\n")
check("it says once for whom", said.count("coil: waiting for a place, all ") == 1 and "`the test` since now" in said, said[-900:])
check("and then it passes", waiting.returncode == 0 and "passes its trial" in said, f"{waiting.returncode} {said[-900:]}")

# A holder that is ended leaves its places free.
holder = subprocess.Popen([str(coil), "all", str(crates), "--again"], env=environment("third"), stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT)
while holder.poll() is None and ": proved beside " not in times("third"):
    time.sleep(1)
check("the holder was at work", holder.poll() is None, "it ended before it was ended")
subprocess.run(["taskkill", "/T", "/F", "/PID", str(holder.pid)], capture_output=True)
holder.wait()
(crates / "words/src/lib.rt").write_text(healthy + "\n// a third line\n", encoding="utf-8", newline="\n")
started = time.monotonic()
code, said = run("other", "trial", str(crates / "words"))
check("a run after it gets a place", code == 0 and "waiting for a place" not in said, f"{code} {time.monotonic() - started:.0f} s {said[-900:]}")

print(f"{len(failed)} failed")
sys.exit(1 if failed else 0)
