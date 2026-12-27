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


def held_for(seconds: int, lock: pathlib.Path, folder: pathlib.Path) -> str:
    """What `all` says while the state is held for so long at its start."""
    held = hold(lock)
    release = threading.Timer(seconds, kernel.CloseHandle, [held])
    release.start()
    said = run("all", str(folder), "--again")[1]
    release.join()
    return said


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
                # The command that waits is still at it: what it said came before its end.
                below = list((scratch / "home" / "all").glob("*/build-low"))
                passed_on = bool(below) and ANOTHER in below[0].read_text(encoding="utf-8", errors="replace")
                late.cancel()
                kernel.CloseHandle(held)
        code, said = running.wait(), "".join(lines)
        check("`all` says at once what a command below it waits for", passed_on, said[-600:])
        check("and ends well once the lock is free", code == 0 and "build low: as wanted" in said, f"{code} {said[-600:]}")

        usual = scratch / "home" / "all" / "usual"
        kept = usual.read_text(encoding="utf-8")
        check("`all` keeps how long each command took", " build " in kept, kept)
        usual.unlink()
        own = WAITS + "build low"
        said = held_for(14, lock, scratch / "crates")
        check("and says nothing of a command that takes 14 s", own not in said and ANOTHER in said, said[-600:])
        kept = usual.read_text(encoding="utf-8")
        usual.write_text("".join(f"0 {line.split(' ', 1)[1]}\n" for line in kept.splitlines()), encoding="utf-8", newline="\n")
        said = held_for(14, lock, scratch / "crates")
        check("one that takes far longer than it did is said", own in said and "it last took 0 s" in said, said[-600:])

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
        code, said = run("build", str(low), COIL_WAIT_SECONDS="1")
        ended = "gave up after 1 s of waiting for rattle.exe to end" in said and "It was ended" in said
        check("a program over its limit is ended, and said", code == 2 and ended, f"{code} {said[-600:]}")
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
