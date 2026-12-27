"""The kept answers: one is given only for the text that it was given for.

    py -I tests/answers.py COIL PROJECT SCRATCH TOOLCHAIN

PROJECT has `steps`, `buffer` and `words`. SCRATCH is an empty folder: the copies of the project, the states and the
answers are made under it, as the folder of `coil`. Each change must give a run that asks again. The same text must give
the kept answer, also in another folder.
"""

import os
import pathlib
import shutil
import subprocess
import sys
import time
import tomllib

coil, project, scratch, toolchain = (pathlib.Path(word).resolve() for word in sys.argv[1:])
# A test's coil that stands stops every run on what it shares, so a test takes a toolchain of its own.
for given in (toolchain,):
    if given.parent.name == "toolchains" and (given.parent.parent / "current").is_file():
        sys.exit(f"{given} is the installed toolchain that all runs use: give this test a toolchain of its own")
environment = {name: value for name, value in os.environ.items() if not name.startswith("COIL_")}
environment |= {"COIL_HOME": str(scratch), "COIL_TOOLCHAIN": str(toolchain)}
# No clean-up goes on after a run: the test looks at its folders, and deletes them.
environment["COIL_SWEEP_WAIT"] = "1"
failed = []


def check(name: str, holds: bool, detail: str = "") -> None:
    print(f"{'ok  ' if holds else 'FAIL'} {name}{'' if holds else ': ' + detail}", flush=True)
    if not holds:
        failed.append(name)


def run(*words: str) -> tuple[int, str, float]:
    since = time.monotonic()
    done = subprocess.run(
        [str(coil), *words], env=environment, capture_output=True, encoding="utf-8", errors="replace"
    )
    return done.returncode, done.stdout + done.stderr, time.monotonic() - since


def is_known(said: str) -> bool:
    return "\nKnown since " in said


def copy(name: str) -> pathlib.Path:
    folder = scratch / name
    for library in ("steps", "buffer", "words"):
        shutil.copytree(project / library, folder / library)
    return folder


def asks(what: str, folder: pathlib.Path, *words: str) -> None:
    """A run that must ask again, and pass."""
    code, said, seconds = run("build", str(folder / "words"), *words)
    check(f"{what}: the build asks again", code == 0 and not is_known(said), f"{code} {said[-300:]}")


def knows(what: str, folder: pathlib.Path) -> None:
    code, said, seconds = run("build", str(folder / "words"))
    check(f"{what}: the kept answer ({seconds:.1f} s)", code == 0 and is_known(said), f"{code} {said[-300:]}")


one = copy("one")
asks("a first build", one)
knows("a second one", one)
knows("the same text in another folder", copy("two"))
asks("with --again", one, "--again")

# What a toolchain calls itself is said with each answer, and is part of none.
called = toolchain / "name"
was = called.read_bytes() if called.exists() else None
for new in ("one name", "another name", None):
    called.write_text(f"{new}\n") if new else called.unlink()
    knows(f"the toolchain's name is now {new}", one)
    said = [line for line in run("build", str(one / "words"))[1].splitlines() if "calls itself" in line]
    check(f"and it is said: {new}", said == ([f"the toolchain calls itself: {new}"] if new else []), str(said))
if was is not None:
    called.write_bytes(was)


def changed(what: str, file: str, new: bytes | None) -> None:
    """Changes one file, or makes it, asks, and puts it back."""
    path = one / file
    old = path.read_bytes() if path.exists() else None
    path.write_bytes(new(old) if callable(new) else new)
    asks(what, one)
    if old is None:
        path.unlink()
    else:
        path.write_bytes(old)


changed("one byte in the library", "words/src/lib.rt", lambda old: old + b"\n")
changed("one byte in a library below", "buffer/src/lib.rt", lambda old: old + b"\n")
changed("one byte in a proof two below", "steps/proofs/Lib.antt", lambda old: old + b"\n")
changed("a new empty file", "words/src/empty", b"")
(one / "words/src/empty").write_bytes(b"")
(one / "words/src/empty").rename(one / "words/src/renamed")
asks("a renamed file", one)
(one / "words/src/renamed").unlink()
# Rattle refuses CR LF in a clause, so a source can't show this: the rule's file may have them.
changed("lines that end with CR LF", "words/BUILD.bazel", lambda old: old.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n"))
knows("each file put back", one)

other = copy("three")
(other / "words").rename(other / "letters")
rule = other / "letters/BUILD.bazel"
rule.write_bytes(rule.read_bytes().replace(b'name = "words"', b'name = "letters"'))
code, said, seconds = run("build", str(other / "letters"))
check("another name of the library: the build asks again", not is_known(said), said[-300:])

# A file that is changed while the run reads it: neither the old text nor the new one gets an answer.
source = one / "words/src/lib.rt"
original = source.read_bytes()
during = original + b"\n// while it runs\n"
source.write_bytes(during)
running = subprocess.Popen(
    [str(coil), "build", str(one / "words")], env=environment, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
    encoding="utf-8", errors="replace",
)
# The run has read the project when it has copied it to its state.
copies = lambda: [path for path in scratch.glob("states/*/store/crates/words/src/lib.rt") if path.read_bytes() == during]
while not copies() and running.poll() is None:
    time.sleep(0.05)
source.write_bytes(during + b"// and again\n")
said = running.communicate()[0]
check("a build whose file changes passes", running.returncode == 0, said[-300:])
asks("the text that it changed to", one)
source.write_bytes(during)
asks("the text that it began with", one)
source.write_bytes(original)

bug = tomllib.loads((one / "words/bugs.toml").read_text())["bug"][0]
text = (one / "words" / bug.get("file", "src/lib.rt")).read_bytes()
(one / "words" / bug.get("file", "src/lib.rt")).write_bytes(text.replace(bug["old"].encode(), bug["new"].encode(), 1))
for turn in ("a build that fails", "and again"):
    code, said, seconds = run("build", str(one / "words"))
    check(f"{turn}: no kept answer", code == 1 and not is_known(said), f"{code} {said[-300:]}")
(one / "words" / bug.get("file", "src/lib.rt")).write_bytes(text)


def bugs(what: str, known: bool, *names: str) -> None:
    code, said, seconds = run("bugs", str(one / "words"), *names)
    check(f"{what} ({seconds:.1f} s)", code == 0 and is_known(said) == known, f"{code} {said[-500:]}")


bugs("a first run of a bug", False, bug["name"])
bugs("a second one is known", True, bug["name"])
below = one / "steps/src/lib.rt"
text = below.read_bytes()
body = text.replace(b"let (mine, other) = Half::pair();", b"let _unused: u8 = 0; let (mine, other) = Half::pair();", 1)
contract = text.replace(b"self.old + 1 }", b"self.old + 1 }\n        ensures { self.old < self.new }", 1)
check("the library below is as the next two expect", body != text and contract != text)
below.write_bytes(body)
bugs("another body below: the answer is kept", True, bug["name"])
below.write_bytes(contract)
bugs("another contract below: it runs again", False, bug["name"])
below.write_bytes(text)
listed = one / "words/bugs.toml"
text = listed.read_bytes()
listed.write_bytes(text + b"\n")
bugs("another list of bugs: it runs again", False, bug["name"])
listed.write_bytes(text)

code, said, seconds = run("all", str(one))
check(f"all: each is as wanted ({seconds:.0f} s)", code == 0 and "builds: 3 of 3 as wanted" in said, f"{code} {said[-900:]}")
code, said, seconds = run("all", str(one))
kept = "builds: 3 of 3 as wanted, 3 of them known before" in said and "bugs: 3 of 3 as wanted, 3 of them known before" in said
check(f"all: a second time each is known ({seconds:.1f} s)", code == 0 and kept, f"{code} {said[-900:]}")
(one / "words" / bug.get("file", "src/lib.rt")).write_bytes((one / "words" / bug.get("file", "src/lib.rt")).read_bytes().replace(bug["old"].encode(), bug["new"].encode(), 1))
code, said, seconds = run("all", str(one / "steps"), str(one / "words"))
whole = "== build-words" in said and "build words: NOT as wanted" in said
check(f"all: a failed one is printed whole, and it ends with 1 ({seconds:.0f} s)", code == 1 and whole, f"{code} {said[-900:]}")

print(f"{len(failed)} failed")
sys.exit(1 if failed else 0)
