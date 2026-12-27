"""Makes the folder `licenses` of a release from the sources: the terms of the parts that the zip holds.

    py -I release/licenses.py PORT SOURCES FOLDER OUT

PORT, SOURCES and FOLDER are the words of `coil dll`, after it ran: FOLDER holds the tree that Cargo built `antt.dll`
from, which names the crates in it. OUT is the folder to make, and must not exist. Needs the Rust toolchain that
`coil/src/rattle.rt` names, with its documents. If a text is missing, it names each one, writes nothing and exits 1.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from collections.abc import Iterator
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

NOTICE = re.compile(r"notice", re.IGNORECASE)
TERMS = re.compile(r"licen[cs]e|copying|copyright|unlicense|patents", re.IGNORECASE)
#: A source file is no license, also when its name says so.
CODE = frozenset({".rt", ".antt", ".rs", ".py", ".c", ".h", ".sh", ".toml", ".json"})
INCLUDED = re.compile(r"^\s*#\s*include\s*<([^>]+)>", re.MULTILINE)
#: The C and assembly that Rattle links into each Windows program.
LAYER = "rattle/compiler/backend/runtime_windows/asm"
#: The folders of the build tree whose crates a part of `collect` covers: AnTT's, the port's facade, rattle-windows' `libc`.
COVERED = ("antt", "facade", "winlibc")
RUST_NOTICE = "share/doc/rust/COPYRIGHT-library.html"
RULE = b"=" * 100


@dataclass(frozen=True)
class Crate:
    name: str
    version: str
    license: str | None
    license_file: str | None
    from_registry: bool
    folder: Path


@dataclass(frozen=True)
class Sources:
    coil: Path
    port: Path
    ours: Path
    tree: Path
    sysroot: Path
    crates: tuple[Crate, ...]


@dataclass(frozen=True)
class Text:
    #: What the reader is told about where it comes from. No folder of this computer.
    name: str
    path: Path


@dataclass
class Part:
    file: str
    what: str
    terms: list[Text] = field(default_factory=list)
    notices: list[Text] = field(default_factory=list)

    def add(self, name: str, path: Path) -> None:
        texts = self.notices if NOTICE.search(path.name) else self.terms
        texts.append(Text(name, path))


def texts_below(folder: Path) -> Iterator[Path]:
    """The files below `folder` whose names say that they are terms or a notice."""
    for below, folders, files in os.walk(folder):
        folders.sort()
        for name in sorted(files):
            path = Path(below, name)
            if path.suffix.lower() not in CODE and (TERMS.search(name) or NOTICE.search(name)):
                yield path


def third_party(top: Path, skipped: tuple[str, ...]) -> Iterator[Path]:
    """The folders of other projects below `top`: each child of a folder `third_party`."""
    for below, folders, _ in os.walk(top):
        if Path(below) == top:
            folders[:] = [name for name in folders if name not in skipped]
        folders.sort()
        if Path(below).name == "third_party":
            yield from (Path(below, name) for name in folders)
            folders.clear()


def required(part: Part, root: Path, label: str, names: tuple[str, ...], missing: list[str]) -> None:
    for name in names:
        if (root / name).is_file():
            part.add(f"{label}/{name}", root / name)
        else:
            missing.append(f"{label}/{name}: not there, in {root}")


def add_third_party(part: Part, root: Path, top: str, skipped: tuple[str, ...], missing: list[str]) -> None:
    for project in third_party(root / top, skipped):
        where = project.relative_to(root).as_posix()
        found = list(texts_below(project))
        if all(NOTICE.search(path.name) for path in found):
            # A notice of the component can name the file with the terms, such as a `readme`.
            pattern = re.compile(rf"third_party/{re.escape(project.name)}/([\w.-]+)")
            for notice in part.notices:
                for match in pattern.finditer(notice.path.read_text(encoding="utf-8", errors="replace")):
                    named = project / match[1].rstrip(".")
                    if named.is_file() and named not in found:
                        found.append(named)
        if all(NOTICE.search(path.name) for path in found):
            missing.append(f"{where}: no license text")
        for path in found:
            part.add(path.relative_to(root).as_posix(), path)


def crate_part(crate: Crate, tree: Path, missing: list[str]) -> Part | None:
    """The part of a crate of the registry. A crate that lies in the build tree is covered by another part."""
    if not crate.from_registry:
        folder = crate.folder.resolve()
        if folder != tree.resolve() and not any(folder.is_relative_to(tree.resolve() / name) for name in COVERED):
            missing.append(f"crate {crate.name} {crate.version}: it lies in {folder}, which no part of the script covers")
        return None
    declared = crate.license or "no license declared"
    part = Part(f"crates/{crate.name}-{crate.version}.txt", f"{crate.name} {crate.version} ({declared}), in antt.dll")
    found = list(texts_below(crate.folder))
    if crate.license_file and (named := crate.folder / crate.license_file).is_file() and named not in found:
        found.append(named)
    for path in found:
        part.add(f"{crate.name}-{crate.version}/{path.relative_to(crate.folder).as_posix()}", path)
    if not part.terms:
        missing.append(f"crate {crate.name} {crate.version} ({declared}): no license text in {crate.folder}")
    return part


def check_layer(port: Path, ours: Path, missing: list[str]) -> None:
    """No header of the C compiler goes into a program: the layer includes only files of its own folder."""
    sources = [path for pattern in ("*.c", "*.S", "*.h") for path in sorted((port / LAYER).glob(pattern))]
    if not sources:
        missing.append(f"PORT/{LAYER}: no C source of the layer, so what goes into a program is unknown")
    found = [(f"PORT/{LAYER}/{path.name}", path.read_text(encoding="utf-8", errors="replace")) for path in sources]
    for patch in sorted((ours / "patches").glob("*.patch")):
        added, inside = [], False
        for line in patch.read_text(encoding="utf-8", errors="replace").splitlines():
            if line.startswith("+++ "):
                inside = f"{LAYER.removeprefix('rattle/')}/" in line and "/test/" not in line
            elif inside and line.startswith("+"):
                added.append(line[1:])
        found.append((f"SOURCES/patches/{patch.name}", "\n".join(added)))
    for name, text in found:
        for header in INCLUDED.findall(text):
            missing.append(f"{name} includes <{header}>: a header of the C compiler goes into programs, add its terms")


def collect(sources: Sources) -> tuple[list[Part], list[str]]:
    missing: list[str] = []
    coil = Part("coil.txt", "Coil: coil.exe")
    required(coil, sources.coil, "coil", ("LICENSE", "NOTICE"), missing)
    ours = Part("rattle-windows.txt", "the changes to the port in rattle-windows: in rattle.exe and antt.dll")
    required(ours, sources.ours, "rattle-windows", ("LICENSE", "NOTICE"), missing)
    port = Part("port.txt", "the Windows port of Rattle: rattle.exe, kit/windows, the layer in each Windows program")
    required(port, sources.port, "port", ("LICENSE", "NOTICE"), missing)
    rattle = Part("rattle.txt", "Rattle and what it took from others: rattle.exe, the logic, the standard library")
    required(rattle, sources.port, "port", ("rattle/LICENSE", "rattle/NOTICE"), missing)
    add_third_party(rattle, sources.port, "rattle", ("build",), missing)
    antt = Part("antt.txt", "AnTT and what it took from others: antt.dll, the logic's libraries")
    required(antt, sources.port, "port", ("antt/LICENSE", "antt/NOTICE.md"), missing)
    add_third_party(antt, sources.port, "antt", ("mathlib",), missing)
    model = Part("x86-model.txt", "the model of x86-64: the call table")
    notices = tuple(f"x86-model/{name}/NOTICE" for name in ("x86", "x86-user", "x86-run"))
    required(model, sources.port, "port", notices, missing)
    add_third_party(model, sources.port, "x86-model", (), missing)
    rust = Part("rust-std.html", "Rust's standard library, in antt.dll")
    required(rust, sources.sysroot, "Rust", (RUST_NOTICE,), missing)
    crates = [part for crate in sources.crates if (part := crate_part(crate, sources.tree, missing))]
    check_layer(sources.port, sources.ours, missing)
    return [coil, ours, port, rattle, antt, model, rust, *crates], missing


def joined(texts: list[Text]) -> bytes:
    """One file of the texts. A text that several places have stands once, under all their names."""
    names: dict[bytes, list[str]] = {}
    for text in texts:
        content = text.path.read_bytes().replace(b"\r\n", b"\n").rstrip() + b"\n"
        names.setdefault(content, []).append(text.name)
    return b"".join(
        b"\n".join([RULE, *(name.encode() for name in found), RULE, b"", content, b""])
        for content, found in names.items()
    )


def write(parts: list[Part], out: Path) -> None:
    """Writes beside `out` and moves it there when it is whole."""
    partial = out.with_name(out.name + ".partial")
    shutil.rmtree(partial, ignore_errors=True)
    (partial / "crates").mkdir(parents=True)
    for part in parts:
        if part.file.endswith(".html"):
            shutil.copyfile(part.terms[0].path, partial / part.file)
        else:
            (partial / part.file).write_bytes(joined(part.terms))
    (partial / "NOTICE").write_bytes(joined([notice for part in parts for notice in part.notices]))
    width = max(len(part.file) for part in parts)
    lines = [
        "The terms of the parts of this release. NOTICE has the notices of all of them.",
        "",
        *(f"{part.file:<{width}}  {part.what}" for part in parts),
        "",
        "No library and no header of GCC or mingw-w64 is in a program that Rattle makes: the layer that it links",
        "into each Windows program is compiled from the port's own C and assembly.",
        "",
        "Microsoft's C runtime is linked into antt.dll. For its terms see",
        "https://visualstudio.microsoft.com/license-terms/",
    ]
    (partial / "README.txt").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    partial.rename(out)


def make(sources: Sources, out: Path) -> int:
    parts, missing = collect(sources)
    if missing:
        print(f"{len(missing)} missing, nothing written:")
        print("\n".join(f"  {line}" for line in missing))
        return 1
    write(parts, out)
    files = [path for path in out.rglob("*") if path.is_file()]
    print(f"written: {out}, {len(files)} files, {sum(path.stat().st_size for path in files) / 1e6:.1f} MB")
    return 0


def linked(metadata: dict[str, Any]) -> tuple[Crate, ...]:
    """The crates whose code is in the built library: not those of build scripts, tests or macros."""
    packages = {package["id"]: package for package in metadata["packages"]}
    nodes = {node["id"]: node for node in metadata["resolve"]["nodes"]}
    seen: set[str] = set()
    waiting = [metadata["resolve"]["root"]]
    while waiting:
        current = waiting.pop()
        if current in seen:
            continue
        seen.add(current)
        for dependency in nodes[current]["deps"]:
            is_normal = any(kind["kind"] is None for kind in dependency["dep_kinds"])
            targets = packages[dependency["pkg"]]["targets"]
            if is_normal and not any("proc-macro" in target["kind"] for target in targets):
                waiting.append(dependency["pkg"])
    found = sorted((packages[name] for name in seen), key=lambda package: (package["name"], package["version"]))
    return tuple(
        Crate(
            package["name"],
            package["version"],
            package["license"],
            package["license_file"],
            package["source"] is not None,
            Path(package["manifest_path"]).parent,
        )
        for package in found
    )


def output(words: list[str]) -> str:
    done = subprocess.run(words, capture_output=True, encoding="utf-8", errors="replace")
    if done.returncode:
        last = "\n".join(done.stderr.strip().splitlines()[-5:])
        raise SystemExit(f"`{' '.join(words)}` failed:\n{last}")
    return done.stdout


def toolchain(coil: Path) -> str:
    """The Rust toolchain that `coil dll` builds with."""
    source = coil / "coil/src/rattle.rt"
    found = re.search(r'const CARGO_TOOLCHAIN: &str = "(\+[^"]+)";', source.read_text(encoding="utf-8"))
    if not found:
        raise SystemExit(f"{source} names no CARGO_TOOLCHAIN")
    return found[1]


def main(words: list[str]) -> int:
    if len(words) != 4:
        print("usage: py -I release/licenses.py PORT SOURCES FOLDER OUT")
        return 2
    port, ours, folder, out = (Path(word).resolve() for word in words)
    coil = Path(__file__).resolve().parent.parent
    tree = folder / "dll-tree"
    if out.exists():
        raise SystemExit(f"{out} is there already: name a new folder, or move this one away")
    if not (port / "rattle").is_dir():
        raise SystemExit(f"{port} is no checkout of the port: it has no folder rattle")
    if not (tree / "Cargo.lock").is_file():
        raise SystemExit(f"{folder} has no dll-tree: run `coil dll {port} {ours} {folder}` first")
    rust = toolchain(coil)
    cargo = ["cargo", rust, "metadata", "--offline", "--locked", "--format-version", "1"]
    cargo += ["--filter-platform", "x86_64-pc-windows-msvc", "--manifest-path", str(tree / "Cargo.toml")]
    crates = linked(json.loads(output(cargo)))
    sysroot = Path(output(["rustc", rust, "--print", "sysroot"]).strip())
    return make(Sources(coil, port, ours, tree, sysroot, crates), out)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
