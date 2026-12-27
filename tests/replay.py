"""Makes a test toolchain in which the stand-in of `tests/replay` is in the place of `rattle.exe`.

    coil exe tests/replay out/replay.exe
    py -I tests/replay.py make out/replay.exe TOOLCHAIN NEW             # replays tests/replay/records
    py -I tests/replay.py make out/replay.exe TOOLCHAIN NEW --record    # runs the real rattle.exe and writes down
    py -I tests/replay.py keep NEW                                      # its records go into tests/replay/records

TOOLCHAIN gives the logic and the libraries, by second names, and with `--record` the real compiler. NEW doesn't exist
yet, on the drive of TOOLCHAIN. Its shared part starts empty, so a recording proves the standard library once.

Without `--record` NEW is small: the stand-in reads nothing of the logic or the libraries, and `coil` lists, links and
digests whatever is there. It gets one file of each folder of the logic and two of each folder of a library. A recording has them all.
What thousands of files, long lists and long paths can break shows only in a test with a real toolchain: `pool.py`.
"""

import os
import pathlib
import re
import shutil
import subprocess
import sys

RECORDS = pathlib.Path(__file__).resolve().parent / "replay" / "records"
# What `coil` says of the toolchain that is made here, wherever it says which one it is.
NAME = "a stand-in for tests, which proves nothing"
# What an AppContainer gets through: all packages, and all restricted ones.
CONTAINERS = ("*S-1-15-2-1", "*S-1-15-2-2")


def grant(path: pathlib.Path, rights: str) -> None:
    for container in CONTAINERS:
        inherit = "(OI)(CI)" if path.is_dir() else ""
        subprocess.run(["icacls", str(path), "/grant", f"{container}:{inherit}{rights}"], check=True, capture_output=True)


def few(toolchain: pathlib.Path) -> set[pathlib.Path]:
    """The files of a small test toolchain: of each folder of the logic one, and of each library its rule and two files
    of each of its folders, so that a call that drops one of several shows."""
    lines = (toolchain / "toolchain.txt").read_text(encoding="utf-8").split(chr(10))
    roots = {line.split("=", 1)[1] for line in lines if line.startswith(("logic ", "linux "))}
    kept = {sorted((toolchain / root).rglob("*.antt"))[0] for root in roots}
    libraries = toolchain / "external/rattle+/library"
    kept.update(libraries.rglob("BUILD.bazel"))
    for folder in libraries.rglob("*"):
        if folder.is_dir() and folder.name in ("src", "specs", "proofs"):
            files = sorted((path for path in folder.iterdir() if path.is_file()),
                           key=lambda path: (path.name not in ("lib.rt", "Lib.antt"), path.name))
            kept.update(files[:2])
    return kept


def make(program: pathlib.Path, toolchain: pathlib.Path, new: pathlib.Path, is_recording: bool) -> None:
    new.mkdir(parents=True)
    named = (toolchain / "toolchain.txt").read_text(encoding="utf-8").rstrip()
    with (new / "toolchain.txt").open("w", encoding="utf-8", newline="") as out:
        print(named, f"name {NAME}", sep=chr(10), file=out)
    compiler = pathlib.Path("external/rattle+")
    if is_recording:
        shutil.copytree(
            toolchain / "external", new / "external", copy_function=os.link,
            ignore=lambda folder, names: {"rattle.exe", "antt.dll"} & set(names),
        )
    else:
        # Copies, not second names: a file with two names has one set of rights, so a grant on a test's folder would
        # change the rights of the given toolchain's file, and with another container take them away.
        for file in few(toolchain):
            (new / file.relative_to(toolchain)).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(file, new / file.relative_to(toolchain))
    shutil.copy(program, new / compiler / "rattle.exe")
    records = new / "replay"
    records.mkdir()
    if is_recording:
        shutil.copy(toolchain / compiler / "antt.dll", new / compiler / "antt.dll")
        real = new / compiler / "rattle-real.exe"
        shutil.copy(toolchain / compiler / "rattle.exe", real)
        (records / "real").write_text(str(real), encoding="utf-8")
        grant(records, "M")
        grant(real, "RX")
    else:
        (new / compiler / "antt.dll").write_bytes(b"stand-in\n")
        for record in RECORDS.glob("*"):
            shutil.copy(record, records / record.name)
        grant(records, "RX")


def shortened(record: bytes) -> bytes:
    """The record with the first few of the checked modules of the logic that it writes: it has two for each of
    thousands, and a small test toolchain has a few dozen."""
    modules = [line for line in record.split(b"\n") if line.startswith(b"out external/rattle+/bazel/checked")
               and line.split(b" ")[1].endswith((b".oantt", b".rests"))]
    for line in modules[4:]:
        record = record.replace(line + b"\n", b"", 1)
    return record


def keep(new: pathlib.Path) -> None:
    RECORDS.mkdir(exist_ok=True)
    records = [*(new / "replay").glob("*.call"), *(new / "replay").glob("*.keep")]
    # A record is for every computer: one that names a drive is told and not kept.
    drive = re.compile(rb"(?<![A-Za-z])[A-Za-z]:[\\/]")
    named = [record.name for record in records if drive.search(record.read_bytes())]
    for record in records:
        if record.name not in named:
            (RECORDS / record.name).write_bytes(shortened(record.read_bytes()))
    size = sum(record.stat().st_size for record in RECORDS.glob("*"))
    print(f"{len(records) - len(named)} records taken, {len(named)} name a drive: {named[:5]}; all hold {size} bytes")


match sys.argv[1:]:
    case ["make", program, toolchain, new, *flags] if flags in ([], ["--record"]):
        make(*(pathlib.Path(word).resolve() for word in (program, toolchain, new)), bool(flags))
    case ["keep", new]:
        keep(pathlib.Path(new).resolve())
    case _:
        sys.exit(__doc__)
