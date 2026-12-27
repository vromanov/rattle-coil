"""A planted bug runs again only if something changed that the goals of its function read.

    py -I tests/kept_bugs.py COIL SCRATCH TOOLCHAIN

COIL is a `coil.exe` of this repository. SCRATCH is an empty folder: a library of three functions is made under it,
with a bug in each. `twice` and `next` have promises that refuse theirs, `loose` has none, so its bug is missed. After
each change the test reads from the log of times which bugs got a run.
"""

import os
import pathlib
import re
import subprocess
import sys

coil, scratch, toolchain = (pathlib.Path(word).resolve() for word in sys.argv[1:])
environment = {name: value for name, value in os.environ.items() if not name.startswith("COIL_")}
environment |= {"COIL_HOME": str(scratch / "home"), "COIL_TOOLCHAIN": str(toolchain), "COIL_SWEEP_WAIT": "1"}
crate = scratch / "project/kept"
failed = []

FILES = {
    "BUILD.bazel": 'load("@rattle//bazel:rules.bzl", "rattle_library")\n'
    'rattle_library(name = "kept", deps = ["@rattle//library/std"])\n',
    "src/lib.rt": """ghost { from Rattle.kept.specs use doubled };

const STEP: u8 = 1;

pub fn twice(n: u8) -> u8
    requires { n < 100 }
    ensures { result ≡ doubled n }
{
    n + n
}

pub fn next(n: u8) -> u8
    requires { n < 200 }
    ensures { result ≡ n + 1 }
{
    n + STEP
}

pub fn loose(n: u8) -> u8 {
    let same = n;
    same
}
""",
    "specs/Lib.antt": """from Prim.Native.Nat use ℕ, ◌+◌

abbrev pub doubled : ℕ → ℕ
doubled n = n + n
""",
    "proofs/Lib.antt": """from RattleGenerated.Prelude use ThisTarget
mod proofs ⦃this_target : ThisTarget⦄ where

from Prim.Native.Nat use ℕ
from std.Path use ◌≡◌, refl
from Rattle.core.specs.Lemmas.Auto use auto

pub ruleset default_tactic = (auto)

pub spare : (n : ℕ) → n ≡ n
spare n = refl
""",
    "bugs.toml": """[[bug]]
name = "twice-once"
meaning = "gives the number itself"
old = "    n + n"
new = "    n"

[[bug]]
name = "next-same"
meaning = "gives the same number"
old = "    n + STEP"
new = "    n"

[[bug]]
name = "loose-zero"
meaning = "gives zero, and nothing promised says no"
old = "    let same = n;"
new = "    let same = 0;"
""",
}
ALL = {"twice-once", "next-same", "loose-zero"}


def check(name: str, holds: bool, detail: str = "") -> None:
    print(f"{'ok  ' if holds else 'FAIL'} {name}{'' if holds else ': ' + detail}", flush=True)
    if not holds:
        failed.append(name)


def write(file: str, text: str) -> None:
    path = crate / file
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def logged() -> str:
    return "".join(log.read_text(encoding="utf-8", errors="replace")
                   for log in sorted((scratch / "home").glob("states/*/logs/times.log")))


def bugs(what: str, expected: set[str], *words: str, command: tuple[str, ...] = ("bugs", str(crate))) -> None:
    """Runs `bugs` and checks which of them got a run, and that two stay refused and one missed."""
    before = len(logged())
    done = subprocess.run(
        [str(coil), *command, *words], env=environment, capture_output=True, encoding="utf-8", errors="replace"
    )
    said = done.stdout + done.stderr
    ran = {name for label in re.findall(r"  the copy (.*?): [\d.]+ s", logged()[before:]) for name in label.split()}
    check(f"{what}: {', '.join(sorted(expected))} run", ran == expected, f"ran {sorted(ran)}\n{said[-1500:]}")
    check(f"{what}: two refused, one missed", "2 of 3 bugs are refused" in said, said[-1500:])


def changed(what: str, file: str, old: str, new: str, expected: set[str]) -> None:
    """Changes a file of the library, runs its bugs, and puts it back."""
    text = FILES[file]
    check(f"{what}: the change is one place", text.count(old) == 1, old)
    write(file, text.replace(old, new))
    bugs(what, expected)
    write(file, text)


for name, content in FILES.items():
    write(name, content)

bugs("a first run", ALL)
# Its own function changed: that bug runs, and the missed one, which is never kept.
changed("a body", "src/lib.rt", "    n + STEP\n", "    prove! { n < 200 };\n    n + STEP\n", {"next-same", "loose-zero"})
changed("a contract", "src/lib.rt", "requires { n < 200 }", "requires { n < 199 }", ALL)
changed("a constant", "src/lib.rt", "const STEP: u8 = 1;\n", "const STEP: u8 = 1;\nconst SPARE: u8 = 2;\n", ALL)
changed("a specification", "specs/Lib.antt", "doubled n = n + n\n",
        "doubled n = n + n\n\nabbrev pub same : ℕ → ℕ\nsame n = n\n", ALL)
changed("a lemma", "proofs/Lib.antt", "spare n = refl\n",
        "spare n = refl\n\npub other : (n : ℕ) → n ≡ n\nother n = refl\n", ALL)
changed("a bug's own text", "bugs.toml", 'new = "    n"\n\n[[bug]]\nname = "next-same"',
        'new = "    n - n"\n\n[[bug]]\nname = "next-same"', {"twice-once", "loose-zero"})
bugs("--again", ALL, "--again")
# `all` judges the bugs of its libraries in a pool of its own.
write("src/lib.rt", FILES["src/lib.rt"].replace("    n + n\n", "    prove! { n < 100 };\n    n + n\n"))
bugs("a body, with all", {"twice-once", "loose-zero"}, command=("all", str(crate.parent)))

print(f"{len(failed)} failed")
sys.exit(1 if failed else 0)
