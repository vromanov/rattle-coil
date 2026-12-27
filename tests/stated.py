"""`bugs` says under a bug that no promise refused what the function's promise states outright, if it states a part of the
answer by an equation with no condition over it.

    py -I tests/stated.py COIL SCRATCH TOOLCHAIN

COIL is a `coil.exe` of this repository. SCRATCH is an empty folder: a crate is made under it. Each of its functions has a
loop, so that a changed round breaks the invariant and no promise, and one kind of clause: an equation, an equation under a
condition, an inequality, and an equation about what a `&mut` argument holds afterwards.
"""

import os
import pathlib
import subprocess
import sys

coil, scratch, toolchain = (pathlib.Path(word).resolve() for word in sys.argv[1:])
environment = {name: value for name, value in os.environ.items() if name == "COIL_PLACES" or not name.startswith("COIL_")}
environment |= {"COIL_HOME": str(scratch / "home"), "COIL_TOOLCHAIN": str(toolchain), "COIL_SWEEP_WAIT": "1"}
crate = scratch / "project/stated"
failed = []

LOOP = """pub fn {name}(n: u64) -> u64
    requires {{ n < 1000 }}
    ensures {clause}
{{
    let mut {sum} = 0;
    let mut i = 0;
    while i < n {{
        {sum} += 3;
        i += 1;
    }}
    {sum}
}}
"""
INVARIANT = """
abbrev pub {name} {{𝓁}} : {name}-given {{𝓁, _}}
{name} = record {{
  loop-i = λ now. (now.i ≤ now.n) × (now.{sum} ≡ now.i * 3);
}}
"""
# The name of each counting function, the name of its sum, and its clause.
COUNTING = [
    ("whole", "sum", "returns { result ≡ n * 3 }"),
    # The equation stands under a condition, which a split at `×` alone would overlook.
    ("at_zero", "total", "zero { n ≡ 0 → (result ≤ 0) × (result ≡ 0) }"),
    ("at_most", "part", "small { result ≤ n * 3 }"),
]
RAISE = """pub fn raise(x: &mut u64, n: u64)
    requires { x.old < 1000 }
    requires { n < 1000 }
    ensures raised { x.new ≡ x.old + n }
{
    let mut i = 0;
    while i < n {
        *x += 1;
        i += 1;
    }
}
"""
# The name of each bug, its meaning, and the text that it changes into another one.
BUGS = [
    ("whole_wrong", "each round adds four", "        sum += 3;", "        sum += 4;"),
    ("tail_wrong", "one more than was summed", "    sum\\n}", "    sum + 1\\n}"),
    ("at_zero_wrong", "each round adds four, under a condition", "        total += 3;", "        total += 4;"),
    ("at_most_wrong", "each round adds two, which the bound allows", "        part += 3;", "        part += 2;"),
    ("raise_wrong", "each round raises by two", "        *x += 1;", "        *x += 2;"),
]
FILES = {
    "BUILD.bazel": 'load("@rattle//bazel:rules.bzl", "rattle_library")\n'
    'rattle_library(name = "stated", deps = ["@rattle//library/std"])\n',
    "src/lib.rt": "\n".join([*(LOOP.format(name=name, sum=total, clause=clause) for name, total, clause in COUNTING), RAISE]),
    "proofs/Lib.antt": """from RattleGenerated.Prelude use ThisTarget
mod proofs ⦃this_target : ThisTarget⦄ where

from Rattle.core.specs.Lemmas.Auto use auto

pub ruleset default_tactic = (auto)
""",
    "proofs/Invariants.antt": """from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where

from Prim.Native.Nat use ℕ, ◌+◌, ◌*◌, ◌≤◌
from Rattle.stated.crate.given use at_most-given, at_zero-given, raise-given, whole-given
from std.Path use ◌≡◌
""" + "".join(INVARIANT.format(name=name, sum=total) for name, total, _ in COUNTING) + """
abbrev pub raise {𝓁} : raise-given {𝓁, _}
raise = record {
  loop-i = λ now. (now.i ≤ now.n) × (now.x.old ≡ now.args.x.old + now.i);
}
""",
    "bugs.toml": "".join(f'[[bug]]\nname = "{name}"\nmeaning = "{meaning}"\nold = "{old}"\nnew = "{new}"\n\n'
                         for name, meaning, old, new in BUGS),
}


def check(name: str, holds: bool) -> None:
    print(f"{'ok  ' if holds else 'FAIL'}  {name}")
    if not holds:
        failed.append(name)


def under(said: str, bug: str) -> list[str]:
    """The lines about the promise that stand under this bug."""
    lines = said.splitlines()
    at = next((at for at, line in enumerate(lines) if line.startswith(bug + " ")), len(lines))
    found = []
    for line in lines[at + 1:]:
        if not line.startswith("    "):
            break
        if "the promise states" in line:
            found.append(line.strip())
    return found


for path, text in FILES.items():
    (crate / path).parent.mkdir(parents=True, exist_ok=True)
    (crate / path).write_bytes(text.encode("utf-8"))
done = subprocess.run([str(coil), "bugs", str(crate)], env=environment, capture_output=True, encoding="utf-8",
                      errors="replace")
said = done.stdout + done.stderr
print(said)
check("all five bugs are refused, four of them by no promise",
      "5 of 5 bugs are refused: 1 by a promise or a mark, 4 only by an invariant or the proof" in said)
check("an equation states the answer",
      under(said, "whole_wrong") == ["the promise states `result` (ensures returns): a change of it is forbidden"])
check("an equation under a condition states nothing", under(said, "at_zero_wrong") == [])
check("an inequality states nothing", under(said, "at_most_wrong") == [])
check("an equation about a changed argument states it",
      under(said, "raise_wrong") == ["the promise states `x.new` (ensures raised): a change of it is forbidden"])
check("a bug that a promise refused has no line", under(said, "tail_wrong") == [])
check("the last lines count the lines",
      "for 2 of them a line says what the promise states: if the bug changes that, the promise forbids it" in said)

sys.exit(1 if failed else 0)
