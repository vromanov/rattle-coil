"""`coil build` sees each edit: it proves what is still right, and refuses what an edit broke.

    py -I tests/edits.py COIL PROJECT STATE TOOLCHAIN

PROJECT is a scratch folder with `steps` and `bisect`, which the test edits and puts back. STATE may be one with the
standard library proved.
"""

import os
import pathlib
import re
import shutil
import subprocess
import sys

coil, project, state, toolchain = (pathlib.Path(word).resolve() for word in sys.argv[1:5])
# A test's coil that stands stops every run on what it shares, so a test takes a toolchain of its own.
for given in (toolchain,):
    if given.parent.name == "toolchains" and (given.parent.parent / "current").is_file():
        sys.exit(f"{given} is the installed toolchain that all runs use: give this test a toolchain of its own")
environment = dict(os.environ, COIL_STATE=str(state), COIL_TOOLCHAIN=str(toolchain), COIL_TIMES="1", COIL_HOME=f"{state}-home")
# No clean-up goes on after a run: the test looks at its folders, and deletes them.
environment["COIL_SWEEP_WAIT"] = "1"
failed = []


def check(name: str, holds: bool, detail: str = "") -> None:
    print(f"{'ok  ' if holds else 'FAIL'} {name}{'' if holds else ': ' + detail}", flush=True)
    if not holds:
        failed.append(name)


def build(folder: pathlib.Path) -> tuple[int, str, list[str]]:
    done = subprocess.run([str(coil), "build", str(folder), "--again"], env=environment, capture_output=True, encoding="utf-8")
    ran = re.findall(r"the program of (\S+):", done.stderr)
    return done.returncode, done.stdout, ran


def case(name: str, proved: bool, folder: pathlib.Path) -> list[str]:
    """Builds, and expects the verdict or a refusal. It gives the steps that ran."""
    code, said, ran = build(folder)
    holds = code == 0 and "verdict: the whole crate is proved" in said if proved else code == 1 and "error:" in said
    check(f"{name}: {'proved' if proved else 'refused'}", holds, f"{code} {said[-500:]}")
    return ran


def edited(path: pathlib.Path, old: str, new: str) -> bytes:
    before = path.read_bytes()
    assert before.count(old.encode()) == 1, f"{path}: {old!r}"
    path.write_bytes(before.replace(old.encode(), new.encode()))
    return before


program = project / "bisect"
library = project / "steps"
case("as it is", True, program)
ran = case("nothing changed", True, program)
check("nothing changed: nothing runs", not ran, str(ran))

for name, path, old, new in [
    ("a line in specs", program / "specs/Lib.antt", "→ x ≤ y", "→ x < y"),
    ("a line in proofs", program / "proofs/Invariants.antt", "now.steps + 1 ≡ now.i", "now.steps + 2 ≡ now.i"),
    ("a promise of the library below", library / "src/lib.rt", "self.new ≡ self.old + 1", "self.new ≡ self.old + 2"),
]:
    before = edited(path, old, new)
    case(name, False, program)
    path.write_bytes(before)
    ran = case(f"{name}, put back", True, program)

for name, path in [
    ("a deleted file of proofs", program / "proofs/Invariants.antt"),
    ("a deleted file of the library below", library / "proofs/Invariants.antt"),
]:
    before = path.read_bytes()
    path.unlink()
    case(name, False, program)
    path.write_bytes(before)
    case(f"{name}, put back", True, program)

extra = program / "proofs/Extra.antt"
extra.write_text("this is no module\n", newline="\n")
case("a new file of proofs that is wrong", False, program)
extra.unlink()
case("the new file deleted again", True, program)

module = program / "src/extra.rt"
module.write_text("pub fn wrong(x: u8) -> u8\n    ensures { result ≡ x }\n{\n    0\n}\n", encoding="utf-8", newline="\n")
main = program / "src/main.rt"
before = main.read_bytes()
main.write_bytes(before.replace(b"fn is_sorted(", b"mod extra;\n\nfn is_sorted(", 1))
case("a new source file with a promise that fails", False, program)
main.write_bytes(before)
module.unlink()
case("the new source file deleted again", True, program)

# The same library in two folders, in turns, with one state.
other = project.parent / f"{project.name}-other"
shutil.rmtree(other, ignore_errors=True)
shutil.copytree(project, other)
edited(other / "steps/src/lib.rt", "self.new ≡ self.old + 1", "self.new ≡ self.old + 2")
for turn in (1, 2):
    ran = case(f"turn {turn}, the first folder", True, program)
    case(f"turn {turn}, the folder whose library is wrong", False, other / "bisect")
edited(other / "steps/src/lib.rt", "self.new ≡ self.old + 2", "self.new ≡ self.old + 1")
with (other / "steps/src/lib.rt").open("ab") as source:
    source.write(b"\n// another text\n")
for turn in (1, 2):
    case(f"turn {turn}, the first folder again", True, program)
    ran = case(f"turn {turn}, the other folder with another text", True, other / "bisect")
check("the second turn of two texts runs nothing", not ran, str(ran))
shutil.rmtree(other)

print(f"{len(failed)} failed")
sys.exit(1 if failed else 0)
