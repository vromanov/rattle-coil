"""Makes the folder `licenses` of a release from the sources: the terms of the parts that the zip holds.

    py -I release/licenses.py FORK OUT

FORK is the checkout of rattle-windows that `coil dll` built the release's `antt.dll` from. Its `Cargo.lock` of the DLL
names the Rust crates in it, and Cargo's registry has their texts, so nothing is built. OUT is the folder to make, and
must not exist. Needs the Rust toolchain that `coil/src/rattle.rt` names, with its documents. If a text is missing, it
names each one, writes nothing and exits 1.

OUT lists its files in `contents`. `absent` reads that list, and `release/archive.py` asks it.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import tomllib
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
#: The folder of the fork with the manifest of `antt.dll`. `coil dll` copies it, and `antt` beside it, into one tree.
FORK_DLL = "rattle/bootstrap/image/windows"
#: Folders of AnTT and the DLL that no build of the DLL reads.
UNREAD = frozenset({"target", "third_party", "fixtures", "mathlib", "bench"})
#: A table of dependencies for a target that no build has.
NEVER = "cfg(any())"
#: The files that every folder of licenses has, and the one that lists all of them.
ALWAYS = ("LICENSE", "NOTICE", "README.txt")
LISTING = "contents"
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
    fork: Path
    sysroot: Path
    registry: tuple[Path, ...]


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


def crate_part(crate: Crate, missing: list[str]) -> Part:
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


def manifest(folder: Path) -> dict[str, Any]:
    return tomllib.loads((folder / "Cargo.toml").read_text(encoding="utf-8"))


def own_crates(fork: Path) -> dict[str, Path]:
    """The folders of the fork's crates by their names. Where two have one name, the DLL's own folder wins."""
    found: dict[str, Path] = {}
    for top in (fork / "antt", fork / FORK_DLL):
        for below, folders, files in os.walk(top):
            folders[:] = sorted(name for name in folders if name not in UNREAD)
            if "Cargo.toml" in files and (name := manifest(Path(below)).get("package", {}).get("name")):
                found[name] = Path(below)
    return found


def needed(crate: dict[str, Any], shared: dict[str, Any]) -> set[str]:
    """The packages that the crate's code can use: not those of its build script or its tests. `shared` is the table
    of dependencies that AnTT's workspace gives its crates. A table for one target is taken whether that target is
    built or not: a text too many is harmless, a missing one isn't."""
    tables = [crate.get("dependencies", {})]
    tables += [table.get("dependencies", {}) for target, table in crate.get("target", {}).items() if target != NEVER]
    names = set()
    for table in tables:
        for name, spec in table.items():
            if isinstance(spec, dict) and spec.get("workspace"):
                spec = shared.get(name, {})
            names.add(spec.get("package", name) if isinstance(spec, dict) else name)
    return names


def linked(fork: Path, registry: tuple[Path, ...], missing: list[str]) -> tuple[Crate, ...]:
    """The crates whose code is in `antt.dll`, by its `Cargo.lock`: macros and what only they use are not."""
    lock = tomllib.loads((fork / FORK_DLL / "Cargo.lock").read_text(encoding="utf-8"))["package"]
    shared = manifest(fork / "antt").get("workspace", {}).get("dependencies", {})
    own = own_crates(fork)

    def entry(reference: str) -> dict[str, Any]:
        name, *version = reference.split()[:2]
        return next(one for one in lock if one["name"] == name and (not version or one["version"] == version[0]))

    found: dict[tuple[str, str], Crate] = {}
    waiting = [entry(manifest(fork / FORK_DLL)["package"]["name"])]
    while waiting:
        package = waiting.pop()
        name, version = package["name"], package["version"]
        if (name, version) in found:
            continue
        from_registry = "source" in package
        if from_registry:
            folders = (root / f"{name}-{version}" for root in registry)
            folder = next((one for one in folders if (one / "Cargo.toml").is_file()), None)
        else:
            folder = own.get(name)
        if folder is None:
            where = "Cargo's registry, `cargo fetch` gets it" if from_registry else "the fork"
            missing.append(f"crate {name} {version}: it is not in {where}")
            continue
        crate = manifest(folder)
        if crate.get("lib", {}).get("proc-macro") or crate.get("lib", {}).get("proc_macro"):
            continue
        about = crate["package"]
        license, license_file = (about.get(key) if from_registry else None for key in ("license", "license-file"))
        found[name, version] = Crate(name, version, license, license_file, from_registry, folder)
        wanted = needed(crate, shared)
        waiting += [entry(one) for one in package.get("dependencies", []) if one.split()[0] in wanted]
    return tuple(found[key] for key in sorted(found))


def check_layer(fork: Path, missing: list[str]) -> None:
    """No header of the C compiler goes into a program: the layer includes only files of its own folder."""
    sources = [path for pattern in ("*.c", "*.S", "*.h") for path in sorted((fork / LAYER).glob(pattern))]
    if not sources:
        missing.append(f"FORK/{LAYER}: no C source of the layer, so what goes into a program is unknown")
    for path in sources:
        for header in INCLUDED.findall(path.read_text(encoding="utf-8", errors="replace")):
            missing.append(
                f"FORK/{LAYER}/{path.name} includes <{header}>: a header of the C compiler goes into programs, "
                "add its terms"
            )


def collect(sources: Sources) -> tuple[list[Part], list[str]]:
    missing: list[str] = []
    coil = Part("LICENSE", "the Apache License 2.0, under which Coil and coil.exe are")
    required(coil, sources.coil, "coil", ("LICENSE", "NOTICE"), missing)
    port = Part("rattle-windows.txt", "the Windows port of Rattle: rattle.exe, kit/windows, the layer in each program")
    required(port, sources.fork, "rattle-windows", ("LICENSE", "NOTICE"), missing)
    rattle = Part("rattle.txt", "Rattle and what it took from others: rattle.exe, the logic, the standard library")
    required(rattle, sources.fork, "rattle-windows", ("rattle/LICENSE", "rattle/NOTICE"), missing)
    add_third_party(rattle, sources.fork, "rattle", ("build",), missing)
    antt = Part("antt.txt", "AnTT and what it took from others: antt.dll, the logic's libraries")
    required(antt, sources.fork, "rattle-windows", ("antt/LICENSE", "antt/NOTICE.md"), missing)
    add_third_party(antt, sources.fork, "antt", ("mathlib",), missing)
    model = Part("x86-model.txt", "the model of x86-64: the call table")
    notices = tuple(f"x86-model/{name}/NOTICE" for name in ("x86", "x86-user", "x86-run"))
    required(model, sources.fork, "rattle-windows", notices, missing)
    add_third_party(model, sources.fork, "x86-model", (), missing)
    rust = Part("rust-std.html", "Rust's standard library, in antt.dll")
    required(rust, sources.sysroot, "Rust", (RUST_NOTICE,), missing)
    crates = linked(sources.fork, sources.registry, missing)
    outside = [crate_part(crate, missing) for crate in crates if crate.from_registry]
    check_layer(sources.fork, missing)
    return [coil, port, rattle, antt, model, rust, *outside], missing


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
    names = sorted(path.relative_to(partial).as_posix() for path in partial.rglob("*") if path.is_file())
    (partial / LISTING).write_text("".join(f"{name}\n" for name in names), encoding="utf-8", newline="\n")
    partial.rename(out)


def absent(folder: Path) -> list[str]:
    """The files that a folder of licenses has to have and doesn't, or has empty: those that `write` listed in it."""
    listing = folder / LISTING
    if not listing.is_file():
        return [LISTING]
    names = dict.fromkeys((*ALWAYS, *listing.read_text(encoding="utf-8").split()))
    return [name for name in names if not (folder / name).is_file() or not (folder / name).stat().st_size]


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
    if len(words) != 2:
        print("usage: py -I release/licenses.py FORK OUT")
        return 2
    fork, out = (Path(word).resolve() for word in words)
    coil = Path(__file__).resolve().parent.parent
    if out.exists():
        raise SystemExit(f"{out} is there already: name a new folder, or move this one away")
    if not (fork / FORK_DLL / "Cargo.lock").is_file():
        raise SystemExit(f"{fork} is no checkout of rattle-windows: it has no {FORK_DLL}/Cargo.lock")
    home = Path(os.environ.get("CARGO_HOME") or Path.home() / ".cargo")
    registry = tuple(sorted((home / "registry" / "src").glob("*")))
    sysroot = Path(output(["rustc", toolchain(coil), "--print", "sysroot"]).strip())
    return make(Sources(coil, fork, sysroot, registry), out)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
