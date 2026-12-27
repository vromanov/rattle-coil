"""`release/licenses.py` names each text that is missing and writes nothing then, and `release/archive.py` takes only a
whole folder of its texts. On a made fork, registry and toolchain.

    py -I tests/licenses.py SCRATCH

SCRATCH is a folder for its files. Takes seconds, and needs no Rust and no `coil`.
"""

import contextlib
import importlib.util
import io
import pathlib
import re
import shutil
import subprocess
import sys
import zipfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from aside import discard  # noqa: E402

sys.dont_write_bytecode = True
release = pathlib.Path(__file__).resolve().parent.parent / "release"
spec = importlib.util.spec_from_file_location("release_licenses", release / "licenses.py")
licenses = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = licenses
spec.loader.exec_module(licenses)

root = pathlib.Path(sys.argv[1]).resolve() / "licenses-test"
failed = []
DLL = f"fork/{licenses.FORK_DLL}"


def check(name: str, holds: bool, detail: str = "") -> None:
    print(f"{'ok  ' if holds else 'FAIL'} {name}{'' if holds else ': ' + detail}", flush=True)
    if not holds:
        failed.append(name)


REQUIRED = [
    "coil/LICENSE",
    "coil/NOTICE",
    "fork/LICENSE",
    "fork/NOTICE",
    "fork/rattle/LICENSE",
    "fork/rattle/NOTICE",
    "fork/antt/LICENSE",
    "fork/antt/NOTICE.md",
    "fork/x86-model/x86/NOTICE",
    "fork/x86-model/x86-user/NOTICE",
    "fork/x86-model/x86-run/NOTICE",
    "sysroot/share/doc/rust/COPYRIGHT-library.html",
]
# Each the only terms of a third-party folder.
THIRD_PARTY = [
    "fork/rattle/library/std/src/third_party/digits/LICENSE-MIT",
    "fork/antt/third_party/agda/COPYING",
    "fork/x86-model/third_party/cephes/readme",
]
# The crates of the registry that the made `Cargo.lock` links.
LINKED = ("below", "itoa")


def put(name: str, text: str) -> None:
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def crate(folder: str, name: str, more: str = "", license: str = 'license = "MIT"') -> None:
    put(f"{folder}/Cargo.toml", f'[package]\nname = "{name}"\nversion = "1.0.0"\n{license}\n{more}')
    if folder.startswith("registry"):
        put(f"{folder}/LICENSE-MIT", f"the text of crate {name}\n")


def locked(name: str, uses: tuple[str, ...] = (), registry: bool = True) -> str:
    source = 'source = "registry+x"\n' if registry else ""
    return f'[[package]]\nname = "{name}"\nversion = "1.0.0"\n{source}dependencies = {list(uses)}\n'


def made() -> None:
    discard(root)
    for name in [*REQUIRED, *THIRD_PARTY]:
        put(name, f"the text of {name}\n")
    put("fork/x86-model/x86/NOTICE", "Terms are in ../third_party/cephes/readme. More.\n")
    put(f"fork/{licenses.LAYER}/emu.c", '#include "iat.h"\n')
    put("fork/antt/mathlib/third_party/unused/table.txt", "not shipped\n")
    put("fork/antt/Cargo.toml", '[workspace]\n[workspace.dependencies]\nitoa = "1"\n')
    # The DLL uses `core` of AnTT, a macro, a build script's crate and a test's crate.
    crate(DLL, "dll", '[dependencies]\ncore = { path = "core" }\nmacro = "1"\n[build-dependencies]\nbuilder = "1"\n'
          '[dev-dependencies]\ntester = "1"\n[target."cfg(any())".dependencies]\nnever = "1"\n')
    crate("fork/antt/crates/core", "core", "[dependencies]\nitoa.workspace = true\n")
    crate("registry/itoa-1.0.0", "itoa", '[dependencies]\nbelow = "1"\n')
    crate("registry/below-1.0.0", "below")
    crate("registry/macro-1.0.0", "macro", '[lib]\nproc-macro = true\n[dependencies]\nof-macro = "1"\n')
    for name in ("of-macro", "builder", "tester", "never"):
        crate(f"registry/{name}-1.0.0", name)
    packages = [
        locked("dll", ("builder", "core", "macro", "never", "tester"), registry=False),
        locked("core", ("itoa",), registry=False),
        locked("itoa", ("below",)),
        locked("macro", ("of-macro",)),
        *(locked(name) for name in ("below", "of-macro", "builder", "tester", "never")),
    ]
    put(f"{DLL}/Cargo.lock", "version = 4\n" + "".join(packages))


def run() -> tuple[int, str, pathlib.Path]:
    out = root / "out"
    discard(out)
    sources = licenses.Sources(root / "coil", root / "fork", root / "sysroot", (root / "registry",))
    said = io.StringIO()
    with contextlib.redirect_stdout(said):
        status = licenses.make(sources, out)
    return status, said.getvalue(), out


def refused(what: str, word: str) -> None:
    status, said, out = run()
    check(what, status == 1 and word in said and not out.exists(), f"status {status}, said {said!r}")


made()
status, said, out = run()
check("complete sources are taken", status == 0, said)
if status == 0:
    held = {p.relative_to(out).as_posix(): p.read_text(encoding="utf-8") for p in out.rglob("*") if p.is_file()}
    crates = sorted(name for name in held if name.startswith("crates/"))
    check("the linked crates of the registry, and no other", crates == [f"crates/{n}-1.0.0.txt" for n in LINKED], str(crates))
    check("each has its name, version, license and text", all(
        f"{n} 1.0.0 (MIT), in antt.dll" in held["README.txt"] and f"the text of crate {n}" in held[f"crates/{n}-1.0.0.txt"]
        for n in LINKED))
    check("each third-party text is in", all(any(f"the text of {n}" in one for one in held.values()) for n in THIRD_PARTY))
    notices = [name for name in REQUIRED if name.endswith("NOTICE") and "x86/" not in name]
    check("notices are in NOTICE", all(f"the text of {name}" in held["NOTICE"] for name in notices))
    check("LICENSE is Coil's", "the text of coil/LICENSE" in held["LICENSE"])
    check("Microsoft's runtime is named", "Microsoft's C runtime is linked into antt.dll" in held["README.txt"])
    check("what isn't shipped isn't in", not any("not shipped" in one for one in held.values()))
    check("no folder of this computer is named", not any(str(root) in one or root.as_posix() in one for one in held.values()))
    check("contents lists every other file", held["contents"].split() == sorted(set(held) - {"contents"}))
    # The zip of a program such as diskmap takes some of these texts, by names in the workflow that makes it.
    workflow = (release.parent / ".github/workflows/release-program.yml").read_text(encoding="utf-8")
    taken = re.search(r"foreach \(\$text in ([^)]+)\)", workflow)
    names = re.findall(r"'([^']+)'", taken[1]) if taken else []
    check("a program's zip takes texts that are there", bool(names) and set(names) <= set(held), str(names))

for name in [*REQUIRED, *THIRD_PARTY]:
    made()
    (root / name).unlink()
    # The line names the file, or the third-party folder that now has no terms.
    refused(f"without {name}", name.split("/", 1)[1] if name in REQUIRED else pathlib.PurePosixPath(name).parent.name)

made()
(root / "registry/itoa-1.0.0/LICENSE-MIT").unlink()
refused("a crate without a text", "crate itoa 1.0.0 (MIT): no license text")
crate("registry/itoa-1.0.0", "itoa", license="")
(root / "registry/itoa-1.0.0/LICENSE-MIT").unlink()
refused("a crate with neither text nor license", "crate itoa 1.0.0 (no license declared)")
made()
shutil.rmtree(root / "registry/below-1.0.0")
refused("a crate that the registry lacks", "crate below 1.0.0: it is not in Cargo's registry")
made()
put(f"fork/{licenses.LAYER}/emu.c", "#include <stdint.h>\n")
refused("a header of the C compiler in the layer", "<stdint.h>")

# Both scripts in turn, as a release runs them.
made()
status, said, out = run()
toolchain = root / "toolchain"
listed = ["external/a", "toolchain.txt", "proved/k/store/proof"]
for name in [*listed, "proved/k/granted", "placed"]:
    put(f"toolchain/{name}", name)
put("toolchain/contents", "".join(f"0 {name}\n" for name in listed))
version = subprocess.run(
    [sys.executable, "-I", str(release / "archive.py"), "--version"], capture_output=True, text=True, check=True
).stdout.strip()
put("coil.exe", f"coil version {version};")


def archive(to: str) -> subprocess.CompletedProcess[str]:
    words = [root / "coil.exe", toolchain, out, root / to]
    script = [sys.executable, "-I", str(release / "archive.py")]
    return subprocess.run([*script, *map(str, words)], capture_output=True, text=True)


done = archive("dist")
check("the zip takes the made folder", done.returncode == 0, done.stdout + done.stderr)
if done.returncode == 0:
    with zipfile.ZipFile(root / f"dist/coil-{version}-windows-x64.zip") as zipped:
        names = zipped.namelist()
    wanted = ["licenses/LICENSE", "licenses/NOTICE", "licenses/crates/itoa-1.0.0.txt"]
    check("and holds LICENSE, NOTICE and the crates", all(name in names for name in wanted), str(names))
for name in ("LICENSE", "NOTICE", "rattle.txt", "crates/itoa-1.0.0.txt", "contents"):
    kept = (out / name).read_bytes()
    (out / name).unlink()
    done = archive("no")
    check(f"no zip without {name}", done.returncode == 1 and name in done.stderr.replace("\\", "/") and not (root / "no").exists(), done.stderr)
    (out / name).write_bytes(kept)

discard(root)
print(f"{len(failed)} failed" if failed else "all passed")
sys.exit(1 if failed else 0)
