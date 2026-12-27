"""Does `coil` say what it waits for, also below `all`, and give up after its limit?

    py -I tests/waits.py COIL SCRATCH TOOLCHAIN

SCRATCH doesn't exist yet: it gets a library of a few lines, a program that sleeps, and the state. It is deleted at the
end.
"""

import ctypes
import os
import pathlib
import shutil
import subprocess
import sys
import threading
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from aside import discard  # noqa: E402

coil, scratch, toolchain = (pathlib.Path(word).resolve() for word in sys.argv[1:])
# A test's coil that stands stops every run on what it shares, so a test takes a toolchain of its own.
for given in (toolchain,):
    if given.parent.name == "toolchains" and (given.parent.parent / "current").is_file():
        sys.exit(f"{given} is the installed toolchain that all runs use: give this test a toolchain of its own")
environment = {name: value for name, value in os.environ.items() if not name.startswith("COIL_")}
environment |= {"COIL_HOME": str(scratch / "home"), "COIL_TOOLCHAIN": str(toolchain), "COIL_STATE": str(scratch / "state")}
# No clean-up goes on after a run: the test looks at its folders, and deletes them.
environment["COIL_SWEEP_WAIT"] = "1"
failed: list[str] = []

RULES = 'load("@rattle//bazel:rules.bzl", "rattle_library")\n'
LOW = '#![targets("x86_64-linux")]\n\npub fn one() -> u32\n    ensures { result ≡ 1 }\n{\n    1\n}\n'
PROOFS = (
    "from RattleGenerated.Prelude use ThisTarget\nmod proofs ⦃this_target : ThisTarget⦄ where\n\n"
    "from Rattle.core.specs.Lemmas.Auto use auto\n\npub ruleset default_tactic = (auto)\n"
)
PROGRAM = 'rattle_binary(name = "sleeps", deps = ["@rattle//library/std"])\n'
SLEEPS = (
    '#![targets("x86_64-linux")]\n\nfn main() {\n    std::thread::sleep(std::time::Duration::from_secs(13));\n'
    '    println!("awake");\n}\n'
)
WAITS = "coil: waiting for "
ANOTHER = WAITS + "another run that is at work with this project"


def write(file: pathlib.Path, text: str) -> None:
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_bytes(text.encode())


def check(name: str, holds: bool, detail: str = "") -> None:
    print(f"{'ok  ' if holds else 'FAIL'} {name}{'' if holds else ': ' + detail}", flush=True)
    if not holds:
        failed.append(name)


kernel = ctypes.WinDLL("kernel32", use_last_error=True)
kernel.CreateFileW.restype = ctypes.c_void_p
kernel.CloseHandle.argtypes = [ctypes.c_void_p]


def hold(file: pathlib.Path) -> int:
    """Takes the lock as a run does: for writing, shared with nobody."""
    file.parent.mkdir(parents=True, exist_ok=True)
    handle = kernel.CreateFileW(str(file), 0x4000_0000, 0, None, 4, 0x80, None)
    if handle == ctypes.c_void_p(-1).value:
        raise OSError(f"{file} can't be held")
    return handle


def run(*words: str, **more: str) -> tuple[int, str]:
    done = subprocess.run(
        [str(coil), *words], env=environment | more, capture_output=True, encoding="utf-8", errors="replace", timeout=900
    )
    return done.returncode, done.stdout + done.stderr


class Process(ctypes.Structure):
    """`PROCESSENTRY32W`, one process of the list that Windows gives."""

    _fields_ = [
        ("size", ctypes.c_uint32), ("usage", ctypes.c_uint32), ("pid", ctypes.c_uint32), ("heap", ctypes.c_size_t),
        ("module", ctypes.c_uint32), ("threads", ctypes.c_uint32), ("parent", ctypes.c_uint32),
        ("priority", ctypes.c_long), ("flags", ctypes.c_uint32), ("name", ctypes.c_wchar * 260),
    ]


kernel.CreateToolhelp32Snapshot.restype = ctypes.c_void_p
kernel.OpenProcess.restype = ctypes.c_void_p
for listed in (kernel.Process32FirstW, kernel.Process32NextW):
    listed.argtypes = [ctypes.c_void_p, ctypes.POINTER(Process)]
ntdll = ctypes.WinDLL("ntdll")
ntdll.NtSuspendProcess.argtypes = [ctypes.c_void_p]


def compilers(parent: int) -> list[int]:
    """The `rattle.exe` that the process of this id has started and that run."""
    listing = kernel.CreateToolhelp32Snapshot(2, 0)
    one, found = Process(), []
    one.size = ctypes.sizeof(one)
    more = kernel.Process32FirstW(listing, ctypes.byref(one))
    while more:
        if one.parent == parent and one.name.lower() == "rattle.exe":
            found.append(one.pid)
        more = kernel.Process32NextW(listing, ctypes.byref(one))
    kernel.CloseHandle(listing)
    return found


def suspend(pid: int) -> bool:
    # PROCESS_SUSPEND_RESUME
    process = kernel.OpenProcess(0x0800, False, pid)
    if not process:
        return False
    stopped = ntdll.NtSuspendProcess(process) == 0
    kernel.CloseHandle(process)
    return stopped


def run_stopped(*words: str, **more: str) -> tuple[int, str, bool]:
    """`run`, with the first compiler that this `coil` starts suspended, so that its step never ends, however fast this
    computer is. The last of the answer says whether one was."""
    with subprocess.Popen(
        [str(coil), *words], env=environment | more, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding="utf-8",
        errors="replace",
    ) as running:
        stopped = False
        while not stopped and running.poll() is None:
            stopped = any(suspend(pid) for pid in compilers(running.pid))
            time.sleep(0.002)
        said, _ = running.communicate(timeout=900)
    return running.returncode, said, stopped


def main() -> int:
    scratch.mkdir(parents=True)
    try:
        low = scratch / "crates" / "low"
        write(low / "BUILD.bazel", f'{RULES}rattle_library(name = "low", deps = ["@rattle//library/std"])\n')
        write(low / "src" / "lib.rt", LOW)
        write(low / "proofs" / "Lib.antt", PROOFS)
        lock = scratch / "state" / "lock"

        held = hold(lock)
        started = time.monotonic()
        code, said = run("build", str(low), COIL_WAIT_SECONDS="3")
        kernel.CloseHandle(held)
        took = time.monotonic() - started
        check("a held state: it says for whom it waits", ANOTHER in said, said[-600:])
        gave_up = "gave up after 3 s of waiting for another run" in said and "is still held" in said
        check("and gives up with that reason", code == 2 and gave_up, f"{code} {said[-600:]}")
        check("after its limit", 3 <= took < 60, f"{took:.0f} s")

        held = hold(lock)
        running = subprocess.Popen(
            [str(coil), "all", str(scratch / "crates")], env=environment, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            encoding="utf-8", errors="replace",
        )
        # Never for ever, also if the line doesn't come.
        late = threading.Timer(120, kernel.CloseHandle, [held])
        late.start()
        lines, passed_on = [], False
        for line in running.stdout:
            lines.append(line)
            if not passed_on and line.startswith(ANOTHER) and late.is_alive():
                # `all` is still at it: what it said came before its end.
                passed_on = True
                late.cancel()
                kernel.CloseHandle(held)
        code, said = running.wait(), "".join(lines)
        check("`all` says at once what it waits for", passed_on, said[-600:])
        check("and ends well once the lock is free", code == 0 and "build low: as wanted" in said, f"{code} {said[-600:]}")

        # What `all` says of a command of its own that takes far longer than it did isn't tried: holding the state no
        # longer makes a command wait, since the pool of `all` builds the libraries itself and is what waits.
        # A state of another folder, which the limit of the states deletes after a build of `all`.
        shutil.copytree(scratch / "crates", scratch / "other")
        bare = {name: value for name, value in environment.items() if name != "COIL_STATE"}
        first = subprocess.run([str(coil), "build", str(low), "--again"], env=bare, capture_output=True, timeout=900)
        done = subprocess.run(
            [str(coil), "all", str(scratch / "other"), "--again"], env=bare | {"COIL_DAYS": "0"}, capture_output=True,
            encoding="utf-8", errors="replace", timeout=900,
        )
        said = done.stdout + done.stderr
        gone = first.returncode == 0 and done.stdout.count("coil: deleted the state of") >= 1
        seen = f"first {first.returncode}, {sorted(p.name for p in (scratch / 'home/states').iterdir())} {said[:900]}"
        check("`all` shows what the limit of the states deleted", gone and "build low: as wanted" in said, seen)

        write(low / "src" / "lib.rt", LOW + "\n")
        code, said, stopped = run_stopped("build", str(low), "--again", COIL_WAIT_SECONDS="3")
        ended = "gave up after 3 s of waiting for rattle.exe to end" in said and "It was ended" in said
        check("a program over its limit is ended, and said", stopped and code == 2 and ended,
              f"suspended {stopped}: {code} {said[-600:]}")
        code, said = run("build", str(low))
        check("and the next run proves", code == 0, f"{code} {said[-600:]}")

        times = scratch / "state" / "logs" / "times.log"
        times.write_bytes(b"an old line\n" * 500_000)
        run("build", str(low), "--again")
        kept = times.read_text(encoding="utf-8")
        check("a long log of earlier runs is cut", len(kept) < 2_200_000, str(len(kept)))
        check("and the run's first line is in it", "reading the project and planning" in kept, kept[-600:])

        write(scratch / "crates" / "sleeps" / "WINDOWS.bazel", PROGRAM)
        write(scratch / "crates" / "sleeps" / "src" / "main.rt", SLEEPS)
        code, said = run("run", str(scratch / "crates" / "sleeps"), COIL_WAIT_SECONDS="1800")
        check("a program that runs for long is said to be waited for", f"{WAITS}" in said and "to end: its output" in said, said[-600:])
        check("and its output follows", code == 0 and "awake" in said, f"{code} {said[-600:]}")
    finally:
        discard(scratch)
    print(f"{len(failed)} not as wanted" if failed else "all as wanted")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
