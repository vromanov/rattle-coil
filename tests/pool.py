"""`all` judges builds in its pool, so what could make `build` say no must make `all` say no.

    py -I tests/pool.py COIL SCRATCH TOOLCHAIN [--without-shared]

The project is a copy of `tests/libs`, whose libraries the test damages by name. SCRATCH doesn't exist yet.
TOOLCHAIN is a proved one that the test may damage: it changes a shared proof of the standard library and puts it back. That proof runs once more, which takes
minutes, and `--without-shared` leaves that case out. Each expected verdict is that of `build` alone, in a home of its own.
"""

import ctypes
import os
import pathlib
import shutil
import subprocess
import sys
import time

coil, scratch, toolchain = (pathlib.Path(word).resolve() for word in sys.argv[1:4])
without_shared = sys.argv[4:] == ["--without-shared"]
# The one case that only a real prover tries, for tests/real.py: a stand-in's answer depends on no cache.
only_cache = sys.argv[4:] == ["--cache"]
project = pathlib.Path(__file__).resolve().parent / "libs"
base = {name: value for name, value in os.environ.items() if name == "COIL_PLACES" or not name.startswith("COIL_")}
crates = scratch / "project"
failed = []
LIBRARIES = ("steps", "buffer", "words")
JUDGED = "judged beside the other steps"


def check(name: str, holds: bool, detail: str = "") -> None:
    print(f"{'ok  ' if holds else 'FAIL'} {name}{'' if holds else ': ' + detail}", flush=True)
    if not holds:
        failed.append(name)


def environment(home: str) -> dict[str, str]:
    return base | {"COIL_HOME": str(scratch / home), "COIL_TOOLCHAIN": str(toolchain)}


def run(home: str, *words: str) -> tuple[int, str]:
    done = subprocess.run(
        [str(coil), *words], env=environment(home), capture_output=True, encoding="utf-8", errors="replace"
    )
    return done.returncode, (done.stdout + done.stderr).replace("\r\n", "\n")


def times(home: str) -> str:
    logs = (scratch / home).glob("states/*/logs/times.log")
    return "".join(log.read_text(encoding="utf-8", errors="replace") for log in logs)


def state(home: str) -> pathlib.Path:
    states = [folder for folder in (scratch / home / "states").iterdir() if (folder / "store").is_dir()]
    assert len(states) == 1, states
    return states[0]


def one(pattern: str, root: pathlib.Path) -> pathlib.Path:
    found = list(root.glob(pattern))
    assert len(found) == 1, (pattern, found)
    return found[0]


def damage(file: pathlib.Path) -> tuple[bytes, bytes]:
    """Changes one byte in the middle, or adds one to an empty file, in place: every second name has the change."""
    healthy = file.read_bytes()
    at = len(healthy) // 2
    with file.open("r+b") as opened:
        opened.seek(at)
        opened.write(bytes([healthy[at] ^ 1]) if healthy else b"x")
    return healthy, file.read_bytes()


def alone(library: str) -> bool:
    """Whether `build` alone proves the library as its files are now."""
    code, said = run("alone", "build", str(crates / library), "--again")
    assert code in (0, 1), said[-900:]
    return code == 0


def agrees(name: str, said: str, library: str, holds: bool) -> None:
    wanted = f"build {library}: as wanted"
    refused = f"build {library}: NOT as wanted"
    check(f"{name}: `all` says of {library} what `build` alone says", (wanted in said) == holds and (refused in said) != holds,
          said[-900:])


for library in LIBRARIES:
    shutil.copytree(project / library, crates / library)
source = crates / "words/src/lib.rt"
healthy = source.read_text(encoding="utf-8")


def write(text: str) -> None:
    source.write_text(text, encoding="utf-8", newline="\n")


code, said = run("home", "all", str(crates))
check("all is as wanted", code == 0, f"{code} {said[-900:]}")
check("and the pool judged the builds", times("home").count(JUDGED) == len(LIBRARIES), times("home")[-900:])
holds = alone("words")
check("`build` alone proves words", holds)

if not only_cache:
    # With nothing to prove `all` takes no place: it ends while others hold them all. Its answers are dropped first, as a
    # new build of `coil` reads none, so the pool looks at every step and every trial.
    shutil.rmtree(scratch / "home/answers")
    kernel = ctypes.WinDLL("kernel32")
    places = f"pool-held-{os.getpid()}"
    held = [kernel.CreateMutexW(None, True, f"Global\\coil.place.{places}.{number}") for number in range(16)]
    try:
        done = subprocess.run(
            [str(coil), "all", str(crates)], env=environment("home") | {"COIL_PLACES": places}, capture_output=True,
            encoding="utf-8", errors="replace", timeout=120,
        )
        said = done.stdout + done.stderr
        check("with nothing to prove, `all` waits for no place",
              done.returncode == 0 and "waiting for a place" not in said, f"{done.returncode} {said[-900:]}")
    except subprocess.TimeoutExpired:
        check("with nothing to prove, `all` waits for no place", False, "still waiting after 120 s")
    for one_held in held:
        kernel.ReleaseMutex(one_held)
        kernel.CloseHandle(one_held)

    # A kept theorem of a library with one byte changed, its record unchanged: that of the library, and that of its tests.
    for proof, step in (("words.theorem", "words.theorem"), ("words.tests.theorem", "words.tests")):
        theorem = state("home") / "store/crates/words" / proof
        _, changed = damage(theorem)
        before = times("home").count(f"{step}: proved beside")
        code, said = run("home", "all", str(crates), "--again")
        after = times("home").count(f"{step}: proved beside")
        check(f"a damaged {proof} is proved anew or refused", code != 0 or (after > before and theorem.read_bytes() != changed),
              f"{code}, proved {after - before} more times {said[-900:]}")
        agrees(f"damaged {proof}", said, "words", holds)

    # The same for a shared proof of the standard library.
    if not without_shared:
        shared = one("proved/*/store/external/*/library/std/std.theorem", toolchain)
        original, changed = damage(shared)
        try:
            started = time.monotonic()
            code, said = run("home", "all", str(crates), "--again")
            check(f"a damaged shared proof is proved anew or refused ({time.monotonic() - started:.0f} s)",
                  code != 0 or shared.read_bytes() != changed, f"{code} {said[-900:]}")
            agrees("damaged shared proof", said, "words", holds)
            check("the shared proof is as it was", shared.read_bytes() == original, "its new proof differs")
        finally:
            with shared.open("r+b") as opened:
                opened.write(original)
                opened.truncate()

    # What a trial doesn't check: a test of the library that is false.
    write(healthy + "\n#[cfg(test)]\nmod wrong {\n    #[test]\n    fn is_false() {\n        assert!(1 == 2);\n    }\n}\n")
    code, said = run("home", "trial", str(crates / "words"))
    check("a trial passes with a false test", code == 0 and "passes its trial" in said, f"{code} {said[-900:]}")
    holds = alone("words")
    check("`build` alone refuses it", not holds)
    code, said = run("home", "all", str(crates))
    check("`all` ends with 1", code == 1, f"{code} {said[-900:]}")
    agrees("false test", said, "words", holds)
    write(healthy)

    # A source that changes while the pool runs, after its first steps are made: no answer is kept for what was judged.
    started_with = healthy + "\n// while the pool runs\n"
    write(started_with)
    log = scratch / "raced.log"
    with log.open("w", encoding="utf-8") as out:
        racing = subprocess.Popen([str(coil), "all", str(crates)], env=environment("raced"), stdout=out, stderr=subprocess.STDOUT)
        while racing.poll() is None and "words.contracts: proved beside" not in times("raced"):
            time.sleep(0.05)
        check("the pool was at work", racing.poll() is None, "it ended before the change")
        write(started_with + "// and a line that came later\n")
        racing.wait()
    check("the pool did not judge the changed library", "words: " + JUDGED not in times("raced"), times("raced")[-900:])
    write(started_with)
    code, said = run("raced", "all", str(crates))
    check("no answer was kept for the files of the start", "build words: as wanted\n" in said, said[-900:])
    check("while the others are known", "build buffer: as wanted, known" in said, said[-900:])
    write(healthy)

# A trial's cache is no part of a build: neither a damaged one, nor one of healthy files beside broken ones.
poisoned = 0
for file in state("home").glob("stage/*/trial/**/*.trial.cache/**/*"):
    if file.is_file():
        file.write_bytes(b"poison")
        poisoned += 1
check("there were caches to damage", poisoned > 0)
write(healthy + "\n// beside a damaged cache\n")
holds = alone("words")
code, said = run("home", "all", str(crates))
agrees("damaged trial cache", said, "words", holds)
old = "        rest = rest / 10;\n        if rest == 0 {"
new = "        rest = rest / 10;\n        if rest < 10 {"
assert healthy.count(old) == 1
write(healthy.replace(old, new))
holds = alone("words")
check("`build` alone refuses the broken proof", not holds)
code, said = run("home", "all", str(crates))
check("`all` ends with 1", code == 1, f"{code} {said[-900:]}")
agrees("broken proof beside a healthy trial's cache", said, "words", holds)
write(healthy)

# A project that the pool can't open is left to its commands, which must not wait for what the pool took.
kept = state("home") / "store"
kept.rename(kept.with_name("store-away"))
kept.write_bytes(b"a file where a folder belongs\n")
try:
    done = subprocess.run(
        [str(coil), "all", str(crates), "--again"], env=environment("home"), capture_output=True, encoding="utf-8",
        errors="replace", timeout=120,
    )
    said = done.stdout + done.stderr
    check("a project that can't be opened ends `all`, and no command waits for another", done.returncode != 0 and
          "waiting for another run" not in said, f"{done.returncode} {said[-900:]}")
except subprocess.TimeoutExpired:
    check("a project that can't be opened ends `all`, and no command waits for another", False, "still running after 120 s")
kept.unlink()
kept.with_name("store-away").rename(kept)

print(f"{len(failed)} failed" if failed else "all passed")
sys.exit(1 if failed else 0)
