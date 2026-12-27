"""No run waits for the clean-up of old states, and one that is ended leaves nothing that is taken for a state.

    py -I tests/sweep.py COIL SCRATCH TOOLCHAIN [FILES]

SCRATCH doesn't exist yet: it gets a library of a few lines, and the folder of `coil` with an old state of FILES small
files (50,000). It is deleted at the end. The times are of a build beside the clean-up, and of one without it.
"""

import os
import pathlib
import shutil
import subprocess
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from aside import discard  # noqa: E402

coil, scratch, toolchain = (pathlib.Path(word).resolve() for word in sys.argv[1:4])
# A test's coil that stands stops every run on what it shares, so a test takes a toolchain of its own.
for given in (toolchain,):
    if given.parent.name == "toolchains" and (given.parent.parent / "current").is_file():
        sys.exit(f"{given} is the installed toolchain that all runs use: give this test a toolchain of its own")
FILES = int(sys.argv[4]) if sys.argv[4:] else 50_000
environment = {name: value for name, value in os.environ.items() if not name.startswith("COIL_")}
environment |= {"COIL_HOME": str(scratch / "home"), "COIL_TOOLCHAIN": str(toolchain)}
states, trash = scratch / "home" / "states", scratch / "home" / "states.gone"
failed: list[str] = []

RULES = 'load("@rattle//bazel:rules.bzl", "rattle_library")\n'
LOW = '#![targets("x86_64-linux")]\n\npub fn one() -> u32\n    ensures { result ≡ 1 }\n{\n    1\n}\n'
PROOFS = (
    "from RattleGenerated.Prelude use ThisTarget\nmod proofs ⦃this_target : ThisTarget⦄ where\n\n"
    "from Rattle.core.specs.Lemmas.Auto use auto\n\npub ruleset default_tactic = (auto)\n"
)
GONE = "coil: deleted the state of C:/projects/old"


def write(file: pathlib.Path, text: str) -> None:
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_bytes(text.encode())


def check(name: str, holds: bool, detail: str = "") -> None:
    print(f"{'ok  ' if holds else 'FAIL'} {name}{'' if holds else ': ' + detail}", flush=True)
    if not holds:
        failed.append(name)


changes = 0


def build() -> tuple[float, str]:
    """Builds the library with a text that it never had, so that it is proved."""
    global changes
    changes += 1
    write(scratch / "crates/low/src/lib.rt", LOW + "\n" * changes)
    started = time.monotonic()
    done = subprocess.run(
        [str(coil), "build", str(scratch / "crates/low")], env=environment, capture_output=True, encoding="utf-8",
        errors="replace", timeout=900,
    )
    said = done.stdout + done.stderr
    if done.returncode:
        check(f"build {changes} passes", False, said[-600:])
    return time.monotonic() - started, said


def sweepers() -> list[str]:
    """The processes that sweep this scratch folder: of the `coil` under test alone, never a shell or another program
    whose command line happens to hold these words, which the test would wait for and then end."""
    asked = (
        f"Get-CimInstance Win32_Process | Where-Object {{ $_.ExecutablePath -eq '{coil}' -and $_.CommandLine -match "
        f"' sweep ' -and $_.CommandLine -match '{scratch.name}' }} | ForEach-Object {{ $_.ProcessId }}"
    )
    done = subprocess.run(["powershell", "-NoProfile", "-Command", asked], capture_output=True, text=True)
    return done.stdout.split()


def wait_until(holds, seconds: int) -> bool:
    ends = time.monotonic() + seconds
    while not holds():
        if time.monotonic() > ends:
            return False
        time.sleep(1)
    return True


def left() -> int:
    return sum(len(files) for _, _, files in os.walk(trash))


def old_state(name: str) -> pathlib.Path:
    """A state that a run used 20 days ago, with FILES small files."""
    old = states / name
    write(old / "lock", "")
    write(old / "project", f"C:/projects/{name}")
    write(old / "logs/times.log", "a run\n")
    for number in range(FILES):
        if number % 1000 == 0:
            (old / f"store/{number // 1000}").mkdir(parents=True)
        (old / f"store/{number // 1000}/{number}").write_bytes(b"x")
    then = time.time() - 20 * 86_400
    os.utime(old / "logs/times.log", (then, then))
    for marker in states.glob("*/tidied"):
        marker.unlink()
    return old


def main() -> int:
    scratch.mkdir(parents=True)
    try:
        write(scratch / "crates/low/BUILD.bazel", f'{RULES}rattle_library(name = "low", deps = ["@rattle//library/std"])\n')
        write(scratch / "crates/low/proofs/Lib.antt", PROOFS)
        build()
        check("the sweeper of the first run ends", wait_until(lambda: not sweepers(), 300), "it stayed")
        alone = min(build()[0] for _ in range(2))
        wait_until(lambda: not sweepers(), 300)

        old = old_state("old")

        took, said = build()
        check("the run that finds it due answers before the clean-up ends", old.exists() or left() > 0, f"{took:.0f} s")
        check("the old state is moved out of the way", wait_until(lambda: not old.exists(), 300), "it is there")
        check("and its files are still being deleted", bool(sweepers()) and left() > 0, f"{sweepers()} {left()} left")
        beside, said = build()
        held = left()
        print(f"     a build alone {alone:.1f} s, the one that started the clean-up {took:.1f} s, one beside it {beside:.1f} s; "
              f"{FILES - held} of {FILES} files were deleted by its end")
        check("a run beside the clean-up answers as fast as without it", beside <= alone * 1.5 + 3, f"{beside:.0f} s, alone {alone:.0f} s")
        check("the next run says what was deleted", GONE in said, said[-900:])

        check("and all of them go", wait_until(lambda: not sweepers() and left() == 0, 1800), f"{left()} left")

        # One more, whose sweeper is ended as soon as the state is moved.
        other = old_state("other")
        build()
        running = sweepers()
        check("a sweeper is at work", bool(running), "none")
        wait_until(lambda: not other.exists(), 300)
        for pid in running:
            subprocess.run(["taskkill", "/F", "/PID", pid], capture_output=True)
        held = left()
        check("an ended one leaves files", wait_until(lambda: not sweepers(), 30) and held > 0, f"{held} left")
        names = sorted(path.name for path in states.iterdir())
        check("and nothing that is taken for a state", not {"old", "other"} & set(names) and len(names) == 1, f"{names}")
        build()
        finished = wait_until(lambda: not sweepers() and left() == 0, 1800)
        check("the next run's sweeper deletes the rest", finished, f"{left()} left")
    finally:
        for pid in sweepers():
            subprocess.run(["taskkill", "/F", "/PID", pid], capture_output=True)
        discard(scratch)
    print(f"{len(failed)} not as wanted" if failed else "all as wanted")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
