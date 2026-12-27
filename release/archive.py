"""Makes the zip of a release and its `SHA256SUMS`.

    py -I release/archive.py COIL_EXE TOOLCHAIN LICENSES OUT
    py -I release/archive.py --version

The version is that of `coil/src/version.rt`, which `--version` prints. COIL_EXE has to carry the same one, so the zip's
name can't differ from what the program says.

TOOLCHAIN is a folder that `coil prepare` of this COIL_EXE proved: its list `contents` says what goes in. LICENSES is
what `release/licenses.py` made, and that script says which of its files have to be there. OUT gets `coil-VERSION-windows-x64.zip` and `SHA256SUMS`. The pack stays out: it is a
third of the zip, and a trial reads from disk without it.
"""

from __future__ import annotations

import hashlib
import re
import sys
import zipfile
from collections.abc import Iterator
from pathlib import Path

# `-I` leaves the script's folder off the path.
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import licenses as texts  # noqa: E402

CONTENTS = "contents"
PLACED = "placed"
GRANTED = "granted"
VERSION = Path(__file__).resolve().parent.parent / "coil/src/version.rt"


def version() -> str:
    """The version that `coil/src/version.rt` names."""
    found = re.search(r'"coil version ([^";]+);"', VERSION.read_text(encoding="utf-8"))
    if not found:
        raise SystemExit(f"{VERSION} names no version")
    return found[1]


def noted(toolchain: Path) -> Iterator[str]:
    """Each file of the toolchain that the zip holds, by its name below it."""
    listed = (toolchain / CONTENTS).read_text(encoding="utf-8").splitlines()
    names = [line.split(" ", 1)[1] for line in listed]
    yield from (name for name in names if "/pack/" not in name)
    # Without its mark a shared part would be made anew, and what is in it deleted.
    yield from sorted({f"proved/{name.split('/')[1]}/{GRANTED}" for name in names if name.startswith("proved/")})
    yield CONTENTS
    # It holds this computer's number of `toolchain.txt`, so the user's `coil` finds itself at a new place.
    yield PLACED


def entries(coil: Path, toolchain: Path, licenses: Path) -> Iterator[tuple[Path, str]]:
    yield coil, "coil.exe"
    # The note of a drive with large clusters names this page.
    docs = Path(__file__).resolve().parent.parent / "docs"
    yield from ((docs / name, f"docs/{name}") for name in ("dev-drive.md", "dev-drive.ps1"))
    yield from ((toolchain / name, f"toolchain/{name}") for name in noted(toolchain))
    yield from (
        (file, f"licenses/{file.relative_to(licenses).as_posix()}")
        for file in sorted(licenses.rglob("*"))
        if file.is_file()
    )


def main(coil: Path, toolchain: Path, licenses: Path, out: Path) -> int:
    wanted = list(entries(coil, toolchain, licenses))
    missing = [str(file) for file, _ in wanted if not file.is_file()]
    missing += [f"{licenses / name}: not there, or empty. release/licenses.py makes it" for name in texts.absent(licenses)]
    named = version()
    if not missing and f"coil version {named};".encode() not in coil.read_bytes():
        missing.append(f"{coil}: it isn't {named}, which {VERSION} names. Build it from these sources")
    if missing:
        print("\n".join(missing), file=sys.stderr)
        return 1
    out.mkdir(parents=True, exist_ok=True)
    archive = out / f"coil-{named}-windows-x64.zip"
    with zipfile.ZipFile(archive, "x", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zipped:
        for file, name in wanted:
            zipped.write(file, name)
    with archive.open("rb") as made:
        digest = hashlib.file_digest(made, "sha256").hexdigest()
    (out / "SHA256SUMS").write_text(f"{digest}  {archive.name}\n", encoding="utf-8", newline="\n")
    print(f"{archive}: {len(wanted)} files, {archive.stat().st_size / 1e6:.0f} MB")
    return 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--version"]:
        print(version())
        sys.exit(0)
    sys.exit(main(*(Path(word).resolve() for word in sys.argv[1:])))
