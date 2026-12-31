"""What a crate of a checkout of Rattle has to say of its logic, and which mistakes in it are refused.

    py -I tests/checkout.py COIL SCRATCH

SCRATCH is a folder that doesn't exist yet. The test makes a checkout and a toolchain of a few empty files there, and only
plans: no prover runs.
"""

import os
import pathlib
import shutil
import subprocess
import sys

coil, scratch = (pathlib.Path(word).resolve() for word in sys.argv[1:])
root, toolchain = scratch / "checkout/rattle", scratch / "toolchain"
environment = {name: value for name, value in os.environ.items() if not name.startswith("COIL_")}
environment |= {"COIL_HOME": str(scratch / "home"), "COIL_TOOLCHAIN": str(toolchain)}
failed = []


def write(path: pathlib.Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def make() -> None:
    for folder in (root, toolchain):
        if folder.exists():
            shutil.rmtree(folder)
    write(root / "MODULE.bazel", 'module(name = "rattle")\n')
    for laid in (root, toolchain / "external/rattle+"):
        write(laid / "library/core/BUILD.bazel", 'rattle_library(name = "core", uses_core = False)\n')
        write(laid / "library/core/src/lib.rt", "//! core\n")
        write(laid / "antt/lib/src/Lib.antt", "mod Lib where\n")
        write(laid / "lemmas/src/Lib.antt", "mod Lib where\n")
        write(laid / "lists/src/Lib.antt", "mod Lib where\n")
    write(toolchain / "external/rattle+/rattle.exe", "")
    lines = ["library external/rattle+/library", "rattle external/rattle+/rattle.exe", "hashes external/rattle+/logic.hashes",
             "checked external/rattle+/checked", "linux_hashes external/rattle+/linux.hashes",
             "linux_checked external/rattle+/linux_checked", "logic std=external/rattle+/antt/lib/src",
             "linux std=external/rattle+/antt/lib/src", "more Lists=external/rattle+/lists/src",
             "more Lemmas=external/rattle+/lemmas/src"]
    write(toolchain / "toolchain.txt", "\n".join(lines) + "\n")
    write(root / "BUILD.bazel", 'rattle_logic(name = "small", libraries = {"//lists": "Lists"})\n'
          'rattle_logic(name = "whole", base = ":small", libraries = {"//lemmas": "Lemmas"})\n')
    write(root / "low/BUILD.bazel", 'other(name = "x")\nrattle_library(name = "first")\n'
          'rattle_library(name = "low_crate", logic = "//:small", tags = ["manual"], threads = 8, proves_on_build = False)\n')
    write(root / "low/src/lib.rt", "ghost { from Lists.Elements use Is };\n")
    write(root / "top/BUILD.bazel", 'rattle_library(name = "top", logic = "//:whole", deps = ["//low:low_crate"])\n')
    write(root / "top/src/lib.rt", "// Lemmas.Other is only named here.\n")
    write(root / "top/specs/Lib.antt", "mod Lib where\nfrom Lemmas.Results use IfOk\n")


def case(name: str, wanted: str, file: str = "", old: str = "", new: str = "", crate: str = "top") -> None:
    """Plans CRATE after OLD became NEW in FILE. WANTED is a part of the refusal, or nothing if it is planned."""
    make()
    if file:
        path = scratch / file
        text = path.read_text(encoding="utf-8")
        assert text.count(old) == 1, (name, file, old)
        write(path, text.replace(old, new))
    done = subprocess.run([str(coil), "plan-trial", str(root / crate)], env=environment, stdin=subprocess.DEVNULL,
                          capture_output=True, encoding="utf-8", errors="replace", timeout=60)
    said = done.stdout + done.stderr
    holds = wanted in said and done.returncode != 0 if wanted else done.returncode == 0 and "crates/top/top.trial" in said
    print(f"{'ok  ' if holds else 'FAIL'} {name}{'' if holds else ': ' + said[-400:]}", flush=True)
    if not holds:
        failed.append(name)


rules, low = "checkout/rattle/BUILD.bazel", "checkout/rattle/low/BUILD.bazel"
top = "checkout/rattle/top/BUILD.bazel"
case("a crate is found by the name in its label", "")
case("a library that the logic doesn't name", "takes the library Lemmas", top, "//:whole", "//:small")
case("a library that only a crate below names", "lacks the library Lists, which low_crate below it has", rules, 'base = ":small", ', "")
case("no logic at all", "takes the library Lemmas", top, 'logic = "//:whole", ', "")
case("a library in a comment is none", "", "checkout/rattle/top/specs/Lib.antt", "from Lemmas.Results use IfOk", "-- from Lemmas.Results")
case("a logic that isn't there", "has no rattle_logic named none", top, "//:whole", "//:none")
case("a logic that is its own base", "is its own base", rules, 'name = "small", ', 'name = "small", base = ":whole", ')
case("a library that the toolchain lacks", "and the toolchain doesn't", "toolchain/toolchain.txt",
     "more Lemmas=external/rattle+/lemmas/src\n", "")
case("a crate that isn't there", "has no rattle_library named low_other", top, "low_crate", "low_other")
case("an attribute that coil doesn't know", "doesn't know the attribute `status`", low, "threads = 8", "status = 1")
case("sources that a rule writes", "aren't in `build`", low, "threads = 8", 'srcs = ["source"], root = "source"')
case("sources without a root", "`srcs` without a `root`", low, "threads = 8", 'srcs = ["source"]')
case("another logic than the toolchain's", "isn't what the toolchain", "checkout/rattle/lemmas/src/Lib.antt", "mod Lib", "mod  Lib")
case("another library than the toolchain's", "isn't what the toolchain", "checkout/rattle/library/core/src/lib.rt", "core", "Core")
shutil.rmtree(scratch)
sys.exit(f"{len(failed)} failed: {', '.join(failed)}" if failed else 0)
