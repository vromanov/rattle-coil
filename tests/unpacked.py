"""A toolchain unpacked from the zip of a release has each folder that a run writes into, though a zip holds files only.

    py -I tests/unpacked.py COIL SCRATCH TOOLCHAIN

COIL is a `coil.exe` of this repository. SCRATCH is an empty folder. TOOLCHAIN is a test toolchain of the stand-in's,
of this test's own: it is prepared here, and both its programs are changed. Its crate is that of `kept_bugs.py`, so
that the stand-in knows each call of its trial. `place.py` asks the same of the real prover.
"""

import ast
import os
import pathlib
import shutil
import subprocess
import sys

# `-I` leaves the script's folders off the path.
sys.dont_write_bytecode = True
TESTS = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(TESTS.parent / "release"))
from archive import noted  # noqa: E402

coil, scratch, toolchain = (pathlib.Path(word).resolve() for word in sys.argv[1:])
environment = {name: value for name, value in os.environ.items() if name == "COIL_PLACES" or not name.startswith("COIL_")}
environment |= {"COIL_HOME": str(scratch / "home"), "COIL_SWEEP_WAIT": "1"}
crate = scratch / "project/kept"
failed = []


def check(name: str, holds: bool, detail: str = "") -> None:
    print(f"{'ok  ' if holds else 'FAIL'} {name}{'' if holds else ': ' + detail}", flush=True)
    if not holds:
        failed.append(name)


def run(of: pathlib.Path, *words: str) -> tuple[int, str]:
    done = subprocess.run(
        [str(coil), *words], env=environment | {"COIL_TOOLCHAIN": str(of)}, capture_output=True,
        encoding="utf-8", errors="replace",
    )
    return done.returncode, done.stdout + done.stderr


module = ast.parse((TESTS / "kept_bugs.py").read_text(encoding="utf-8"))
(files,) = [
    ast.literal_eval(node.value) for node in module.body
    if isinstance(node, ast.Assign) and ast.unparse(node.targets[0]) == "FILES"
]
for name, text in files.items():
    (crate / name).parent.mkdir(parents=True, exist_ok=True)
    (crate / name).write_text(text, encoding="utf-8", newline="\n")

# Each of the two programs names the variable that gives a pack, so that `coil` takes this prover to read packs.
for program in ("rattle.exe", "antt.dll"):
    with (toolchain / "external/rattle+" / program).open("ab") as appended:
        appended.write(b"RATTLE_PACK")

code, said = run(toolchain, "prepare")
check("a prepare proves what is shared", code == 0 and "proved for every project" in said, f"{code} {said[-900:]}")
(shared,) = [part for part in (toolchain / "proved").iterdir() if (part / "granted").is_file()]

unpacked = scratch / "unpacked"
for name in noted(toolchain):
    (unpacked / name).parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(toolchain / name, unpacked / name)
# The stand-in's answers are no part of the toolchain, and it looks for them beside itself.
shutil.copytree(toolchain / "replay", unpacked / "replay")
# For all packages and all restricted ones, as `replay.py` gives it.
for container in ("*S-1-15-2-1", "*S-1-15-2-2"):
    words = ["icacls", str(unpacked / "replay"), "/grant", f"{container}:(OI)(CI)RX"]
    subprocess.run(words, check=True, capture_output=True)
part = unpacked / "proved" / shared.name
check("the zip holds no pack", not (part / "pack").exists(), str(sorted(part.iterdir())))

code, said = run(unpacked, "trial", str(crate))
check("a run there takes it over, and passes", code == 0 and "new at its place" in said, f"{code} {said[-900:]}")
missing = [name for name in ("store", "checked", "kept", "pack") if not (part / name).is_dir()]
check("each part of the shared folder is there", not missing, f"missing: {missing}")
code, said = run(unpacked, "prepare")
check("a prepare there proves nothing, and says so", code == 0 and "nothing was proved" in said, f"{code} {said[-900:]}")
check("and writes the pack", (part / "pack/external.pack").is_file(), str(sorted((part / "pack").iterdir())))
code, said = run(unpacked, "prepare")
check("then it is prepared", code == 0 and "prepared already" in said, f"{code} {said[-600:]}")

print(f"{len(failed)} failed")
sys.exit(1 if failed else 0)
