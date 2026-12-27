"""What a first user meets: the documents name Coil's commands and can be read by part, `new` makes what is needed, and a
refusal says what to do.

    py -I tests/first_user.py COIL SCRATCH TOOLCHAIN

SCRATCH is a folder that doesn't exist yet. TOOLCHAIN is a proved one.
"""

import os
import pathlib
import re
import shutil
import subprocess
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from aside import discard  # noqa: E402

coil, scratch, toolchain = (pathlib.Path(word).resolve() for word in sys.argv[1:4])
# A test's coil that stands stops every run on what it shares, so a test takes a toolchain of its own.
for given in (toolchain,):
    if given.parent.name == "toolchains" and (given.parent.parent / "current").is_file():
        sys.exit(f"{given} is the installed toolchain that all runs use: give this test a toolchain of its own")
scratch.mkdir()
environment = dict(os.environ, COIL_STATE=str(scratch / "state"), COIL_TOOLCHAIN=str(toolchain), COIL_HOME=str(scratch / "home"))
# No clean-up goes on after a run: the test looks at its folders, and deletes them.
environment["COIL_SWEEP_WAIT"] = "1"
project = scratch / "project"
project.mkdir()
failed = []


def check(name: str, holds: bool, detail: str = "") -> None:
    print(f"{'ok  ' if holds else 'FAIL'} {name}{'' if holds else ': ' + detail[-600:]}", flush=True)
    if not holds:
        failed.append(name)


def run(*words: str) -> tuple[int, str]:
    done = subprocess.run([str(coil), *words], cwd=project, env=environment, capture_output=True, encoding="utf-8", errors="replace")
    return done.returncode, done.stdout + done.stderr


def with_crlf(path: pathlib.Path, *words: str) -> tuple[int, str]:
    """Runs the command while the file has CR LF line ends."""
    before = path.read_bytes()
    path.write_bytes(before.replace(b"\n", b"\r\n"))
    answer = run(*words)
    path.write_bytes(before)
    return answer


# The documents.
BAZEL = re.compile(r"bazel (run|build)|rattle build --unproved|MODULE\.bazel")
for document in ["rattle", "guide", "antt", "reference"]:
    code, said = run("docs", document)
    found = BAZEL.search(said)
    check(f"docs {document}: no command of Bazel", code == 0 and not found, found.group(0) if found else said)
code, said = run("docs", "rattle", "parts")
check("docs by part: the headings", code == 0 and "The loop" in said and len(said.splitlines()) < 30, said)
code, said = run("docs", "rattle", "the", "loop")
check("docs by part: one part", code == 0 and said.startswith("## The loop") and "## A whole crate" not in said, said)
code, said = run("docs", "rattle", "no-such-part")
check("docs by part: an unknown one lists them", code == 2 and "The loop" in said, said)

# A new crate.
code, said = run("new", "lines")
crate = project / "lines"
check("new: specs and .gitattributes", code == 0 and (crate / "specs/Lib.antt").is_file()
      and (crate / ".gitattributes").read_text() == "* text=auto eol=lf\n" and (project / "steps/.gitattributes").is_file(), said)
code, said = run("trial", "lines")
check("new: passes its trial", code == 0, said)

# A new program: its proof holds, its bugs are refused, and the program for Windows has the proved code.
code, said = run("new", "--program", "greet")
check("new --program: the program and its proof", code == 0 and (project / "greet/proofs/Lib.antt").is_file(), said)
code, said = run("build", "greet")
check("new --program: proved", code == 0 and "the whole crate is proved" in said, said)
code, said = run("bugs", "greet")
check("new --program: its bugs are refused", code == 0, said)
code, said = run("exe", "greet", "greet.exe", "--proved")
printed = subprocess.run([project / "greet.exe"], capture_output=True).stdout if code == 0 else b""
check("new --program: its .exe has the proved code and prints", printed == b"hello\n", f"{code} {printed!r} {said}")

# CR LF is refused before anything is proved, with its cure.
for name, path, command in [("a proof", crate / "proofs/Lib.antt", "trial"), ("bugs.toml", crate / "bugs.toml", "bugs"),
                            ("a proof of the crate below", project / "steps/proofs/Lib.antt", "trial")]:
    code, said = with_crlf(path, command, "lines")
    check(f"CR LF in {name}: named with its cure",
          code == 2 and "CR LF" in said and "* text=auto eol=lf" in said and path.name in said, f"{code} {said}")

# An open goal is broken into lines.
invariants = crate / "proofs/Invariants.antt"
before = invariants.read_text(encoding="utf-8")
assert before.count("(now.i ≤ length now.items.now)") == 1
invariants.write_text(before.replace("(now.i ≤ length now.items.now)", "(now.i < length now.items.now)"), encoding="utf-8",
                      newline="\n")
code, said = run("trial", "lines")
goals = [line for line in said.splitlines() if not re.match(r"\s*\d*\s*\|", line)]
wide = [f"{len(line)} columns: {line}" for line in goals if len(line) > 120]
check("an open goal: in lines of at most 120 columns", code == 1 and "goal " in said and not wide, "; ".join(wide) or said)
invariants.write_text(before, encoding="utf-8", newline="\n")

# A crate that names Windows alone gets the reason.
program = project / "alone"
(program / "src").mkdir(parents=True)
(program / "BUILD.bazel").write_text('load("@rattle//bazel:rules.bzl", "rattle_binary")\n\n'
                                     'rattle_binary(name = "alone", deps = ["@rattle//library/std"])\n')
(program / "src/main.rt").write_text('#![targets("x86_64-windows")]\n\nfn main() -> u8 {\n    0\n}\n')
code, said = run("build", "alone")
check("Windows alone: says that a verdict is about Linux", code != 0 and "a verdict is about the Linux build" in said, said)

# WINDOWS.bazel, and the program of `extremes`.
code, said = run("new", "--extremes", "cases")
check("new --extremes: the program and probe", code == 0 and (project / "probe/src/lib.rt").is_file(), said)
rules = project / "cases/WINDOWS.bazel"
made = rules.read_text()
rules.write_text('load("@rattle//bazel:rules.bzl", "rattle_binary")\n' + made, newline="\n")
code, said = run("extremes", "cases")
check("extremes: the new program runs, with load() in WINDOWS.bazel", code == 0 and "every case ends in time" in said, said)
rules.write_text('load("@rattle//bazel:rules.bzl", "rattle_binary")\n\nrattle_binary(name = "cases", "oops")\n', newline="\n")
code, said = run("exe", "cases", "cases.exe")
check("WINDOWS.bazel: a refused line has its number", code == 2 and "line 3:" in said, said)
rules.write_text(made, newline="\n")

main = project / "cases/src/main.rt"
text = main.read_text(encoding="utf-8")
assert text.count('println!("sum:zeros n 0");') == 1
main.write_text(text.replace('println!("sum:zeros n 0");', 'println!("usage: cases FILE");'), encoding="utf-8", newline="\n")
code, said = run("extremes", "cases")
check("extremes: a program without case lines is told their form",
      code == 2 and "it printed `usage: cases FILE`" in said and "NAME TIME MEMORY" in said, said)

discard(scratch)
print(f"{len(failed)} failed")
sys.exit(1 if failed else 0)
