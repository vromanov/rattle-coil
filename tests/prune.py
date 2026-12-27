"""`needless --lemmas` prunes the crate's own rule set: a lemma that no proof names goes only if a whole trial passes
without it, and otherwise the report says why it stays.

    py -I tests/prune.py COIL SCRATCH TOOLCHAIN

COIL is a `coil.exe` of this repository. SCRATCH is an empty folder: a crate is made under it for each of the three
answers. `spare` has a rule set with one lemma that nothing needs, so it goes, and another rule set above it, which
stays as it is. `tests/together` has a goal that needs a
lemma which no finished proof names, so that one stays. With a spare lemma beside it, one goes and one stays.
"""

import os
import pathlib
import shutil
import subprocess
import sys

coil, scratch, toolchain = (pathlib.Path(word).resolve() for word in sys.argv[1:])
environment = {name: value for name, value in os.environ.items() if name == "COIL_PLACES" or not name.startswith("COIL_")}
environment |= {"COIL_HOME": str(scratch / "home"), "COIL_TOOLCHAIN": str(toolchain), "COIL_SWEEP_WAIT": "1"}
together = pathlib.Path(__file__).resolve().parent / "together"
failed = []

# A crate of its own, whose rule set has nothing that a goal needs.
SPARE = {
    "BUILD.bazel": 'load("@rattle//bazel:rules.bzl", "rattle_library")\n'
    'rattle_library(name = "spare", deps = ["@rattle//library/std"])\n',
    "src/lib.rt": """ghost { from Rattle.spare.specs use doubled };

pub fn twice(n: u8) -> u8
    requires { n < 100 }
    ensures { result ≡ doubled n }
{
    n + n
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

pub same : (n : ℕ) → n ≡ n
same n = refl

-- Not the ruleset default_tactic (that is the next one).
pub ruleset other = (auto, same)

pub ruleset default_tactic = (auto, same)
""",
}


def check(name: str, holds: bool) -> None:
    print(f"{'ok  ' if holds else 'FAIL'}  {name}")
    if not holds:
        failed.append(name)


def with_spare(crate: pathlib.Path) -> None:
    """Puts a lemma that no goal needs into the rule set of `tests/together`."""
    lib = crate / "proofs/Lib.antt"
    text = lib.read_text(encoding="utf-8")
    old = "pub ruleset default_tactic = (auto, grows, placed, stays_first)"
    assert text.count(old) == 1, "tests/together has another rule set now, so this test has to change with it"
    new = "pub spare : (n : ℕ) → n ≤ n + 1\nspare n = omega\n\npub ruleset default_tactic = (auto, grows, spare, placed, stays_first)"
    lib.write_bytes(text.replace(old, new).encode("utf-8"))


def pruned(crate: pathlib.Path) -> tuple[int, str, str]:
    """Runs the command, and gives its exit code, what it said, and the proofs that it wrote."""
    out = crate.parent / "written"
    done = subprocess.run([str(coil), "needless", str(crate), "--lemmas", "--write", str(out)], env=environment,
                          capture_output=True, encoding="utf-8", errors="replace")
    said = done.stdout + done.stderr
    print(said)
    written = out / "proofs/Lib.antt"
    return done.returncode, said, written.read_text(encoding="utf-8") if written.exists() else ""


def joined(name: str) -> pathlib.Path:
    """`tests/together`, beside the library `steps` that it depends on."""
    project = scratch / name
    project.mkdir(parents=True)
    subprocess.run([str(coil), "new", str(project / "first")], env=environment, check=True, capture_output=True)
    shutil.copytree(together, project / "longest")
    return project / "longest"


spare = scratch / "go/spare"
for path, text in SPARE.items():
    (spare / path).parent.mkdir(parents=True, exist_ok=True)
    (spare / path).write_bytes(text.encode("utf-8"))
code, said, written = pruned(spare)
check("a lemma that nothing needs can go",
      "lemmas that the rule set can lose, since no proof names them and every goal closes without them: same\n" in said)
check("one trial says so", "lemmas: 1 trial of the rule set" in said)
check("the trial that passed is without it", "without those lemmas passes its trial" in said)
check("the written rule set has lost it", "pub ruleset default_tactic = (auto)\n" in written)
check("the other rule set keeps it", "pub ruleset other = (auto, same)\n" in written)
check("a lemma that can go is a finding", code == 1)

code, said, written = pruned(joined("keep"))
check("a lemma that a goal needs, though no proof names it, stays",
      "lemmas: keep it: without stays_first these goals stay open: first_longest-loop-byte-preserved\n" in said)
check("one trial says so too", "lemmas: 1 trial of the rule set" in said)
check("nothing is written and nothing is found", written == "" and code == 0)
check("new lemmas are left to `find`", "A new lemma for it is proposed by `find`" in said)

some = joined("some")
with_spare(some)
code, said, written = pruned(some)
check("of two that no proof names, the spare one can go", "every goal closes without them: spare\n" in said)
check("the other stays, with the goal that it closes",
      "lemmas: keep stays_first: without it these goals stay open: first_longest-loop-byte-preserved\n" in said)
check("one trial for both and one for each", "lemmas: 3 trials of the rule set" in said)
check("only the spare lemma leaves the rule set",
      "pub ruleset default_tactic = (auto, grows, placed, stays_first)\n" in written)

sys.exit(1 if failed else 0)
