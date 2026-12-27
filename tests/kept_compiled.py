"""The kept answer of a build that gets no verdict: it is taken while all that the compile reads is the same, and it
falls with a changed line in the program, in a library that it calls, in its C stand-in or in the toolchain.

    py -I tests/kept_compiled.py COIL PROJECT SCRATCH TOOLCHAIN OTHER

PROJECT has `pipe_check`, a program with foreign code, `kept_check`, one whose rule says `proved = False`, and all below
them. SCRATCH doesn't exist yet. TOOLCHAIN and OTHER are two proved ones that differ in what their files hold, and neither is touched. A stand-in is made
with the GCC that COIL_GCC names.
"""

import os
import pathlib
import shutil
import subprocess
import sys

coil, project, scratch, toolchain, other = (pathlib.Path(word).resolve() for word in sys.argv[1:])
# A test's coil that stands stops every run on what it shares, so a test takes a toolchain of its own.
for given in (toolchain, other):
    if given.parent.name == "toolchains" and (given.parent.parent / "current").is_file():
        sys.exit(f"{given} is the installed toolchain that all runs use: give this test a toolchain of its own")
environment = {name: value for name, value in os.environ.items() if not name.startswith("COIL_") or name in ("COIL_GCC", "COIL_PLACES")}
environment |= {"COIL_HOME": str(scratch / "home"), "COIL_TOOLCHAIN": str(toolchain)}
# No clean-up goes on after a run: the test looks at its folders, and deletes them.
environment["COIL_SWEEP_WAIT"] = "1"
failed = []
FOREIGN = "verdict: none: built and tried, foreign code"
NOTHING = "verdict: nothing is proved: the rule of the crate says `proved = False`"


def check(name: str, holds: bool, detail: str = "") -> None:
    print(f"{'ok  ' if holds else 'FAIL'} {name}{'' if holds else ': ' + detail}", flush=True)
    if not holds:
        failed.append(name)


def run(*words: str) -> tuple[int, str]:
    done = subprocess.run(
        [str(coil), *words], env=environment, capture_output=True, encoding="utf-8", errors="replace"
    )
    return done.returncode, (done.stdout + done.stderr).replace("\r\n", "\n")


def built(program: str, *more: str) -> tuple[int, str, bool]:
    code, said = run("build", str(scratch / "project" / program), *more)
    return code, said, any(line.startswith("Known since") for line in said.splitlines())


def compiled_at(program: str) -> int:
    """When the compiler last ran for this program."""
    return max((log.stat().st_mtime_ns for log in (scratch / "home/exe").glob(f"*/{program}.log")), default=0)


def without_answers(program: str, words: str) -> None:
    """A new build of `coil` reads no kept answer: the program runs again, and nothing is compiled."""
    shutil.rmtree(scratch / "home/answers")
    before = compiled_at(program)
    code, said, is_known = built(program)
    check(f"{program}: without its kept answer it runs anew", code == 1 and words in said and not is_known, f"{code} {said[-600:]}")
    check(f"{program}: and is not compiled anew", before != 0 and compiled_at(program) == before, f"{before} {compiled_at(program)}")


def anew_then_known(program: str, words: str, after: str) -> None:
    """The answer after a change: made anew, and then kept."""
    before = compiled_at(program)
    code, said, is_known = built(program)
    check(f"{program}: {after} makes it run anew", code == 1 and words in said and not is_known, f"{code} {said[-600:]}")
    check(f"{program}: {after} makes it compile anew", compiled_at(program) != before)
    code, said, is_known = built(program)
    check(f"{program}: and then it is known", code == 1 and words in said and is_known, f"{code} {said[-600:]}")


def added(file: pathlib.Path, line: str) -> None:
    file.write_bytes(file.read_bytes() + line.encode())


shutil.copytree(project, scratch / "project", ignore=shutil.ignore_patterns("*.exe", "out"))

for program, words, library in (("pipe_check", FOREIGN, "pipe"), ("kept_check", NOTHING, "kept")):
    code, first, is_known = built(program)
    check(f"{program}: the first run says its words", code == 1 and words in first and not is_known, f"{code} {first[-900:]}")
    code, said, is_known = built(program)
    check(f"{program}: the second is known, and no yes", code == 1 and words in said and is_known, f"{code} {said[-600:]}")
    check(f"{program}: it never says proved of the program", "whole crate is proved" not in said, said[-600:])
    without_answers(program, words)
    added(scratch / "project" / program / "src/main.rt", "\n// another line\n")
    anew_then_known(program, words, "a line of the program")
    added(scratch / "project" / library / "src/lib.rt", "\n// another line\n")
    anew_then_known(program, words, "a line of a library that it calls")
    before = compiled_at(program)
    code, said, is_known = built(program, "--again")
    check(f"{program}: --again runs anew", code == 1 and not is_known, said[-600:])
    check(f"{program}: --again compiles anew", compiled_at(program) != before)

# The stand-in, and a header that it includes from outside `src`.
standin = scratch / "project/pipe_check/src/standin.c"
added(standin, "\n/* another line */\n")
anew_then_known("pipe_check", FOREIGN, "a line of the C stand-in")
header = scratch / "project/pipe_check/near.h"
header.write_text("/* one */\n")
added(standin, '\n#include "../near.h"\n')
anew_then_known("pipe_check", FOREIGN, "a new include")
header.write_text("/* two */\n")
anew_then_known("pipe_check", FOREIGN, "a line of the included header")
without_answers("pipe_check", FOREIGN)

# Another toolchain: what was kept under this one says nothing there.
environment["COIL_TOOLCHAIN"] = str(other)
for program, words in (("pipe_check", FOREIGN), ("kept_check", NOTHING)):
    code, said, is_known = built(program)
    check(f"{program}: another toolchain makes it run anew", code == 1 and words in said and not is_known, said[-600:])
environment["COIL_TOOLCHAIN"] = str(toolchain)
code, said, is_known = built("pipe_check")
check("pipe_check: and it is still known under the first", code == 1 and is_known, said[-600:])

# `all` tells both as known, with their own words.
code, said = run("all", str(scratch / "project/pipe_check"), str(scratch / "project/kept_check"))
code, said = run("all", str(scratch / "project/pipe_check"), str(scratch / "project/kept_check"))
check("`all` tells the foreign one as known", "build pipe_check: built and tried, no verdict: foreign code, known" in said, said[-900:])
check("`all` tells the other as known", "build kept_check: proves nothing, by its own rule, known" in said, said[-900:])
check("and ends with 0", code == 0, f"{code} {said[-900:]}")

# What didn't end as wanted isn't kept.
added(scratch / "project/kept_check/src/main.rt", "\nfn broken( {\n")
for turn in (1, 2):
    code, said, is_known = built("kept_check")
    check(f"a program that doesn't compile is not kept, run {turn}", code != 0 and not is_known, f"{code} {said[-600:]}")

print(f"{len(failed)} failed")
sys.exit(1 if failed else 0)
