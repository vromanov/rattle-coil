"""`release/licenses.py` names each text that is missing, and writes nothing then. On made sources.

    py -I tests/licenses.py SCRATCH

SCRATCH is a folder for its files. Takes a second, and needs no Rust and no `coil`.
"""

import contextlib
import importlib.util
import io
import pathlib
import shutil
import sys

sys.dont_write_bytecode = True
script = pathlib.Path(__file__).resolve().parent.parent / "release" / "licenses.py"
spec = importlib.util.spec_from_file_location("release_licenses", script)
licenses = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = licenses
spec.loader.exec_module(licenses)

root = pathlib.Path(sys.argv[1]).resolve() / "licenses-test"
failed = []


def check(name: str, holds: bool, detail: str = "") -> None:
    print(f"{'ok  ' if holds else 'FAIL'} {name}{'' if holds else ': ' + detail}", flush=True)
    if not holds:
        failed.append(name)


REQUIRED = [
    "coil/LICENSE",
    "coil/NOTICE",
    "ours/LICENSE",
    "ours/NOTICE",
    "port/LICENSE",
    "port/NOTICE",
    "port/rattle/LICENSE",
    "port/rattle/NOTICE",
    "port/antt/LICENSE",
    "port/antt/NOTICE.md",
    "port/x86-model/x86/NOTICE",
    "port/x86-model/x86-user/NOTICE",
    "port/x86-model/x86-run/NOTICE",
    "sysroot/share/doc/rust/COPYRIGHT-library.html",
]
# Each the only terms of a third-party folder.
THIRD_PARTY = [
    "port/rattle/library/std/src/third_party/digits/LICENSE-MIT",
    "port/antt/third_party/agda/COPYING",
    "port/x86-model/third_party/cephes/readme",
]
CRATE = "registry/itoa-1.0.18/LICENSE-MIT"


def made() -> None:
    shutil.rmtree(root, ignore_errors=True)
    for name in [*REQUIRED, *THIRD_PARTY, CRATE]:
        put(name, f"the text of {name}\n")
    put("port/x86-model/x86/NOTICE", "Terms are in ../third_party/cephes/readme. More.\n")
    put(f"port/{licenses.LAYER}/emu.c", '#include "iat.h"\n')
    put("port/antt/mathlib/third_party/unused/table.txt", "not shipped\n")
    (root / "tree" / "antt" / "crates" / "antt-core").mkdir(parents=True)


def put(name: str, text: str) -> None:
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def crate(name: str, folder: str, declared: str | None = "MIT", registry: bool = True):
    return licenses.Crate(name, "1.0.18", declared, None, registry, root / folder)


CRATES = (crate("itoa", "registry/itoa-1.0.18"), crate("antt-core", "tree/antt/crates/antt-core", registry=False))


def run(crates=CRATES) -> tuple[int, str, pathlib.Path]:
    out = root / "out"
    shutil.rmtree(out, ignore_errors=True)
    folders = (root / name for name in ("coil", "port", "ours", "tree", "sysroot"))
    said = io.StringIO()
    with contextlib.redirect_stdout(said):
        status = licenses.make(licenses.Sources(*folders, crates), out)
    return status, said.getvalue(), out


def refused(what: str, word: str, crates=CRATES) -> None:
    status, said, out = run(crates)
    check(what, status == 1 and word in said and not out.exists(), f"status {status}, said {said!r}")


made()
status, said, out = run()
check("complete sources are taken", status == 0, said)
if status == 0:
    texts = {path.relative_to(out).as_posix(): path.read_text(encoding="utf-8") for path in out.rglob("*") if path.is_file()}
    check("each third-party text is in", all(any(f"the text of {name}" in text for text in texts.values()) for name in THIRD_PARTY))
    check("the crate's text is in", f"the text of {CRATE}" in texts.get("crates/itoa-1.0.18.txt", ""), str(sorted(texts)))
    check("notices are in NOTICE", all(f"the text of {name}" in texts["NOTICE"] for name in REQUIRED if name.endswith("NOTICE") and "x86/" not in name))
    check("what isn't shipped isn't in", not any("not shipped" in text for text in texts.values()))
    check("Microsoft's runtime is named", "Microsoft's C runtime is linked into antt.dll" in texts["README.txt"])
    check("no folder of this computer is named", not any(str(root) in text or root.as_posix() in text for text in texts.values()))

for name in [*REQUIRED, *THIRD_PARTY]:
    made()
    (root / name).unlink()
    # The line names the file, or the third-party folder that now has no terms.
    refused(f"without {name}", name.split("/", 1)[1] if name in REQUIRED else pathlib.PurePosixPath(name).parent.name)

made()
(root / CRATE).unlink()
refused("a crate without a text", "crate itoa 1.0.18 (MIT): no license text")
refused("a crate with neither text nor license", "crate itoa 1.0.18 (no license declared)", (crate("itoa", "registry/itoa-1.0.18", None),))
made()
refused("a crate from a folder that nothing covers", "crate stray", (crate("stray", "registry", registry=False),))
put(f"port/{licenses.LAYER}/emu.c", "#include <stdint.h>\n")
refused("a header of the C compiler in the layer", "<stdint.h>")
made()
put("ours/patches/emu.patch", f"+++ b/{licenses.LAYER.removeprefix('rattle/')}/emu.c\n+#include <string.h>\n")
refused("a header that a patch adds", "<string.h>")


def package(name: str, kind: str = "lib") -> dict:
    where = str(root / name / "Cargo.toml")
    return {"id": name, "name": name, "version": "1.0.0", "license": "MIT", "license_file": None, "source": "registry",
            "manifest_path": where, "targets": [{"kind": [kind]}]}


def uses(name: str, kind: str | None = None) -> dict:
    return {"pkg": name, "dep_kinds": [{"kind": kind}]}


names = ["top", "normal", "below", "macro", "of-macro", "build", "test"]
metadata = {
    "packages": [package(name, "proc-macro" if name == "macro" else "lib") for name in names],
    "resolve": {
        "root": "top",
        "nodes": [
            {"id": "top", "deps": [uses("normal"), uses("macro"), uses("build", "build"), uses("test", "dev")]},
            {"id": "normal", "deps": [uses("below")]},
            {"id": "macro", "deps": [uses("of-macro")]},
            *({"id": name, "deps": []} for name in ("below", "of-macro", "build", "test")),
        ],
    },
}
found = [one.name for one in licenses.linked(metadata)]
check("only the linked crates are taken", found == ["below", "normal", "top"], str(found))

shutil.rmtree(root)
print(f"{len(failed)} failed" if failed else "all passed")
sys.exit(1 if failed else 0)
