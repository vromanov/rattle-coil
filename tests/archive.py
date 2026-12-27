"""The zip of a release holds what the toolchain's list names, and no more.

    py -I tests/archive.py SCRATCH

SCRATCH doesn't exist yet. The toolchain is a made one of a few bytes, so it takes a second.
"""

import hashlib
import pathlib
import subprocess
import sys
import zipfile

scratch = pathlib.Path(sys.argv[1]).resolve()
script = pathlib.Path(__file__).resolve().parents[1] / "release/archive.py"
failed = []


def check(name: str, holds: bool, detail: str = "") -> None:
    print(f"{'ok  ' if holds else 'FAIL'} {name}{'' if holds else ': ' + detail}", flush=True)
    if not holds:
        failed.append(name)


def make(*names: str, of: pathlib.Path) -> None:
    for name in names:
        (of / name).parent.mkdir(parents=True, exist_ok=True)
        (of / name).write_text(name, encoding="utf-8")


toolchain, licenses = scratch / "toolchain", scratch / "licenses"
listed = ["external/a", "toolchain.txt", "proved/k/store/proof", "proved/k/pack/external.pack"]
make(*listed, "proved/k/granted", "placed", "proved/k/lock", "proved/k/used", "digests", "states/s/lock", of=toolchain)
(toolchain / "contents").write_text("".join(f"0 {name}\n" for name in listed), encoding="utf-8")
made = ["LICENSE", "NOTICE", "README.txt", "crates/itoa-1.0.18.txt"]
make(*made, of=licenses)
(licenses / "contents").write_text("".join(f"{name}\n" for name in made), encoding="utf-8")
# The version that the repository names, and a program that carries it as `coil.exe` does.
version = subprocess.run(
    [sys.executable, "-I", str(script), "--version"], capture_output=True, text=True, check=True
).stdout.strip()
(scratch / "coil.exe").write_text(f"coil version {version};", encoding="utf-8")


def release(out: str) -> subprocess.CompletedProcess[str]:
    words = [scratch / "coil.exe", toolchain, licenses, scratch / out]
    return subprocess.run([sys.executable, "-I", str(script), *map(str, words)], capture_output=True, text=True)


done = release("out")
check("it makes the zip", done.returncode == 0, done.stdout + done.stderr)
archive = scratch / f"out/coil-{version}-windows-x64.zip"
with zipfile.ZipFile(archive) as zipped:
    held = sorted(zipped.namelist())
wanted = sorted([
    "coil.exe", "docs/dev-drive.md", "docs/dev-drive.ps1", *(f"licenses/{name}" for name in [*made, "contents"]),
    "toolchain/contents", "toolchain/placed",
    "toolchain/external/a", "toolchain/toolchain.txt", "toolchain/proved/k/store/proof", "toolchain/proved/k/granted",
])
check("with what is listed, the marks, the licenses and the Dev Drive page: no pack, lock, use or state", held == wanted, str(held))
digest = hashlib.sha256(archive.read_bytes()).hexdigest()
check("and its sum", (scratch / "out/SHA256SUMS").read_text() == f"{digest}  {archive.name}\n", "another sum")
# A program of another version, also one that only begins alike.
(scratch / "coil.exe").write_text(f"coil version {version}.1;", encoding="utf-8")
done = release("other")
check("no zip of a program of another version", done.returncode == 1 and version in done.stderr and not (scratch / "other").exists(), done.stderr)
(scratch / "coil.exe").write_text(f"coil version {version};", encoding="utf-8")
(toolchain / "proved/k/store/proof").unlink()
done = release("again")
check("a listed file that isn't there is named, and no zip is made", done.returncode == 1 and "proof" in done.stderr
      and not (scratch / "again").exists(), f"{done.returncode} {done.stderr}")

print(f"{len(failed)} failed")
sys.exit(1 if failed else 0)
