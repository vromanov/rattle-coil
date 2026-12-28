"""What is kept from an earlier run is taken only as it was written.

    py -I tests/damaged.py COIL SCRATCH TOOLCHAIN

COIL is a `coil.exe` of this repository. SCRATCH is an empty folder. A computer that loses its power can leave a file
that is empty, that is cut short, or that has its length and holds zeros. The test puts each of these in the place of
every kept answer, refusal and call. A run then has to ask again, and never says that something is proved because a
file is there.
"""

import os
import pathlib
import shutil
import subprocess
import sys

coil, scratch, toolchain = (pathlib.Path(word).resolve() for word in sys.argv[1:])
# A test's coil that stands stops every run on what it shares, so a test takes a toolchain of its own.
for given in (toolchain,):
    if given.parent.name == "toolchains" and (given.parent.parent / "current").is_file():
        sys.exit(f"{given} is the installed toolchain that all runs use: give this test a toolchain of its own")
home = scratch / "home"
environment = {name: value for name, value in os.environ.items() if name == "COIL_PLACES" or not name.startswith("COIL_")}
environment |= {"COIL_HOME": str(home), "COIL_TOOLCHAIN": str(toolchain), "COIL_SWEEP_WAIT": "1"}
project = scratch / "project"
shutil.copytree(pathlib.Path(__file__).resolve().parent / "libs", project)
LONG_AGO = 1_600_000_000
VERDICT = "verdict: the whole crate is proved"
REFUSED = "2 of 2 bugs are refused"
KNOWN = "Known since"
DAMAGES = {
    "empty": lambda data: b"",
    "zeros": lambda data: bytes(len(data)),
    "cut": lambda data: data[:-20],
    "longer": lambda data: data + b"more\n",
    "a byte of it": lambda data: data[:-5] + bytes([data[-5] ^ 1]) + data[-4:],
}
failed = []


def check(name: str, holds: bool, detail: str = "") -> None:
    print(f"{'ok  ' if holds else 'FAIL'} {name}{'' if holds else ': ' + detail}", flush=True)
    if not holds:
        failed.append(name)


def run(*words: str) -> tuple[int, str]:
    done = subprocess.run([str(coil), *words], env=environment, capture_output=True, encoding="utf-8", errors="replace")
    return done.returncode, done.stdout + done.stderr


def kept(folder: str) -> list[pathlib.Path]:
    """The files of this folder that hold an answer. An `of-` file only names the last one."""
    return [path for path in home.glob(folder) if path.is_file() and not path.name.startswith("of-") and path.name != "looked"]


def logged() -> str:
    return "".join(log.read_text(encoding="utf-8", errors="replace") for log in home.glob("states/*/logs/times.log"))


build = ("build", str(project / "words"))
code, said = run(*build)
check("a build is proved", code == 0 and VERDICT in said and KNOWN not in said, f"{code} {said[-600:]}")
code, said = run(*build)
check("and known the next time", code == 0 and VERDICT in said and KNOWN in said, f"{code} {said[-600:]}")
answers = kept("answers/*")
check("one answer is kept", len(answers) == 1, str(answers))

os.utime(answers[0], (LONG_AGO, LONG_AGO))
before = answers[0].stat()
code, said = run(*build)
after = answers[0].stat()
check("an answer that is taken counts its days anew", KNOWN in said and after.st_mtime > LONG_AGO, str(after))
check("and isn't written for that", after.st_ino == before.st_ino and after.st_size == before.st_size, f"{before} {after}")

whole = answers[0].read_bytes()
for name, damage in DAMAGES.items():
    answers[0].write_bytes(damage(whole))
    code, said = run(*build)
    check(f"{name}: the build is asked again", code == 0 and VERDICT in said and KNOWN not in said, f"{code} {said[-600:]}")
    code, said = run(*build)
    check(f"{name}: and its answer is kept again", code == 0 and VERDICT in said and KNOWN in said, f"{code} {said[-600:]}")

bugs = ("bugs", str(project / "words"), "digit_lost", "leading_zero")
code, said = run(*bugs)
check("two bugs are refused", code == 0 and REFUSED in said, f"{code} {said[-600:]}")
for name, damage in DAMAGES.items():
    files = kept("answers/*") + kept("states/*/calls/*")
    check(f"{name}: refusals and calls are kept", len(files) > 2, str(files))
    for file in files:
        file.write_bytes(damage(file.read_bytes()))
    start = len(logged())
    code, said = run(*bugs)
    check(f"{name}: the bugs are refused by a new run", code == 0 and REFUSED in said, f"{code} {said[-600:]}")
    check(f"{name}: and the log says why", "its file is damaged" in logged()[start:], logged()[start:][-600:])

print(f"{len(failed)} failed")
sys.exit(1 if failed else 0)
