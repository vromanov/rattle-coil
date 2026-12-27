"""A file that another program holds for some seconds is waited for, and is no failure of the run.

    py -I tests/held.py COIL PROJECT SCRATCH TOOLCHAIN

PROJECT has `steps`. SCRATCH doesn't exist yet. TOOLCHAIN is a proved one of the test's own, never the installed one:
the test holds some of its shared files, which stops every run that reads them for that time.
"""

import ctypes
import os
import pathlib
import shutil
import subprocess
import sys
import time

coil, project, scratch, toolchain = (pathlib.Path(word).resolve() for word in sys.argv[1:])
# What a test holds is its own. Never the toolchain that a home's `current` names: every run reads that one.
for above in (toolchain, *toolchain.parents):
    if above.parent.name == "toolchains" and (above.parent.parent / "current").is_file():
        sys.exit(f"{above} is the installed toolchain that all runs use: give this test a copy of its own")
base = {name: value for name, value in os.environ.items() if not name.startswith("COIL_")}
environment = base | {"COIL_HOME": str(scratch / "home"), "COIL_TOOLCHAIN": str(toolchain)}
# No clean-up goes on after a run: the test looks at its folders, and deletes them.
environment["COIL_SWEEP_WAIT"] = "1"
kernel = ctypes.WinDLL("kernel32", use_last_error=True)
kernel.CreateFileW.restype = ctypes.c_void_p
kernel.CloseHandle.argtypes = [ctypes.c_void_p]
failed = []


def check(name: str, holds: bool, detail: str = "") -> None:
    print(f"{'ok  ' if holds else 'FAIL'} {name}{'' if holds else ': ' + detail}", flush=True)
    if not holds:
        failed.append(name)


def times() -> str:
    return "".join(log.read_text(encoding="utf-8", errors="replace") for log in scratch.glob("**/logs/times.log"))


def words(command: str) -> list[str]:
    return [str(coil), command, str(scratch / "project/steps")]


def held_for(command: str, seconds: float, state: str, files: list[pathlib.Path]) -> tuple[int, str, float]:
    """A run of `steps` while the files are held, without sharing, for that long after its start."""
    handles = [kernel.CreateFileW(str(file), 0x80000000, 0, None, 3, 0x80, None) for file in files]
    assert ctypes.c_void_p(-1).value not in handles, f"the files can't be held: {ctypes.get_last_error()}"
    started = time.monotonic()
    running = subprocess.Popen(
        words(command), env=environment | {"COIL_STATE": str(scratch / state)}, stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT, encoding="utf-8", errors="replace",
    )
    while running.poll() is None and time.monotonic() - started < seconds:
        time.sleep(0.2)
    for handle in handles:
        kernel.CloseHandle(handle)
    said = running.communicate()[0].replace("\r\n", "\n")
    return running.returncode, said, time.monotonic() - started


def held_once_staged(seconds: float, state: str, files: list[pathlib.Path]) -> tuple[int, str]:
    """A build whose files are held from the moment its first step is staged, so after `coil` has read them and before
    the compiler does. `COIL_TIMES` makes `coil` say that moment."""
    running = subprocess.Popen(
        words("build"), env=environment | {"COIL_STATE": str(scratch / state), "COIL_TIMES": "1"}, stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT, encoding="utf-8", errors="replace",
    )
    said, handles = [], []
    for line in running.stdout:
        said.append(line)
        if not handles and "the stage:" in line:
            handles = [kernel.CreateFileW(str(file), 0x80000000, 0, None, 3, 0x80, None) for file in files]
            assert ctypes.c_void_p(-1).value not in handles, f"the files can't be held: {ctypes.get_last_error()}"
            started = time.monotonic()
        if handles and time.monotonic() - started > seconds:
            break
    time.sleep(0.1)
    for handle in handles:
        kernel.CloseHandle(handle)
    said.append(running.communicate()[0])
    return running.returncode, "".join(said)


shutil.copytree(project / "steps", scratch / "project/steps")
source = next((scratch / "project/steps").glob("*/*.antt"))
# `coil` reads the checked proofs itself. What the standard library was built to, a state that knows it only looks at,
# so there the compiler is the one that finds it held.
checked = sorted(toolchain.glob("proved/*/checked/external/rattle+/bazel/checked_logic/*.oantt"))
built = sorted(toolchain.glob("proved/*/store/external/rattle+/library/core/core.*"))
assert checked and built, "the toolchain has no proofs: prepare it first"

first = subprocess.run(words("build"), env=environment | {"COIL_STATE": str(scratch / "warm")}, capture_output=True)
check("the library builds", first.returncode == 0, first.stdout.decode(errors="replace")[-600:])

# Held between `coil`'s read and the compiler's: the compiler says that the file is busy, and it is started again.
source.write_bytes(source.read_bytes() + b"\n-- another line\n")
code, said = held_once_staged(4, "warm", built)
check("a compiler that finds a file held is started again", code == 0 and "the whole crate is proved" in said, f"{code} {said[-900:]}")
check("and the run says so", "a file is held by another program" in said, said[-900:])

# A new state: `coil` reads the files itself first.
code, said, took = held_for("trial", 5, "new", checked)
told = "waiting for another program that holds" in said
check("`coil` waits for a file that it reads itself, and says so", code == 0 and "passes its trial" in said and told, f"{code} {took:.0f} s {said[-900:]}")

# Held for longer than it waits: no answer, and nothing about the library.
code, said, took = held_for("trial", 60, "new-too", checked)
check("a file held for a minute ends the run without an answer", code == 2 and "passes its trial" not in said, f"{code} {said[-900:]}")
check("after it has waited", took > 15, f"{took:.0f} s")

print(f"{len(failed)} failed")
sys.exit(1 if failed else 0)
