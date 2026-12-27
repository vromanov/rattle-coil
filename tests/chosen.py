"""A new toolchain is laid and prepared while the one in use goes on working, and it is taken only when it is whole.

    py -I tests/chosen.py COIL PROJECT SCRATCH TOOLCHAIN PORT PROGRAMS

TOOLCHAIN is a prepared toolchain, which the home of the test has as its `toolchain`. PORT and PROGRAMS are what `coil
lay` takes. SCRATCH doesn't exist yet and is deleted at the end. One prepare runs, so a run takes some 10 minutes.
"""

import os
import pathlib
import shutil
import subprocess
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from aside import discard  # noqa: E402
from reading import read_now  # noqa: E402

coil, project, scratch, toolchain, port, programs = (pathlib.Path(word).resolve() for word in sys.argv[1:])
# A test's coil that stands stops every run on what it shares, so a test takes a toolchain of its own.
for given in (toolchain,):
    if given.parent.name == "toolchains" and (given.parent.parent / "current").is_file():
        sys.exit(f"{given} is the installed toolchain that all runs use: give this test a toolchain of its own")
repository = pathlib.Path(__file__).resolve().parent.parent
home = scratch / "home"
environment = {name: value for name, value in os.environ.items() if not name.startswith("COIL_")}
environment["COIL_HOME"] = str(home)
# No clean-up goes on after a run: the test looks at its folders, and deletes them.
environment["COIL_SWEEP_WAIT"] = "1"
library = project / "words"
failed: list[str] = []


def check(name: str, holds: bool, detail: str = "") -> None:
    print(("ok   " if holds else "FAIL ") + name + ("" if holds else f": {detail[-600:]}"), flush=True)
    if not holds:
        failed.append(name)


def start(*words: str) -> subprocess.Popen[str]:
    return subprocess.Popen(
        [str(coil), *words], env=environment, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace"
    )


def run(*words: str) -> tuple[int, str, float]:
    started = time.monotonic()
    process = start(*words)
    said, _ = process.communicate()
    return process.returncode, said, time.monotonic() - started


def in_use() -> str:
    return run()[1].splitlines()[0].split("toolchain: ")[1].replace("\\", "/")


def current() -> list[str]:
    file = home / "current"
    return file.read_text().split() if file.is_file() else []


scratch.mkdir(parents=True)
home.mkdir()
subprocess.run(["cmd", "/c", "mklink", "/J", str(home / "toolchain"), str(toolchain)], check=True, capture_output=True)
try:
    code, said, before = run("trial", str(library))
    check(f"a home with no `current` takes its `toolchain` ({before:.0f} s)", code == 0 and in_use().endswith("home/toolchain"), said)

    lines = scratch / "toolchain.txt"
    # An empty line changes no meaning, and makes other files.
    lines.write_bytes((repository / "tests" / "toolchain.txt").read_bytes() + b"\n")
    code, said, _ = run("lay", str(lines), str(port), str(programs))
    laid = said.strip().rsplit("coil prepare ", 1)[-1].replace("\\", "/")
    check("lay makes a folder below `toolchains`", code == 0 and laid.startswith(f"{home.as_posix()}/toolchains/"), said)
    check("a laid toolchain isn't in use", current() == [] and in_use().endswith("home/toolchain"), str(current()))
    code, said, _ = run("lay", str(lines), str(port), str(programs))
    check("the same files are laid once", code == 0 and "laid out before" in said, said)

    prepares = [start("prepare", laid)]
    outputs = [read_now(prepares[0])]
    time.sleep(3)
    prepares.append(start("prepare", laid))
    outputs.append(read_now(prepares[-1]))
    trials: list[tuple[int, str, float]] = []
    while any(process.poll() is None for process in prepares):
        trials.append(run("trial", str(library)))
        time.sleep(5)
    said_by = [all_said() for all_said in outputs]
    check("both prepares end well", all(process.returncode == 0 for process in prepares), "\n".join(said_by))
    check(
        "the second waits, and then does nothing",
        "waiting for another run" in said_by[1] and "prepared already" in said_by[1] and "proved for every" in said_by[0],
        "\n".join(said_by),
    )
    broken = [said for code, said, _ in trials if code != 0]
    check(f"no trial fails during the prepare ({len(trials)} trials)", bool(trials) and not broken, "".join(broken))
    waited = [said for _, said, _ in trials if "waiting" in said]
    slowest = max((seconds for _, _, seconds in trials), default=0.0)
    check(f"no trial waits for another run (the slowest took {slowest:.0f} s)", not waited, "".join(waited))
    check("then the new one is in use", current() == [laid.rsplit("/", 1)[1]] and in_use() == laid, f"{current()} {in_use()}")
    code, said, seconds = run("trial", str(library))
    check(f"a trial passes with it ({seconds:.0f} s)", code == 0, said)

    check("the prepare noted the digest of each file", (pathlib.Path(laid) / "digests").is_file())
    fresh = scratch / "fresh"
    for name in ("steps", "buffer", "words"):
        shutil.copytree(project / name, fresh / name)
    environment["COIL_TIMES"] = "1"
    code, said, _ = run("trial", str(fresh / "words"))
    del environment["COIL_TIMES"]
    took = [float(line.split()[-2]) for line in said.splitlines() if "the store:" in line]
    check(f"a new project doesn't read the toolchain whole (the store: {took} s)", code == 0 and took and took[0] < 5.0, said)

    for name, is_prepared in (("0old", True), ("0held", True), ("0named", True), ("0raw", False)):
        (home / "toolchains" / name / "proved").mkdir(parents=True)
        (home / "toolchains" / name / "toolchain.txt").write_text("")
        if name == "0named":
            (home / "toolchains" / name / "name").write_text("kept by hand\n")
        if is_prepared:
            (home / "toolchains" / name / "proved" / "prepared-0").write_text("")
    with (home / "toolchains" / "0held" / "toolchain.txt").open("rb"):
        code, said, _ = run("prepare", laid)
        left = sorted(path.name for path in (home / "toolchains").iterdir())
        check("an old one goes", code == 0 and "0old" not in left, f"{left} {said}")
        check("one that a run holds stays", "0held" in left, f"{left} {said}")
        check("one with a name stays, and is named", "0named" in left and "kept the named" in said, f"{left} {said}")
        check("one that isn't prepared stays", "0raw" in left and laid.rsplit("/", 1)[1] in left, f"{left} {said}")
    code, said, _ = run("prepare", laid)
    check("it goes once nobody holds it", not (home / "toolchains" / "0held").exists(), said)

    # Somebody changes a file of the toolchain: its size and time give it away, and nothing that was proved for the
    # old text is taken. The new shared part is made at once, and the run is ended before it proves it.
    changed = pathlib.Path(laid) / "external" / "rattle+" / "library" / "std" / "BUILD.bazel"
    changed.write_bytes(changed.read_bytes() + b"\n")
    before = {path.name for path in (pathlib.Path(laid) / "proved").iterdir() if path.is_dir()}
    process = start("trial", str(library))
    new: set[str] = set()
    until = time.monotonic() + 180
    while not new and process.poll() is None and time.monotonic() < until:
        time.sleep(0.5)
        new = {path.name for path in (pathlib.Path(laid) / "proved").iterdir() if path.is_dir()} - before
    process.kill()
    process.communicate()
    check("a changed file of the toolchain is noticed", bool(new), f"{before}")
finally:
    # The junction goes first, as itself: what it leads to isn't the test's.
    os.rmdir(home / "toolchain")
    discard(scratch)

print(f"{len(failed)} failed" if failed else "all as wanted")
sys.exit(1 if failed else 0)
