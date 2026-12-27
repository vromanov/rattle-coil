"""A state holds what it keeps once, and nothing that a run copied for its programs: is an answer still right after a run
that was killed, two runs at once, and a byte that changed?

    py -I tests/few_files.py COIL SCRATCH TOOLCHAIN

SCRATCH doesn't exist yet: it gets two libraries of a few lines, the second on the first, and the states. It is deleted
at the end.
"""

import ctypes
import ctypes.wintypes
import itertools
import os
import pathlib
import shutil
import subprocess
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from aside import discard  # noqa: E402
from stand_in import slow  # noqa: E402

coil, scratch, toolchain = (pathlib.Path(word).resolve() for word in sys.argv[1:4])
# The one case that only a real prover tries, for tests/real.py: a stand-in starts too fast to be caught.
only_killed = sys.argv[4:] == ["--killed"]
# A shared part of one's own is kept: without it the toolchain's is taken.
environment = {name: value for name, value in os.environ.items() if name in ("COIL_PLACES", "COIL_SHARED") or not name.startswith("COIL_")}
environment |= {"COIL_HOME": str(scratch / "home"), "COIL_TOOLCHAIN": str(toolchain), "COIL_TIMES": "1"}
failed: list[str] = []
numbers = itertools.count()

RULES = 'load("@rattle//bazel:rules.bzl", "rattle_library")\n'
LOW = '#![targets("x86_64-linux")]\n\npub fn one() -> u32\n    ensures { result ≡ 1 }\n{\n    1\n}\n'
TOP = '#![targets("x86_64-linux")]\n\npub fn two() -> u32\n    ensures { result ≡ 2 }\n{\n    low::one() + low::one()\n}\n'
PROOFS = (
    "from RattleGenerated.Prelude use ThisTarget\nmod proofs ⦃this_target : ThisTarget⦄ where\n\n"
    "from Rattle.core.specs.Lemmas.Auto use auto\n\npub ruleset default_tactic = (auto)\n"
)
STARTS = "the program of "


def write(file: pathlib.Path, text: str) -> None:
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_bytes(text.encode())


def crate(name: str, source: str, below: str = "") -> None:
    folder = scratch / "crates" / name
    deps = f'"//crates/{below}", ' if below else ""
    write(folder / "BUILD.bazel", f'{RULES}rattle_library(name = "{name}", deps = [{deps}"@rattle//library/std"])\n')
    write(folder / "src" / "lib.rt", source)
    write(folder / "proofs" / "Lib.antt", PROOFS)


def check(name: str, holds: bool, detail: str = "") -> None:
    print(f"{'ok  ' if holds else 'FAIL'} {name}{'' if holds else ': ' + detail}", flush=True)
    if not holds:
        failed.append(name)


def start(command: str, *words: str) -> tuple[subprocess.Popen, pathlib.Path]:
    """Starts a run of `coil` on `top`. It prints into a file of its own: two runs at once never wait on their reader."""
    log = scratch / f"said-{next(numbers)}.log"
    with log.open("wb") as said:
        running = subprocess.Popen(
            [str(coil), command, str(scratch / "crates" / "top"), *words], env=environment, stdout=said,
            stderr=subprocess.STDOUT,
        )
    return running, log


def finish(started: tuple[subprocess.Popen, pathlib.Path]) -> tuple[int, str, list[str]]:
    """The exit status, what was printed, and the steps whose program ran."""
    running, log = started
    try:
        running.wait(600)
    except subprocess.TimeoutExpired:
        running.kill()
        running.wait()
    said = log.read_text(encoding="utf-8", errors="replace")
    ran = [line.split(STARTS, 1)[1].split(":", 1)[0] for line in said.splitlines() if STARTS in line]
    return running.returncode, said, ran


def run(command: str, *words: str) -> tuple[int, str, list[str]]:
    # A build keeps its answer for a text that it has seen, and would not touch the state: `--again` takes none.
    return finish(start(command, *words, *(["--again"] if command == "build" else [])))


def state() -> pathlib.Path:
    [found] = (scratch / "home" / "states").iterdir()
    return found


def clean_outputs(count: int) -> dict[str, bytes]:
    """The outputs of a state that no run was ever killed in, for the text that the source has now."""
    own = scratch / f"clean-{count}"
    environment["COIL_STATE"] = str(own)
    run("build")
    del environment["COIL_STATE"]
    crates = own / "store" / "crates"
    return {path.relative_to(crates).as_posix(): path.read_bytes() for path in under(crates)}


def under(folder: pathlib.Path) -> list[pathlib.Path]:
    return [path for path in folder.rglob("*") if path.is_file()]


def outputs() -> dict[str, bytes]:
    """What the steps of the project made, by name."""
    crates = state() / "store" / "crates"
    return {path.relative_to(crates).as_posix(): path.read_bytes() for path in under(crates)}


def number(path: pathlib.Path) -> int:
    return os.stat(path).st_ino


def alone(part: str, homes: list[str]) -> list[str]:
    """The files below `part` of the state that have no second name below any of `homes`."""
    there = {number(path) for home in homes for path in under(state() / home)}
    return [path.relative_to(state()).as_posix() for path in under(state() / part) if number(path) not in there]


def copied() -> list[str]:
    """What lies in a stage that a run copied for a program."""
    stages = state() / "stage"
    found = [path.relative_to(stages) for path in under(stages)]
    return [
        path.as_posix()
        for path in found
        if "external" not in path.parts and not any(part.endswith(".cache") for part in path.parts)
    ]


kernel = ctypes.WinDLL("kernel32")
kernel.CreateToolhelp32Snapshot.restype = kernel.OpenProcess.restype = ctypes.wintypes.HANDLE


class Process(ctypes.Structure):
    """PROCESSENTRY32W"""

    _fields_ = [
        ("size", ctypes.wintypes.DWORD), ("usage", ctypes.wintypes.DWORD), ("id", ctypes.wintypes.DWORD),
        ("heap", ctypes.c_size_t), ("module", ctypes.wintypes.DWORD), ("threads", ctypes.wintypes.DWORD),
        ("parent", ctypes.wintypes.DWORD), ("priority", ctypes.c_long), ("flags", ctypes.wintypes.DWORD),
        ("name", ctypes.c_wchar * 260),
    ]


def programs_of(parent: int) -> list[int]:
    """The provers that the process has started and that are there now."""
    snapshot = ctypes.wintypes.HANDLE(kernel.CreateToolhelp32Snapshot(2, 0))
    entry = Process(size=ctypes.sizeof(Process))
    found, more = [], kernel.Process32FirstW(snapshot, ctypes.byref(entry))
    while more:
        if entry.parent == parent and entry.name == "rattle.exe":
            found.append(entry.id)
        more = kernel.Process32NextW(snapshot, ctypes.byref(entry))
    kernel.CloseHandle(snapshot)
    return found


def ended(program: int) -> bool:
    """Whether the process is gone within ten seconds. One that isn't is ended here: it is this test's."""
    handle = ctypes.wintypes.HANDLE(kernel.OpenProcess(0x00100001, False, program))
    if not handle:
        return True
    gone = kernel.WaitForSingleObject(handle, 10_000) == 0
    if not gone:
        kernel.TerminateProcess(handle, 1)
    kernel.CloseHandle(handle)
    return gone


def flip(path: pathlib.Path) -> bytes:
    """Changes one byte in place, so each name of the file has it, and gives what was there."""
    before = path.read_bytes()
    with path.open("r+b") as file:
        file.seek(len(before) // 2)
        file.write(bytes([before[len(before) // 2] ^ 1]))
    return before


crate("low", LOW)
crate("top", TOP, "low")
source = scratch / "crates" / "low" / "src" / "lib.rt"
# Each text has one function more, so that every step of both libraries has other inputs.
MORE = "\npub fn more{0}() -> u32\n    ensures {{ result ≡ {0} }}\n{{\n    {0}\n}}\n"
texts = [LOW + MORE.format(count) for count in range(5)]
try:
    code, said, ran = run("build")
    check("the two libraries build", code == 0 and bool(ran), said[-600:])
    if not only_killed:
        first = outputs()
        check("what is kept for an earlier text is a second name", not alone("earlier", ["store", "kept"]), str(alone("earlier", ["store", "kept"])[:5]))
        check("no file that a run copied for a program stays in a stage", not copied(), str(copied()[:5]))
        logic = under(state() / "stage" / "all.builds" / "prover" / "external")
        check("the logic's second names stay in the builds' stage", bool(logic), "none")

        write(source, texts[0])
        code, said, ran = run("build")
        check("another text builds", code == 0 and "low.theorem" in ran, f"{code} {ran} {said[-600:]}")
        second = outputs()
        write(source, LOW)
        code, said, ran = run("build")
        check("the first text is taken from what was kept", code == 0 and not ran, f"{code} {ran} {said[-600:]}")
        check("and its outputs are the same bytes", outputs() == first, str([name for name in first if outputs().get(name) != first[name]]))

        # A byte that changes: in a kept output, which is the file of the store too, and in one of an earlier text alone.
        theorem = state() / "store" / "crates" / "low" / "low.theorem"
        flip(theorem)
        code, said, ran = run("build")
        check("a changed output is proved again", code == 0 and "low.theorem" in ran, f"{code} {ran} {said[-600:]}")
        check("and holds what it held", outputs() == first)
        current = {number(path) for path in under(state() / "store")}
        old = [p for p in under(state() / "earlier") if p.name == "0" and number(p) not in current and p.stat().st_size]
        check("the other text's outputs are kept", bool(old), "none under earlier")
        for path in old:
            flip(path)
        write(source, texts[0])
        code, said, ran = run("build")
        check("a changed output of an earlier text is not taken", code == 0 and "low.theorem" in ran, f"{code} {ran} {said[-600:]}")
        check("and the other text's outputs are right again", outputs() == second)

        # A run that is killed after its first, second and third program: the next one proves what is missing.
        for count, text in enumerate(texts[1:4], start=1):
            write(source, text)
            slow(toolchain, 500)
            running, log = start("build", "--again")
            while running.poll() is None and log.read_text(encoding="utf-8", errors="replace").count(STARTS) < count:
                time.sleep(0.05)
            check(f"the run is at work when it is killed ({count})", running.poll() is None, "it had ended")
            running.kill()
            running.wait()
            slow(toolchain, 0)
            code, said, ran = run("build")
            check(f"after a run killed at its program {count} the build passes", code == 0, said[-600:])
            made, clean = outputs(), clean_outputs(count)
            stale = [name for name in clean if made.get(name) != clean[name]]
            check(f"and what it keeps is what a run that wasn't killed makes ({count})", not stale, str(stale[:5]))

    # A run that is killed as its program appears: the program ends with it, and holds no file of the state.
    left, seen = [], 0
    slow(toolchain, 500)
    for count in range(8):
        write(source, LOW + MORE.format(100 + count))
        running, _ = start("build", "--again")
        found: list[int] = []
        while not found and running.poll() is None:
            found = programs_of(running.pid)
        running.kill()
        running.wait()
        seen += bool(found)
        left += [program for program in found if not ended(program)]
    check("a run killed as its program starts leaves no program behind", seen == 8 and not left, f"{seen} seen, {len(left)} left")
    slow(toolchain, 0)
    code, said, ran = run("build")
    check("and the next run builds", code == 0, said[-600:])

    if not only_killed:
        # What a run killed while it dropped an old entry leaves: the record, and not the files. The text is one whose entry
        # is still among the four that are kept of a step.
        lost = [path for path in under(state() / "earlier") if path.name == "0"]
        for path in lost:
            path.unlink()
        write(source, texts[2])
        code, said, ran = run("build")
        check("an entry that lost its files is not taken, and the build passes", bool(lost) and code == 0, said[-600:])
        crates = scratch / "clean-2" / "store" / "crates"
        wanted = {path.relative_to(crates).as_posix(): path.read_bytes() for path in under(crates)}
        check("and its outputs are right", outputs() == wanted)

        # Two runs on one state at once: one waits for the other, and neither takes the other's files away.
        write(source, texts[4])
        slow(toolchain, 500)
        pair = [start("build", "--again"), start("build", "--again")]
        results = [finish(running) for running in pair]
        check("two runs at once both pass", all(code == 0 for code, _, _ in results), " / ".join(said[-300:] for _, said, _ in results))
        slow(toolchain, 0)
        made = outputs()
        write(source, LOW)
        run("build")
        write(source, texts[4])
        code, said, ran = run("build")
        check("and what they kept is taken", code == 0 and not ran and outputs() == made, f"{code} {ran} {said[-600:]}")

        code, said, ran = run("trial")
        check("a trial passes", code == 0, said[-600:])
        cache = [path for path in under(state() / "stage" / "top" / "trial") if any(part.endswith(".cache") for part in path.parts)]
        check("its cache stays", bool(cache), "none")
        check("and nothing else that it copied", not copied(), str(copied()[:5]))
        write(scratch / "crates" / "top" / "src" / "lib.rt", TOP + "\n// again\n")
        code, said, ran = run("trial")
        check("a trial after an edit passes with the cache", code == 0, said[-600:])

        code, said, ran = run("lazy")
        folders = [path.name for path in (state() / "tool" / "lazy").iterdir() if path.is_dir() and path.name != "notes"]
        check("the copies that lazy made are gone", not folders, f"{code} {folders} {said[-600:]}")
        check("and what it found was read", "isn't there" not in said and "can't be read" not in said, said[-600:])

finally:
    discard(scratch)

print(f"{len(failed)} failed")
sys.exit(1 if failed else 0)
