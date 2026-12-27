"""A goal of one function never reads the body of another: a caller has only the callee's contract.

    py -I tests/closed_bodies.py COIL SCRATCH TOOLCHAIN

The kept refusal of a planted bug rests on this: `bugs` leaves the other functions' bodies out of its key. If a case
here fails, a new toolchain reads such a body, and that kind of body has to stay in the key.

COIL is a `coil.exe` of this repository. SCRATCH is an empty folder: the libraries are made under it. Each case is a
function that is true only because of the body of the function that it calls. Its goal has to stay open. Beside each
stands a control that says the same in the callee's contract, and it has to pass.
"""

import os
import pathlib
import subprocess
import sys

coil, scratch, toolchain = (pathlib.Path(word).resolve() for word in sys.argv[1:])
environment = {name: value for name, value in os.environ.items() if not name.startswith("COIL_")}
environment |= {"COIL_HOME": str(scratch / "home"), "COIL_TOOLCHAIN": str(toolchain), "COIL_SWEEP_WAIT": "1"}
failed = []

RULES = 'load("@rattle//bazel:rules.bzl", "rattle_library")\n'
TOLD = "\n    ensures { result ≡ 7 }\n"
# Without a default tactic no goal is tried.
PROOFS = """from RattleGenerated.Prelude use ThisTarget
mod proofs ⦃this_target : ThisTarget⦄ where

from Rattle.core.specs.Lemmas.Auto use auto

pub ruleset default_tactic = (auto)
"""

# The callee, with a place for its contract, and what the caller does to call it.
CASES = {
    "plain": ("fn seven() -> u8{contract}{{\n    7\n}}\n", "    seven()\n"),
    "inline": ("#[inline]\nfn seven() -> u8{contract}{{\n    7\n}}\n", "    seven()\n"),
    "generic": (
        "#[derive(Drop)]\npub struct Own {{\n    n: u8,\n}}\n\n"
        "fn seven<T>(_value: &T) -> u8{contract}{{\n    7\n}}\n",
        "    let own = Own {{ n: 1 }};\n    seven(&own)\n",
    ),
}


def check(name: str, holds: bool, detail: str = "") -> None:
    print(f"{'ok  ' if holds else 'FAIL'} {name}{'' if holds else ': ' + detail}", flush=True)
    if not holds:
        failed.append(name)


def tried(name: str, callee: str, call: str, contract: str) -> tuple[int, str]:
    crate = scratch / name / name
    (crate / "src").mkdir(parents=True)
    (crate / "proofs").mkdir()
    (crate / "proofs/Lib.antt").write_text(PROOFS, encoding="utf-8", newline="\n")
    (crate / "BUILD.bazel").write_text(
        f'{RULES}rattle_library(name = "{name}", deps = ["@rattle//library/std"])\n', encoding="utf-8", newline="\n"
    )
    caller = f"pub fn needs_seven() -> u8{TOLD}{{\n{call.format()}}}\n"
    source = f"{callee.format(contract=contract)}\n{caller}"
    (crate / "src/lib.rt").write_text(source, encoding="utf-8", newline="\n")
    done = subprocess.run(
        [str(coil), "trial", str(crate)], env=environment, capture_output=True, encoding="utf-8", errors="replace"
    )
    return done.returncode, done.stdout + done.stderr


for name, (callee, call) in CASES.items():
    code, said = tried(f"shut_{name}", callee, call, "\n")
    is_shut = "`needs_seven` has goals" in said and "`seven` has goals" not in said
    check(f"{name}: the caller's goal stays open", code == 1 and is_shut, f"{code} {said[-800:]}")
    code, said = tried(f"told_{name}", callee, call, TOLD)
    check(f"{name}: told in the contract, it passes", code == 0, f"{code} {said[-800:]}")

print(f"{len(failed)} failed")
sys.exit(1 if failed else 0)
