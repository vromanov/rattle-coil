"""The libraries of a project share the stages of their build steps: does a step still find its own inputs alone?

    py -I tests/stages.py COIL SCRATCH TOOLCHAIN

SCRATCH doesn't exist yet: it gets two libraries of a few lines, the second on the first, and the state. It is deleted
at the end. The stage is listed while a step's program runs, which `COIL_TIMES` tells.
"""

import os
import pathlib
import shutil
import subprocess
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from aside import discard  # noqa: E402

coil, scratch, toolchain = (pathlib.Path(word).resolve() for word in sys.argv[1:])
# A test's coil that stands stops every run on what it shares, so a test takes a toolchain of its own.
for given in (toolchain,):
    if given.parent.name == "toolchains" and (given.parent.parent / "current").is_file():
        sys.exit(f"{given} is the installed toolchain that all runs use: give this test a toolchain of its own")
environment = {name: value for name, value in os.environ.items() if not name.startswith("COIL_")}
environment |= {"COIL_HOME": str(scratch / "home"), "COIL_TOOLCHAIN": str(toolchain), "COIL_TIMES": "1"}
# No clean-up goes on after a run: the test looks at its folders, and deletes them.
environment["COIL_SWEEP_WAIT"] = "1"
failed: list[str] = []

RULES = 'load("@rattle//bazel:rules.bzl", "rattle_library")\n'
LOW = '#![targets("x86_64-linux")]\n\npub fn one() -> u32\n    ensures { result ≡ 1 }\n{\n    1\n}\n'
TOP = '#![targets("x86_64-linux")]\n\npub fn two() -> u32\n    ensures { result ≡ 2 }\n{\n    low::one() + low::one()\n}\n'
PROOFS = (
    "from RattleGenerated.Prelude use ThisTarget\nmod proofs ⦃this_target : ThisTarget⦄ where\n\n"
    "from Rattle.core.specs.Lemmas.Auto use auto\n\npub ruleset default_tactic = (auto)\n"
)
# The steps whose program is the compiler's: they take no logic, and have a stage of their own.
COMPILER = ("interface", "bodies")
STARTS = "the program of "


def write(file: pathlib.Path, text: str) -> None:
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_bytes(text.encode())


def crate(name: str, source: str, below: str = "") -> None:
    folder = scratch / "crates" / name
    deps = f'"//crates/{below}", ' if below else ""
    write(folder / "BUILD.bazel", f'{RULES}rattle_library(name = "{name}", deps = [{deps}"@rattle//library/std"])\n')
    write(folder / "src" / "lib.rt", source)
    write(folder / "proofs" / "Lib.antt", PROOFS)


def check(name: str, holds: bool, detail: str = "") -> None:
    print(f"{'ok  ' if holds else 'FAIL'} {name}{'' if holds else ': ' + detail}", flush=True)
    if not holds:
        failed.append(name)


def files(stage: pathlib.Path) -> set[str]:
    found = (path.relative_to(stage).as_posix() for path in stage.rglob("*") if path.is_file())
    return {name for name in found if not name.startswith("tmp/")}


def build(library: str) -> tuple[int, str, dict[str, set[str]]]:
    """Builds the library. Of each step that ran, by its name: the files of its stage while its program ran."""
    running = subprocess.Popen(
        [str(coil), "build", str(scratch / "crates" / library)], env=environment, stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT, encoding="utf-8", errors="replace",
    )
    held: dict[str, set[str]] = {}
    seen: dict[str, set[str]] = {}
    said = []
    for line in running.stdout:
        said.append(line)
        if "the stage: " in line:
            # Listed now, while the program runs: the next step's stage is made only after it.
            found = next((scratch / "home" / "states").iterdir()) / "stage" / "all.builds"
            seen = {kind: files(found / kind) for kind in ("compiler", "prover") if (found / kind).is_dir()}
        elif STARTS in line:
            name = line.split(STARTS, 1)[1].split(":", 1)[0]
            kind = "compiler" if name.rsplit(".", 1)[-1] in COMPILER else "prover"
            held[name] = seen.get(kind, set())
    return running.wait(), "".join(said), held


def stages() -> set[str]:
    state = next((scratch / "home" / "states").iterdir())
    return {f"{library.name}/{kind.name}" for library in (state / "stage").iterdir() for kind in library.iterdir()}


def own(held: set[str], library: str) -> set[str]:
    """The sources of the library among the files."""
    return {name for name in held if f"crates/{library}/src/" in name or f"crates/{library}/proofs/" in name}


def main() -> int:
    scratch.mkdir(parents=True)
    try:
        crate("low", LOW)
        crate("top", TOP, "low")
        code, said, held = build("top")
        check("both libraries are proved", code == 0, f"{code} {said[-600:]}")
        wanted = [f"{library}.{kind}" for library in ("low", "top") for kind in ("contracts", "theorem", "typing")]
        missing = [name for name in wanted if not held.get(name)]
        check("each step's stage was seen", not missing, f"{missing} of {sorted(held)}")
        if missing:
            return 1
        shared = {name for name in stages() if name.startswith("all.builds/")}
        check("the libraries share two stages", shared == {"all.builds/compiler", "all.builds/prover"}, f"{stages()}")
        check("and have none of their own for a build", stages() == shared, f"{stages()}")
        for library in ("low", "top"):
            only = held[f"{library}.contracts"] - held[f"{library}.typing"]
            check(f"{library}: the contracts step has files that typing doesn't declare", bool(only), "none")
        check("low's contracts step reads low's source", bool(own(held["low.contracts"], "low")))
        leaked = {name: own(found, "low") for name, found in held.items() if name.startswith("top.") and own(found, "low")}
        check("no step of top finds low's source", not leaked, f"{leaked}")
        logic = [sum("external/rattle+/logic/" in name for name in held[step]) for step in wanted]
        # With a checked pack the programs take the logic from it, and their stages leave it out.
        if any(toolchain.glob("proved/*/pack/external.pack.kept")):
            check("no prover's stage has the logic, which the pack gives", not any(logic), f"{logic}")
        else:
            check("each prover's step has the logic", all(logic), f"{logic}")
        compiled = [name for name in held if name.rsplit(".", 1)[-1] in COMPILER]
        extra = {name for step in compiled for name in held[step] if "external/rattle+/logic/" in name}
        check("and no compiler's step", bool(compiled) and not extra, f"{compiled} {sorted(extra)[:3]}")

        # A file that no step declares, as one that an earlier run left.
        planted = next((scratch / "home" / "states").iterdir()) / "stage" / "all.builds" / "prover" / "crates" / "planted"
        write(planted, "x")
        write(scratch / "crates" / "low" / "src" / "lib.rt", LOW + "\n")
        code, said, again = build("top")
        check("a changed byte is proved again", code == 0 and "low.contracts" in again, f"{code} {sorted(again)}")
        check("and no step finds the planted file", all("crates/planted" not in found for found in again.values()))
    finally:
        discard(scratch)
    print(f"{len(failed)} not as wanted" if failed else "all as wanted")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
