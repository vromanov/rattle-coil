"""A toolchain unpacked from the zip of a release has each folder that a run writes into, though a zip holds files only.

    py -I tests/unpacked.py COIL SCRATCH TOOLCHAIN

COIL is a `coil.exe` of this repository. SCRATCH is an empty folder. TOOLCHAIN is a test toolchain of the stand-in's,
of this test's own: the list that `prepare` notes is written into it. Its crate is that of `kept_bugs.py`, so that the
stand-in knows each call. `place.py` asks the same of the real prover, and of a `prepare` there.
"""

import ast
import hashlib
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


def trial(of: pathlib.Path) -> tuple[int, str]:
    done = subprocess.run(
        [str(coil), "trial", str(crate)], env=environment | {"COIL_TOOLCHAIN": str(of)}, capture_output=True,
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

code, said = trial(toolchain)
check("a trial makes the shared part", code == 0, said[-900:])
(shared,) = [part for part in (toolchain / "proved").iterdir() if (part / "granted").is_file()]
# A shared part with a pack, as a `prepare` leaves it. The zip leaves the pack out.
(shared / "pack/external.pack").write_bytes(b"a pack")

# The list of what the toolchain holds, as `prepare` notes it.
listed = [toolchain / name for name in ("toolchain.txt", "authors.pack")]
for folder in (toolchain / "external", toolchain / "kit", *(shared / part for part in ("store", "checked", "kept", "pack"))):
    listed += folder.rglob("*")
listed = sorted(path for path in listed if path.is_file() and not (path.suffix == ".kept" and path.parent.name == "pack"))
(toolchain / "contents").write_text(
    "".join(f"{hashlib.sha256(path.read_bytes()).hexdigest()} {path.relative_to(toolchain).as_posix()}\n" for path in listed),
    encoding="utf-8", newline="\n",
)
(toolchain / "placed").write_text("0", encoding="utf-8")

unpacked = scratch / "unpacked"
for name in noted(toolchain):
    (unpacked / name).parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(toolchain / name, unpacked / name)
part = unpacked / "proved" / shared.name
check("the zip holds no pack", not (part / "pack").exists(), str(sorted(part.iterdir())))

code, said = trial(unpacked)
check("a run there takes it over, and passes", code == 0 and "new at its place" in said, f"{code} {said[-900:]}")
missing = [name for name in ("store", "checked", "kept", "pack") if not (part / name).is_dir()]
check("each part of the shared folder is there", not missing, f"missing: {missing}")

print(f"{len(failed)} failed")
sys.exit(1 if failed else 0)
