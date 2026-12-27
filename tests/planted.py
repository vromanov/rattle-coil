"""`coil build` believes no output that isn't what its step wrote.

    py -I tests/planted.py COIL PROJECT STATE TOOLCHAIN

PROJECT is a scratch folder with `steps`, which the test edits and puts back. STATE may be any folder of a state. What
all projects share is where `coil` keeps it, `COIL_SHARED` or `proved` in the toolchain. Each case changes a file and keeps its size and time of last write, which a cache by those two would not see.
"""

import atexit
import os
import pathlib
import re
import shutil
import subprocess
import sys

coil, project, state, toolchain = (pathlib.Path(word).resolve() for word in sys.argv[1:])
# A home of the test's own: no answer that another run kept is taken, and none is left.
environment = dict(os.environ, COIL_STATE=str(state), COIL_TOOLCHAIN=str(toolchain), COIL_TIMES="1", COIL_HOME=f"{state}-home")
# No clean-up goes on after a run: the test looks at its folders, and deletes them.
environment["COIL_SWEEP_WAIT"] = "1"
failed = []
# What a test writes into is its own. Never the toolchain that a home's `current` names: every run reads that one.
for above in (pathlib.Path(environment.get("COIL_SHARED", toolchain / "proved")).resolve(), *pathlib.Path(environment.get("COIL_SHARED", toolchain / "proved")).resolve().parents):
    if above.parent.name == "toolchains" and (above.parent.parent / "current").is_file():
        sys.exit(f"{above} is the installed toolchain that all runs use: give this test a copy of its own")
# A rewritten shared file takes the pack's record away. Each file holds at the end what it held, so the record goes
# back: without it the toolchain would stay without its pack after the tests.
for record in pathlib.Path(environment.get("COIL_SHARED", toolchain / "proved")).glob("*/pack/external.pack.kept"):
    atexit.register(record.write_bytes, record.read_bytes())


def run(command: str) -> tuple[int, str, list[str]]:
    # A build is made to run: a kept answer looks at no output.
    again = ["--again"] if command == "build" else []
    done = subprocess.run([str(coil), command, str(project / "steps"), *again], env=environment, capture_output=True, text=True)
    said = done.stdout + done.stderr
    ran = re.findall(r"the program of (\S+):", said)
    return done.returncode, said, ran


def plant(path: pathlib.Path) -> bytes:
    """Changes one byte in the middle, and gives what the file held."""
    before = path.read_bytes()
    stamp = path.stat()
    at = len(before) // 2
    path.write_bytes(before[:at] + bytes([before[at] ^ 1]) + before[at + 1 :])
    os.utime(path, ns=(stamp.st_atime_ns, stamp.st_mtime_ns))
    after = path.stat()
    assert (after.st_size, after.st_mtime_ns) == (stamp.st_size, stamp.st_mtime_ns)
    return before


def check(name: str, holds: bool, detail: str = "") -> None:
    print(f"{'ok  ' if holds else 'FAIL'} {name}{'' if holds else ': ' + detail}")
    if not holds:
        failed.append(name)


code, said, ran = run("build")
check("the library builds", code == 0 and "verdict: the whole crate is proved" in said, said[-600:])
code, said, ran = run("build")
check("nothing runs a second time", code == 0 and not ran, str(ran))

store = state / "store"
parts = pathlib.Path(environment.get("COIL_SHARED", toolchain / "proved"))
shared = max((part for part in parts.iterdir() if (part / "used").exists()), key=lambda part: (part / "used").stat().st_mtime_ns)
# Of the logic that a library reads. A program's verdict has another beside it, `checked_linux_logic`.
logic = shared / "checked/external/rattle+/bazel/checked_logic"
checked = next(path for path in sorted(logic.rglob("*")) if path.is_file() and path.stat().st_size > 1000)
planted = {
    "the theorem": (store / "crates/steps/steps.theorem", "steps.theorem"),
    "the interface": (store / "crates/steps/steps.rti", "steps.interface"),
    "the typing": (store / "crates/steps/steps.typing", "steps.typing"),
    "the contracts": (store / "crates/steps/steps.contracts", "steps."),
    "a theorem of the standard library": (shared / "store/external/rattle+/library/heap/heap.theorem", "heap.theorem"),
    "a file of the checked logic": (checked, "logic."),
}
for what, (path, step) in planted.items():
    before = plant(path)
    code, said, ran = run("build")
    # A step of the project's own may take the copy that it kept, whose digest is checked in the same way.
    taken = re.search(rf"{re.escape(step)}\S*: the outputs of an earlier run", said)
    again = any(name.startswith(step) for name in ran) or taken is not None
    check(f"{what} that was changed is not believed", code == 0 and again, f"{code} {ran} {said[-300:]}")
    check(f"{what} that was changed: it holds what it held", path.read_bytes() == before)
    if not step.startswith("steps."):
        # What was proved from it holds as it did, since its step wrote the same again.
        others = [name for name in ran if not name.startswith("steps") and not name.startswith(step)]
        check(f"{what} that was changed: nothing else of the shared part is proved again", not others, str(others))

# What all projects share is checked by each that reads it: a change that one state left is seen by a second.
theorem = shared / "store/external/rattle+/library/heap/heap.theorem"
before = plant(theorem)
second = dict(environment, COIL_STATE=f"{state}-second")
done = subprocess.run([str(coil), "build", str(project / "steps"), "--again"], env=second, capture_output=True, text=True)
said = done.stdout + done.stderr
ran = re.findall(r"the program of (\S+):", said)
check("a second state does not believe what was changed in the shared part", done.returncode == 0 and "heap.theorem" in ran, f"{ran} {said[-300:]}")
check("and the shared part holds what it held", theorem.read_bytes() == before)
check("the second state proves nothing else of the shared part", [name for name in ran if not name.startswith("steps.")] == ["heap.theorem"], str(ran))
shutil.rmtree(f"{state}-second", ignore_errors=True)

code, said, ran = run("trial")
check("a trial passes", code == 0, said[-400:])
code, said, ran = run("build")
check("a trial leaves the build's records", code == 0 and not ran, str(ran))

# An output that is kept for an earlier text of a library is checked too.
source = project / "steps/src/lib.rt"
first = source.read_bytes()
source.write_bytes(first + b"\n// another text\n")
code, said, ran = run("build")
check("the other text builds", code == 0, said[-400:])
source.write_bytes(first)
code, said, ran = run("build")
check("the first text is taken from what was kept", code == 0 and not ran, str(ran))
source.write_bytes(first + b"\n// another text\n")
kept = [folder for folder in (state / "earlier/crates_steps_steps.theorem").iterdir() if (folder / "text").exists()]
for folder in kept:
    plant(folder / "0")
code, said, ran = run("build")
check("a changed kept copy is not taken", code == 0 and "steps.theorem" in ran, f"{code} {ran} {said[-300:]}")
source.write_bytes(first)
run("build")

print(f"{len(failed)} failed")
sys.exit(1 if failed else 0)
