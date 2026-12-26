"""`coil build` sees each edit, and says of it what `check build` says.

    py -I tests/edits.py COIL PROJECT STATE TOOLCHAIN [BASH CHECK]

PROJECT is a scratch folder with `steps` and `bisect`, which the test edits and puts back. STATE may be one with the
standard library proved. With BASH and CHECK, which are Git's bash and the lab's `scripts/check`, each case is built by
the lab too, and the two answers are compared.
"""

import os
import pathlib
import re
import shutil
import subprocess
import sys

coil, project, state, toolchain = (pathlib.Path(word).resolve() for word in sys.argv[1:5])
lab = sys.argv[5:]
environment = dict(os.environ, COIL_STATE=str(state), COIL_TOOLCHAIN=str(toolchain), COIL_TIMES="1", COIL_HOME=f"{state}-home")
failed = []


def check(name: str, holds: bool, detail: str = "") -> None:
    print(f"{'ok  ' if holds else 'FAIL'} {name}{'' if holds else ': ' + detail}", flush=True)
    if not holds:
        failed.append(name)


def answer(said: str) -> list[str]:
    """The lines that answer: the verdict with its list, or the errors with what is under each."""
    lines = []
    taken = False
    for line in said.splitlines():
        if line.startswith(("verdict:", "error:")):
            taken = True
        elif not line.startswith("  "):
            taken = False
        if taken:
            lines.append(line.rstrip())
    return lines


def build(folder: pathlib.Path) -> tuple[int, str, list[str]]:
    done = subprocess.run([str(coil), "build", str(folder), "--again"], env=environment, capture_output=True, encoding="utf-8")
    ran = re.findall(r"the program of (\S+):", done.stderr)
    return done.returncode, done.stdout, ran


def case(name: str, proved: bool, folder: pathlib.Path) -> list[str]:
    """Builds, expects the verdict or a refusal, and compares with the lab. It gives the steps that ran."""
    code, said, ran = build(folder)
    holds = code == 0 and "verdict: the whole crate is proved" in said if proved else code == 1 and "error:" in said
    check(f"{name}: {'proved' if proved else 'refused'}", holds, f"{code} {said[-500:]}")
    if lab:
        done = subprocess.run([*lab, "build", folder.as_posix()], capture_output=True, encoding="utf-8")
        theirs = answer(done.stdout + done.stderr)
        ours = answer(said)
        # Where a library and one above it both fail, Bazel says the errors of the step that failed first, which is not
        # the same one each time. `coil` stops at the lowest library. So the errors are compared where both name a file.
        named = [{line.split(":")[0] for line in lines if line.startswith("  --> ")} for lines in (ours, theirs)]
        refused = bool(ours) and bool(theirs) and (not named[0] & named[1] or all(line in theirs for line in ours))
        same = ours == theirs if proved else refused
        check(f"{name}: the lab says the same", same, f"coil {ours[:6]} lab {theirs[:6]}")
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
    ("a line in proofs", program / "proofs/Lib.antt", "steps ≡ 0 → 2 ^ steps ≡ 1", "steps ≡ 0 → 2 ^ steps ≡ 2"),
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
extra.write_text("this is no module\n")
case("a new file of proofs that is wrong", False, program)
extra.unlink()
case("the new file deleted again", True, program)

module = program / "src/extra.rt"
module.write_text("pub fn wrong(x: u8) -> u8\n    ensures { result ≡ x }\n{\n    0\n}\n", encoding="utf-8")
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
