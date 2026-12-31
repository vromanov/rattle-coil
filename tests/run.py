"""Runs the tests that need no real prover, side by side.

    coil exe coil out/coil.exe
    coil exe tests/replay out/replay.exe
    py -I tests/run.py out/coil.exe out/replay.exe TOOLCHAIN SCRATCH [NAME...]

TOOLCHAIN gives the logic and the libraries of the stand-in's test toolchains, one of its own for each test. SCRATCH
doesn't exist yet, on the drive of TOOLCHAIN. A test that fails keeps its folder there, with what it printed.
"""

import concurrent.futures
import os
import pathlib
import subprocess
import sys
import time

TESTS = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(TESTS))
from aside import discard  # noqa: E402

# The words of each test, and whether it takes a test toolchain.
WORDS: dict[str, list[str]] = {
    "checkout": ["{coil}", "{work}/checkout"],
    "pool": ["{coil}", "{work}", "{toolchain}"],
    "few_files": ["{coil}", "{work}", "{toolchain}"],
    "licenses": ["{work}"],
    "sample": ["{coil}", "{work}", "{toolchain}"],
    "kept_bugs": ["{coil}", "{work}", "{toolchain}"],
    "rerun": ["{coil}", "{work}", "{toolchain}"],
    "shared": ["{coil}", "{work}", "{toolchain}"],
    "twins": ["{coil}", "{work}", "{toolchain}"],
    "container": ["{coil}", "{work}", "{toolchain}"],
    "prune": ["{coil}", "{work}", "{toolchain}"],
    "stated": ["{coil}", "{work}", "{toolchain}"],
    "threads": ["{coil}", "{work}", "{toolchain}"],
    "digests": ["{coil}", "{work}", "{toolchain}"],
    "unpacked": ["{coil}", "{work}", "{toolchain}"],
    "long_path": ["{coil}", "{work}"],
    "help": ["{coil}"],
    "exe_notes": ["{coil}", "{work}", "{toolchain}"],
    "little_memory": ["{coil}", "{work}", "{toolchain}"],
    "damaged": ["{coil}", "{work}", "{toolchain}"],
    "plan": ["{coil}", "{work}", "{toolchain}"],
}


def stand_in_said(own: pathlib.Path) -> str:
    """What the stand-in refused, as lines that are shown first. `coil` says only that the step gave no answer."""
    for log in (path for path in own.rglob("*.log") if path.is_file()):
        lines = log.read_text(encoding="utf-8", errors="replace").splitlines()
        for at, line in enumerate(lines):
            if line.startswith("error: the stand-in"):
                return "".join(f"FAIL {one}\n" for one in lines[at:at + 3])
    return ""


def run(name: str, coil: str, program: str, given: str, scratch: pathlib.Path) -> tuple[str, bool, float, str]:
    started = time.monotonic()
    own = scratch / name
    own.mkdir()
    toolchain = own / "toolchain"
    words = [word.format(coil=coil, work=own / "work", toolchain=toolchain) for word in WORDS[name]]
    if "{toolchain}" in WORDS[name]:
        subprocess.run([sys.executable, "-I", str(TESTS / "replay.py"), "make", program, given, str(toolchain)], check=True)
    environment = {key: value for key, value in os.environ.items() if not key.startswith("COIL_")}
    # Places of the tests' own: a stand-in's call costs almost nothing, and takes no place from real work.
    environment["COIL_PLACES"] = os.environ.get("COIL_PLACES", "tests")
    done = subprocess.run(
        [sys.executable, "-I", str(TESTS / f"{name}.py"), *words], env=environment, capture_output=True,
        encoding="utf-8", errors="replace",
    )
    said = done.stdout + done.stderr
    holds = done.returncode == 0
    if holds:
        discard(own)
    else:
        (own / "said.txt").write_text(said, encoding="utf-8")
        said = stand_in_said(own) + said
    return name, holds, time.monotonic() - started, said


def main() -> None:
    coil, program, given, scratch = (str(pathlib.Path(word).resolve()) for word in sys.argv[1:5])
    names = sys.argv[5:] or list(WORDS)
    pathlib.Path(scratch).mkdir(parents=True)
    started = time.monotonic()
    failed = []
    with concurrent.futures.ThreadPoolExecutor(len(names)) as pool:
        runs = [pool.submit(run, name, coil, program, given, pathlib.Path(scratch)) for name in names]
        for done in concurrent.futures.as_completed(runs):
            name, holds, took, said = done.result()
            print(f"{'ok  ' if holds else 'FAIL'} {name} ({took:.0f} s)", flush=True)
            if not holds:
                failed.append(name)
                lines = [line for line in said.splitlines() if line.startswith("FAIL") or "Error" in line]
                print("\n".join(f"     {line[:300]}" for line in lines[:8]))
    if not failed:
        discard(pathlib.Path(scratch))
    print(f"{len(names) - len(failed)} of {len(names)} tests passed in {time.monotonic() - started:.0f} s")
    sys.exit(1 if failed else 0)


main()
