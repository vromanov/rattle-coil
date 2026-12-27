"""A run whose output nobody reads holds up no other run: it holds no lock that they wait for, and does its work.

    py -I tests/blocked.py COIL SCRATCH TOOLCHAIN SHARED

SCRATCH doesn't exist yet: it gets two libraries of a few lines and the states, and is deleted at the end. SHARED is a
shared part of the test's own, proved, such as `coil prepare` leaves: never the installed toolchain's.
"""

import os
import pathlib
import shutil
import subprocess
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from aside import discard  # noqa: E402

coil, scratch, toolchain, shared = (pathlib.Path(word).resolve() for word in sys.argv[1:])
for above in (shared, *shared.parents):
    if above.parent.name == "toolchains" and (above.parent.parent / "current").is_file():
        sys.exit(f"{above} is the installed toolchain that all runs use: give this test a shared part of its own")
environment = {name: value for name, value in os.environ.items() if not name.startswith("COIL_")}
environment |= {"COIL_HOME": str(scratch / "home"), "COIL_TOOLCHAIN": str(toolchain), "COIL_SHARED": str(shared)}
# No clean-up goes on after a run: the test looks at its folders, and deletes them.
environment["COIL_SWEEP_WAIT"] = "1"
failed: list[str] = []

RULES = 'load("@rattle//bazel:rules.bzl", "rattle_library")\n'
LOW = '#![targets("x86_64-linux")]\n\npub fn one() -> u32\n    ensures { result ≡ 1 }\n{\n    1\n}\n'
PROOFS = (
    "from RattleGenerated.Prelude use ThisTarget\nmod proofs ⦃this_target : ThisTarget⦄ where\n\n"
    "from Rattle.core.specs.Lemmas.Auto use auto\n\npub ruleset default_tactic = (auto)\n"
)


def write(file: pathlib.Path, text: str) -> None:
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_bytes(text.encode())


def check(name: str, holds: bool, detail: str = "") -> None:
    print(f"{'ok  ' if holds else 'FAIL'} {name}{'' if holds else ': ' + detail}", flush=True)
    if not holds:
        failed.append(name)


def log_of(state: str) -> str:
    file = scratch / state / "logs/times.log"
    return file.read_text(encoding="utf-8", errors="replace") if file.is_file() else ""


def command(library: str, state: str, **more: str) -> dict:
    return {"args": [str(coil), "build", str(scratch / "crates" / library)], "env": environment | {"COIL_STATE": str(scratch / state)} | more}


def main() -> int:
    scratch.mkdir(parents=True)
    unread = None
    try:
        for library in ("first", "second"):
            folder = scratch / "crates" / library
            write(folder / "BUILD.bazel", f'{RULES}rattle_library(name = "{library}", deps = ["@rattle//library/std"])\n')
            write(folder / "src" / "lib.rt", LOW)
            write(folder / "proofs" / "Lib.antt", PROOFS)
        # Every line of its times goes to a pipe that holds 4 KB and that nobody reads.
        unread = subprocess.Popen(**command("first", "one", COIL_TIMES="1"), stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        # Until it has done all it does, or stands.
        before, stood = "", time.monotonic()
        while time.monotonic() - stood < 15 and unread.poll() is None and "  the end: " not in before:
            time.sleep(1)
            now = log_of("one")
            if now != before:
                before, stood = now, time.monotonic()
        check("the run whose output nobody reads does its work", "  the end: " in log_of("one"), log_of("one")[-300:])

        started = time.monotonic()
        try:
            done = subprocess.run(**command("second", "two"), capture_output=True, encoding="utf-8", errors="replace", timeout=240)
            said, code = done.stdout + done.stderr, done.returncode
        except subprocess.TimeoutExpired:
            said, code = "it didn't end", -1
        took = time.monotonic() - started
        check("a second run on the same shared part ends", code == 0, f"{code} after {took:.0f} s {said[-400:]}")
        check("and waited for nobody", "waiting for another run" not in said, said[-400:])

        out, errors = unread.communicate(timeout=600)
        check("the first one ends once it is read", unread.returncode == 0, f"{unread.returncode} {errors[-400:]}")
        check("and none of its lines is lost", b"the end: " in errors and b"reading the project" in errors, repr(errors[-200:]))
    finally:
        if unread is not None and unread.poll() is None:
            unread.kill()
            unread.communicate()
        discard(scratch)
    print(f"{len(failed)} not as wanted" if failed else "all as wanted")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
