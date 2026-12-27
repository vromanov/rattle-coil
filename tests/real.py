"""Runs the tests that ask the real prover: once for each new toolchain, before it is taken as `current`.

    coil exe coil out/coil.exe
    py -I tests/real.py out/coil.exe TOOLCHAIN SCRATCH CRATES [NAME...]
    py -I tests/real.py ... --other TOOLCHAIN2 --port PORT PROGRAMS

TOOLCHAIN is a proved toolchain of the tests' own, never the installed one. SCRATCH doesn't exist yet, on the drive of
TOOLCHAIN. CRATES is the folder `crates` of the disk map, whose `crates.paths` names the crates of the other
repositories: some tests need both. `--other` and `--port` add the two tests that need them,
and COIL_GCC names the `gcc.exe` that the one with `--other` makes a stand-in with. A test that fails keeps its
folder in SCRATCH, with what it printed.

Most tests run side by side, `--jobs` of them. Those that change the toolchain, hold its files, or time what waits for
what, run one at a time, beside the others, on a copy of TOOLCHAIN in SCRATCH: TOOLCHAIN itself is only read.
"""

import argparse
import concurrent.futures
import os
import pathlib
import shutil
import subprocess
import sys
import time

TESTS = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(TESTS))
from aside import discard  # noqa: E402

# The words of each test. `{project}` is a copy of CRATES of its own, `{new}` doesn't exist yet, `{empty}` is empty.
SIDE: dict[str, list[str]] = {
    "answers": ["{coil}", "{project}", "{empty}", "{toolchain}"],
    "apart": ["{coil}", "{new}", "{toolchain}"],
    "beside": ["{coil}", "{project}", "{new}", "{toolchain}"],
    "closed_bodies": ["{coil}", "{empty}", "{toolchain}"],
    "drive": ["{coil}", "{new}"],
    "edits": ["{coil}", "{project}", "{empty}", "{toolchain}"],
    "extremes_stack": ["{coil}", "{new}"],
    "few_files": ["{coil}", "{new}", "{toolchain}", "--killed"],
    "first_user": ["{coil}", "{new}", "{toolchain}"],
    "forgets": ["{coil}", "{new}", "{toolchain}", "{rattle}"],
    "kept_searches": ["{coil}", "{new}"],
    "key": ["{coil}", "{project}", "{empty}", "{toolchain}"],
    "misfit": ["{coil}", "{project}", "{new}", "{toolchain}"],
    "noanswer": ["{coil}", "{project}", "{empty}", "{toolchain}"],
    "pool": ["{coil}", "{new}", "{toolchain}", "--cache"],
    "proved": ["{coil}", "{new}", "{toolchain}"],
    "stages": ["{coil}", "{new}", "{toolchain}"],
    "sweep": ["{coil}", "{new}", "{toolchain}"],
    "target_note": ["{coil}", "{new}", "{toolchain}"],
    "tidy": ["{coil}", "{project}", "{empty}", "{toolchain}"],
    "trial_cost": ["{coil}", "{new}", "{toolchain}"],
}
ALONE: dict[str, list[str]] = {
    "blocked": ["{coil}", "{new}", "{toolchain}", "{toolchain}/proved"],
    "held": ["{coil}", "{project}", "{new}", "{toolchain}"],
    "logic": ["{coil}", "{project}", "{empty}", "{toolchain}"],
    "pack_build": ["{coil}", "{project}", "{new}", "{toolchain}"],
    "place": ["{coil}", "{project}", "{new}", "{toolchain}"],
    "planted": ["{coil}", "{project}", "{empty}", "{toolchain}"],
    "previous": ["{coil}", "{new}", "{toolchain}"],
    "waits": ["{coil}", "{new}", "{toolchain}"],
}
WITH_OTHER = {"kept_compiled": ["{coil}", "{project}", "{new}", "{toolchain}", "{other}"]}
WITH_PORT = {"chosen": ["{coil}", "{project}", "{new}", "{toolchain}", "{port}", "{programs}"]}
# A report has at most 20 lines: so many for what failed.
FAILED_LINES = 14


def lay_crates(crates: pathlib.Path, into: pathlib.Path) -> None:
    """The crates of the folder and those that its `crates.paths` names, side by side in one folder, as tests copy them."""
    named = crates / "crates.paths"
    lines = named.read_text(encoding="utf-8").splitlines() if named.is_file() else []
    for folder in [crates, *(crates / line.strip() for line in lines if line.strip() and not line.startswith("#"))]:
        for crate in folder.iterdir():
            if crate.is_dir() and not (into / crate.name).exists():
                shutil.copytree(crate, into / crate.name, ignore=shutil.ignore_patterns("logs", "out", "*.exe"))


def run(name: str, words: list[str], places: dict[str, str], crates: pathlib.Path, scratch: pathlib.Path) -> tuple[str, bool, float, str]:
    started = time.monotonic()
    own = scratch / name
    own.mkdir()
    (own / "empty").mkdir()
    if any("{project}" in word for word in words):
        lay_crates(crates, own / "crates")
    # `{rattle}` is a copy of the first folder that `crates.paths` names alone: the crates of rattle-base, all with proofs.
    if any("{rattle}" in word for word in words):
        named = (crates / "crates.paths").read_text(encoding="utf-8").splitlines()
        first = next(line.strip() for line in named if line.strip() and not line.startswith("#"))
        shutil.copytree(crates / first, own / "rattle", ignore=shutil.ignore_patterns("logs", "out", "*.exe"))
    given = [word.format(project=own / "crates", rattle=own / "rattle", new=own / "new", empty=own / "empty", **places)
             for word in words]
    environment = {key: value for key, value in os.environ.items() if not key.startswith("COIL_") or key == "COIL_GCC"}
    # A test that names no home of its own writes into its folder here, and never into the user's.
    environment["COIL_HOME"] = str(own / "home")
    environment["COIL_TOOLCHAIN"] = places["toolchain"]
    script = TESTS / f"{name}.py"
    command = [sys.executable, "-I", str(script)] if script.exists() else [shutil.which("sh") or "sh", (TESTS / f"{name}.sh").as_posix()]
    done = subprocess.run(command + given, env=environment, capture_output=True, encoding="utf-8", errors="replace")
    said = done.stdout + done.stderr
    holds = done.returncode == 0
    if holds:
        discard(own)
    else:
        (own / "said.txt").write_text(said, encoding="utf-8")
    return name, holds, time.monotonic() - started, said


def pack_records(toolchain: str) -> dict[pathlib.Path, tuple[list[str], bool]]:
    """What each pack's record says, and whether the pack of the size and time that it names is there. Its second line
    also has the file's number, which `coil` notes anew where a toolchain is used at a new place, as a fresh copy is at
    its first run: that alone is no change."""
    found = {}
    for record in pathlib.Path(toolchain).glob("proved/*/pack/external.pack.kept"):
        digest, state, *rest = record.read_text(encoding="utf-8").splitlines()
        pack = record.with_name("external.pack")
        size, written = state.split(" ")[:2]
        # Windows counts the time of a write in steps of 100 ns from 1601.
        is_there = pack.is_file() and (int(size), int(written)) == (
            pack.stat().st_size, pack.stat().st_mtime_ns // 100 + 116_444_736_000_000_000)
        found[record] = ([digest, *rest], is_there)
    return found


def is_worse(before: dict[pathlib.Path, tuple[list[str], bool]], after: dict[pathlib.Path, tuple[list[str], bool]]) -> bool:
    """Whether a record is gone, says another thing, or no longer names the pack that is there."""
    return any(
        record not in after or after[record][0] != said or (was_there and not after[record][1])
        for record, (said, was_there) in before.items()
    )


def telling(said: str) -> str:
    """The first line that names a fault, or else the last one."""
    lines = [line for line in said.splitlines() if line.strip()]
    named = [line for line in lines if line.startswith(("FAIL", "WRONG", "error")) or "Error:" in line]
    return (named or lines[-1:] or ["no output"])[0 if named else -1][:200]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("coil")
    parser.add_argument("toolchain")
    parser.add_argument("scratch")
    parser.add_argument("crates")
    parser.add_argument("names", nargs="*")
    parser.add_argument("--jobs", type=int, default=6, help="tests at once: each can take 16 GB and more processors than one")
    parser.add_argument("--other")
    parser.add_argument("--port", nargs=2, metavar=("PORT", "PROGRAMS"))
    asked = parser.parse_intermixed_args()

    def whole(word: str) -> str:
        return pathlib.Path(word).resolve().as_posix()

    places = {"coil": whole(asked.coil), "toolchain": whole(asked.toolchain)}
    side, alone, left = dict(SIDE), dict(ALONE), []
    if asked.other:
        places["other"] = whole(asked.other)
        side |= WITH_OTHER
    else:
        left.append("kept_compiled (--other)")
    if asked.port:
        places["port"], places["programs"] = (whole(word) for word in asked.port)
        side |= WITH_PORT
    else:
        left.append("chosen (--port)")
    if asked.names:
        side = {name: words for name, words in side.items() if name in asked.names}
        alone = {name: words for name, words in alone.items() if name in asked.names}
        left = []
    scratch = pathlib.Path(asked.scratch).resolve()
    scratch.mkdir(parents=True)
    crates = pathlib.Path(asked.crates).resolve()
    started = time.monotonic()
    records = pack_records(places["toolchain"])
    results = []
    with concurrent.futures.ThreadPoolExecutor(asked.jobs) as pool, concurrent.futures.ThreadPoolExecutor(1) as lane:
        runs = [pool.submit(run, name, words, places, crates, scratch) for name, words in side.items()]
        if alone:
            copy = scratch / "toolchain"
            copied = lane.submit(shutil.copytree, places["toolchain"], copy)
            own = places | {"toolchain": copy.as_posix()}
            runs += [lane.submit(run, name, words, own, crates, scratch) for name, words in alone.items()]
            copied.result()
        results += [done.result() for done in concurrent.futures.as_completed(runs)]
    if alone:
        discard(scratch / "toolchain")
    failed = [(name, said) for name, holds, _, said in results if not holds]
    for name, said in failed[: FAILED_LINES // 2]:
        print(f"FAIL {name}: {scratch / name / 'said.txt'}\n     {telling(said)}")
    if failed[FAILED_LINES // 2 :]:
        print(f"FAIL also: {', '.join(name for name, _ in failed[FAILED_LINES // 2 :])}")
    # The toolchain that was asked about is the one that is taken as `current`: the tests leave it its pack.
    changed = is_worse(records, pack_records(places["toolchain"]))
    if changed:
        print("FAIL a test left the pack's record of the toolchain changed: `coil prepare` writes it anew")
    if left:
        print(f"not run: {', '.join(left)}")
    print(f"times: {', '.join(f'{name} {took:.0f} s' for name, _, took, _ in sorted(results, key=lambda one: -one[2]))}")
    if not failed:
        discard(scratch)
    print(f"{len(results) - len(failed)} of {len(results)} tests passed in {time.monotonic() - started:.0f} s")
    sys.exit(1 if failed or changed else 0)


main()
