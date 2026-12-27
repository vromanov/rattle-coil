"""The container that every run's programs start in.

    py -I tests/container.py COIL SCRATCH TOOLCHAIN

Windows has one profile for it. Calls that make it and overlap can delete it, and then each start fails. So a run asks
for it only if there is none, one run at a time. The test has a container of its own, `COIL_CONTAINER`, which it can
delete without harm to anybody's runs, and it deletes it at the end.
"""

import ctypes
import os
import pathlib
import shutil
import subprocess
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from reading import read_now  # noqa: E402
from stand_in import slow  # noqa: E402

coil, scratch, toolchain = (pathlib.Path(word).resolve() for word in sys.argv[1:])
# A test's coil that stands stops every run on what it shares, so a test takes a toolchain of its own.
for given in (toolchain,):
    if given.parent.name == "toolchains" and (given.parent.parent / "current").is_file():
        sys.exit(f"{given} is the installed toolchain that all runs use: give this test a toolchain of its own")
project = scratch / "project"
shutil.copytree(pathlib.Path(__file__).resolve().parent / "libs", project)
base = {name: value for name, value in os.environ.items() if name == "COIL_PLACES" or not name.startswith("COIL_")}
own = f"test-{os.getpid()}"
base |= {"COIL_TOOLCHAIN": str(toolchain), "COIL_TIMES": "1", "COIL_SWEEP_WAIT": "1", "COIL_CONTAINER": own}
# How `coil` says that it asked Windows to make the container.
ASKED = "the container had no profile"
failed: list[str] = []


def check(name: str, holds: bool, detail: str = "") -> None:
    print(f"{'ok  ' if holds else 'FAIL'} {name}{'' if holds else ': ' + detail}", flush=True)
    if not holds:
        failed.append(name)


def delete_profile() -> None:
    ctypes.WinDLL("userenv").DeleteAppContainerProfile(f"coil.prover.{own}")


def has_profile() -> bool:
    sid, text, folder = ctypes.c_void_p(), ctypes.c_wchar_p(), ctypes.c_wchar_p()
    userenv = ctypes.WinDLL("userenv")
    userenv.DeriveAppContainerSidFromAppContainerName(f"coil.prover.{own}", ctypes.byref(sid))
    ctypes.WinDLL("advapi32").ConvertSidToStringSidW(sid, ctypes.byref(text))
    return userenv.GetAppContainerFolderPath(text, ctypes.byref(folder)) == 0


def start(state: str, command: str, *words: str, shared: str = "shared") -> subprocess.Popen:
    environment = base | {"COIL_STATE": str(scratch / state), "COIL_HOME": str(scratch / f"{state}-home"),
                          "COIL_SHARED": str(scratch / shared)}
    return subprocess.Popen(
        [str(coil), command, *words], env=environment, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        encoding="utf-8", errors="replace",
    )


def run(state: str, command: str, *words: str) -> tuple[int, str]:
    running = start(state, command, *words)
    said = running.communicate()[0]
    return running.returncode, said


steps = str(project / "steps")
delete_profile()
try:
    # The test takes the lock under which a run makes the container: while it is held, none may make one.
    kernel = ctypes.WinDLL("kernel32")
    lock = kernel.CreateMutexW(None, False, f"Global\\coil.prover.{own}.making")
    kernel.WaitForSingleObject(lock, 0)
    at_once = [start(f"state-{number}", "trial", steps) for number in range(8)]
    reading = [read_now(one) for one in at_once]
    until = time.monotonic() + 60
    while time.monotonic() < until and not all((scratch / f"state-{number}/logs/times.log").is_file() for number in range(8)):
        time.sleep(0.05)
    # The first lines of each run are written before it comes to the container: this is for the rest of its way there.
    time.sleep(3)
    made = has_profile()
    kernel.ReleaseMutex(lock)
    kernel.CloseHandle(lock)
    check("no run makes the container while another holds the lock for it", not made)
    said = [all_said() for all_said in reading]
    codes = [one.returncode for one in at_once]
    failures = "".join(output[-600:] for code, output in zip(codes, said) if code != 0)
    check("8 runs at once with no container all pass", codes == [0] * 8, f"{codes} {failures}")
    asked = sum(output.count(ASKED) for output in said)
    check("and one of them alone asks Windows for it", asked == 1, f"{asked} times")

    code, output = run("state-there", "trial", steps)
    check("with the container there, no run asks for it", code == 0 and ASKED not in output, f"{code} {output[-600:]}")

    # As an older `coil` beside this one can do: the profile is gone while a run goes on.
    slow(toolchain, 500)
    # With a shared part of its own the run has many programs, and most of them are still to come.
    running = start("state-gone", "trial", steps, shared="shared-gone")
    first = ""
    while "the program of " not in first:
        first = running.stdout.readline()
        assert first, "the run ended before it started a program"
    delete_profile()
    rest = running.communicate()[0]
    slow(toolchain, 0)
    check("a run whose container is deleted makes it again and passes", running.returncode == 0 and ASKED in rest,
          f"{running.returncode} {rest[-900:]}")
    times = (scratch / "state-gone/logs/times.log").read_text(encoding="utf-8", errors="replace")
    check("and times.log says so", ASKED in times, times[-600:])

    # A copy of a planted bug whose program can't start: folders are where the logs of the copies go.
    words = str(project / "words")
    bugs = ["bugs", words, "digit_lost", "leading_zero", "--again"]
    code, output = run("state-bugs", *bugs)
    check("both bugs are refused", code == 0 and "2 of 2 bugs are refused" in output, f"{code} {output[-600:]}")
    for worker in ("bug0", "bug1"):
        log = scratch / f"state-bugs/logs/{worker}.log"
        log.unlink(missing_ok=True)
        log.mkdir()
    code, output = run("state-bugs", *bugs)
    check("a bug whose program doesn't start is no answer", code == 2 and "what the start needed" in output,
          f"{code} {output[-900:]}")
    check("and no bug is said to be refused", "refused" not in output, output[-900:])
finally:
    delete_profile()

print(f"{len(failed)} failed")
sys.exit(1 if failed else 0)
