"""The key of kept answers says which sources `coil.exe` was built from: a change that can decide a verdict drops them.

    py -I tests/key.py COIL PROJECT SCRATCH TOOLCHAIN

COIL is a `coil.exe` of this repository. PROJECT has the library `steps`. SCRATCH is an empty folder: the copies of the
repository and of the library are made under it, as the folder of `coil`. COIL builds a copy of itself after each
change, and each of those is asked for the same build.
"""

import os
import pathlib
import shutil
import subprocess
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import own  # noqa: E402

coil, project, scratch, toolchain = (pathlib.Path(word).resolve() for word in sys.argv[1:])
# A test's coil that stands stops every run on what it shares, so a test takes a toolchain of its own.
for given in (toolchain,):
    if given.parent.name == "toolchains" and (given.parent.parent / "current").is_file():
        sys.exit(f"{given} is the installed toolchain that all runs use: give this test a toolchain of its own")
repository = pathlib.Path(__file__).resolve().parents[1]
environment = {name: value for name, value in os.environ.items() if not name.startswith("COIL_")}
environment |= {"COIL_HOME": str(scratch), "COIL_TOOLCHAIN": str(toolchain)}
# No clean-up goes on after a run: the test looks at its folders, and deletes them.
environment["COIL_SWEEP_WAIT"] = "1"
failed = []


def check(name: str, holds: bool, detail: str = "") -> None:
    print(f"{'ok  ' if holds else 'FAIL'} {name}{'' if holds else ': ' + detail}", flush=True)
    if not holds:
        failed.append(name)


def run(program: pathlib.Path, *words: str) -> tuple[int, str]:
    done = subprocess.run(
        [str(program), *words], env=environment, capture_output=True, encoding="utf-8", errors="replace"
    )
    return done.returncode, done.stdout + done.stderr


source = scratch / "source"
for crate in own.crates():
    shutil.copytree(repository / crate, source / crate)
shutil.copytree(project / "steps", scratch / "project/steps")


def built(name: str) -> pathlib.Path:
    program = scratch / name
    code, said = run(coil, "exe", str(source / "coil"), str(program))
    if code != 0:
        sys.exit(f"coil can't be built: {said[-2000:]}")
    return program


def asks(what: str, program: pathlib.Path, known: bool) -> None:
    code, said = run(program, "build", str(scratch / "project/steps"))
    check(what, code == 0 and ("\nKnown since " in said) == known, f"{code} {said[-500:]}")


def changed(what: str, name: str, file: str, known: bool, new: bytes | None = None) -> None:
    """Changes one file of the copy of coil, or makes it, builds, asks, and puts it back."""
    path = source / file
    old = path.read_bytes() if path.exists() else None
    path.write_bytes(new if new is not None else old + b"\n// another comment\n")
    asks(what, built(name), known)
    if old is None:
        path.unlink()
    else:
        path.write_bytes(old)


first = built("first.exe")
asks("a first build", first, False)
asks("the same coil knows it", first, True)
# A source is out only if a line of its head begins with the words: said in the middle of a line, they do nothing.
words = "Not part of the key of kept answers"
heads = {
    file: file.read_text(encoding="utf-8").splitlines()[:5]
    for file in sorted(source.glob("*/src/**/*.rt"))
}
out = [file for file, head in heads.items() if any(line.startswith(f"//! {words}") for line in head)]
half = [file.name for file, head in heads.items() if file not in out and words in " ".join(head)]
check("each source that says it is out is out", not half, ", ".join(half))
for number, file in enumerate(out):
    name = file.relative_to(source).as_posix()
    changed(f"a comment in {name}, which is out: the answer is kept", f"out{number}.exe", name, True)
changed("a comment in judge: it asks again", "judge.exe", "judge/src/lib.rt", False)
changed("a comment in the build: it asks again", "build.exe", "coil/src/build.rt", False)
changed("a new module that no list names: it asks again", "new.exe", "coil/src/later.rt", False, b"//! Later.\n")

print(f"{len(failed)} failed")
sys.exit(1 if failed else 0)
