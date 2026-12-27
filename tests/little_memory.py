"""`prepare` starts a step beside another only when the computer has the memory for both.

    py -I tests/little_memory.py COIL SCRATCH TOOLCHAIN

TOOLCHAIN is a stand-in of the test's own: the theorem step of `core` is made slow, so that the one of `std` is ready
while it runs. SCRATCH doesn't exist yet, on the drive of TOOLCHAIN. `COIL_FREE_GB` says how much the pool takes as
free. Each case prepares from nothing.
"""

import os
import pathlib
import re
import subprocess
import sys

coil, scratch, toolchain = (pathlib.Path(word).resolve() for word in sys.argv[1:])
# Places of this test alone: a step that waits here waits for memory and not for another test's place.
base = {name: value for name, value in os.environ.items() if not name.startswith("COIL_")}
base |= {"COIL_PLACES": f"little-memory-{os.getpid()}", "COIL_TOOLCHAIN": str(toolchain), "COIL_TIMES": "1"}
failed: list[str] = []


def check(name: str, holds: bool, detail: str = "") -> None:
    print(f"{'ok  ' if holds else 'FAIL'} {name}{'' if holds else ': ' + detail}", flush=True)
    if not holds:
        failed.append(name)


def prepare(free: int) -> tuple[int, str]:
    own = scratch / str(free)
    done = subprocess.run(
        [str(coil), "prepare"],
        env=base | {"COIL_HOME": str(own / "home"), "COIL_SHARED": str(own / "shared"), "COIL_FREE_GB": str(free)},
        capture_output=True, encoding="utf-8", errors="replace",
    )
    return done.returncode, done.stdout + done.stderr


def ran(said: str, step: str) -> tuple[float, float]:
    found = re.search(rf"ran {step}: from ([0-9.]+) to ([0-9.]+) s", said)
    return (float(found[1]), float(found[2])) if found else (-1.0, -1.0)


def apart(said: str) -> bool:
    """Whether the theorem steps of `core` and `std` ran one after the other."""
    core, std = ran(said, "theorem core"), ran(said, "theorem std")
    return core[0] >= 0 and std[0] >= 0 and (std[0] >= core[1] or core[0] >= std[1])


def beside(said: str) -> list[str]:
    """The steps that started while the theorem step of `core` ran."""
    first, last = ran(said, "theorem core")
    started = re.findall(r"ran ([a-z_]+ [a-z_]+): from ([0-9.]+) to", said)
    return [step for step, at in started if first < float(at) < last - 0.5]


(toolchain / "replay" / "delays").write_text(
    "3000 theorem --crate-name core --library-crates core --output \n", encoding="utf-8"
)
# 200 GB: more than any step is taken to need. 36: a small step fits beside the theorem of `core`, the one of `std`
# does not. 12: a computer of 16 GB.
for free, is_apart in ((200, False), (36, True), (12, True)):
    code, said = prepare(free)
    check(f"{free} GB free: prepare ends well", code == 0, f"{code} {said[-900:]}")
    theorems = f"core {ran(said, 'theorem core')}, std {ran(said, 'theorem std')}"
    how = "one after the other" if is_apart else "side by side"
    check(f"{free} GB free: the theorems of core and std run {how}", apart(said) == is_apart, theorems)
    if free == 36:
        check("36 GB free: other steps still start beside the theorem of core", bool(beside(said)), theorems)
    if free == 12:
        check("12 GB free: no step starts beside another", not beside(said), f"{theorems}: {beside(said)}")

print(f"{len(failed)} failed" if failed else "all as wanted")
sys.exit(1 if failed else 0)
