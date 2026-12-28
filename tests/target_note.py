"""`trial`, `build` and `all` say it when a verdict can be read as more than it is: a library that names Windows alone,
and a `cfg` on the target in a `.rs` file.

    py -I tests/target_note.py COIL SCRATCH TOOLCHAIN

SCRATCH is a folder that doesn't exist yet. TOOLCHAIN is a proved one.
"""

import os
import pathlib
import shutil
import subprocess
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from aside import discard  # noqa: E402

coil, scratch, toolchain = (pathlib.Path(word).resolve() for word in sys.argv[1:4])
# A test's coil that stands stops every run on what it shares, so a test takes a toolchain of its own.
for given in (toolchain,):
    if given.parent.name == "toolchains" and (given.parent.parent / "current").is_file():
        sys.exit(f"{given} is the installed toolchain that all runs use: give this test a toolchain of its own")
scratch.mkdir()
environment = dict(os.environ, COIL_STATE=str(scratch / "state"), COIL_TOOLCHAIN=str(toolchain), COIL_HOME=str(scratch / "home"))
# No clean-up goes on after a run: the test looks at its folders, and deletes them.
environment["COIL_SWEEP_WAIT"] = "1"
project = scratch / "project"
project.mkdir()
failed = []

CLEAN_VERDICT = "verdict: the whole crate is proved"
PARTLY = "verdict: proved for Linux, but not what a `cfg` gives Windows"
PICKED = "a `cfg` picks code by the target here"
ALONE = "`targets` names x86_64-windows alone"

LINUX = '#![targets("x86_64-linux")]\n'
TOTAL = "#![total]\n\n"
FUNCTION = "pub fn one() -> u8\n    ensures { result ≡ 1 }\n{\n    1\n}\n"
PROOFS = ("from RattleGenerated.Prelude use ThisTarget\nmod proofs ⦃this_target : ThisTarget⦄ where\n\n"
          "pub from Rattle.core.specs.Lemmas.Auto use auto as default_tactic\n")

# Each way to pick by the target, in a file of its own, and the line that has to be named. A quote as a character stands
# before the first one: it begins no text.
FORMS = {
    "target_os": ("pub const QUOTE: char = '\"';\n#[cfg(target_os = \"windows\")]\npub const N: u8 = 1;\n"
                  "#[cfg(not(target_os = \"windows\"))]\npub const N: u8 = 2;\n", 2),
    "called": ("pub const N: bool = cfg!(windows);\n", 1),
    "unix": ("#[cfg(unix)]\npub const N: u8 = 1;\n#[cfg(not(unix))]\npub const N: u8 = 2;\n", 1),
    "family": ("\n#[cfg(any(test, target_family = \"wasm\"))]\npub const N: u8 = 1;\n", 2),
    "env": ("#[cfg(not(target_env = \"sgx\"))]\npub const N: u8 = 1;\n", 1),
    "vendor": ("#[cfg(target_vendor = \"pc\")]\npub const N: u8 = 1;\n", 1),
    "lines": ("#[cfg(any(\n    test,\n    windows\n))]\npub const N: u8 = 1;\n", 1),
    "attribute": ("#[cfg_attr(windows, allow(dead_code))]\npub const N: u8 = 1;\n", 1),
}
# Words that look like it and pick nothing by the target.
LOOKALIKES = ("// #[cfg(windows)]\n/* cfg!(unix) /* nested */ cfg(target_os) */\n"
              "pub const TEXT: &str = \"#[cfg(windows)]\";\npub const RAW: &str = r#\"a \" cfg!(unix)\"#;\n"
              "#[cfg(test)]\npub const IN_TESTS: u8 = 1;\n#[cfg(target_arch = \"x86_64\")]\npub const WIDE: u8 = 1;\npub fn windows(unix: u8) -> u8 {\n    unix\n}\n")


def check(name: str, holds: bool, detail: str = "") -> None:
    print(f"{'ok  ' if holds else 'FAIL'} {name}{'' if holds else ': ' + detail[-700:]}", flush=True)
    if not holds:
        failed.append(name)


def run(*words: str) -> tuple[int, str]:
    done = subprocess.run([str(coil), *words], cwd=project, env=environment, capture_output=True, encoding="utf-8", errors="replace")
    return done.returncode, done.stdout + done.stderr


def write(path: str, text: str) -> None:
    target = project / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8", newline="\n")


def library(name: str, root: str, below: str = "", files: dict[str, str] | None = None) -> None:
    deps = f'"//crates/{below}", ' if below else ""
    write(f"{name}/BUILD.bazel", 'load("@rattle//bazel:rules.bzl", "rattle_library")\n\n'
                                 f'rattle_library(name = "{name}", deps = [{deps}"@rattle//library/std"])\n')
    write(f"{name}/proofs/Lib.antt", PROOFS)
    write(f"{name}/src/lib.rt", root)
    for file, text in (files or {}).items():
        write(f"{name}/src/{file}.rs", text)


def notes(said: str) -> list[str]:
    return [line for line in said.splitlines() if line.startswith("note: ")]


library("clean", LINUX + TOTAL + "pub mod same;\n\n" + FUNCTION, files={"same": LOOKALIKES})
library("alone", '#![targets("x86_64-windows")]\n' + TOTAL + FUNCTION)
library("forms", LINUX + TOTAL + "".join(f"pub mod {name};\n" for name in FORMS) + "\n" + FUNCTION,
        files={name: text for name, (text, _) in FORMS.items()})
library("picks", LINUX + TOTAL + "pub mod target;\n\n" + FUNCTION, files={"target": FORMS["target_os"][0]})
library("above", LINUX + TOTAL + FUNCTION, below="picks")

code, said = run("build", "clean")
check("look-alikes: a clean verdict and no note", code == 0 and CLEAN_VERDICT in said and not notes(said), said)

code, said = run("build", "alone")
check("Windows alone, build: a note with file and line, beside the verdict",
      code == 0 and CLEAN_VERDICT in said and notes(said) == [n for n in notes(said) if ALONE in n]
      and len(notes(said)) == 1 and "crates/alone/src/lib.rt:1:" in said, said)
code, said = run("trial", "alone")
check("Windows alone, trial: the note", code == 0 and len(notes(said)) == 1 and ALONE in said, said)

code, said = run("trial", "forms")
for name, (_, line) in FORMS.items():
    wanted = f"note: crates/forms/src/{name}.rs:{line}: {PICKED}"
    check(f"cfg, {name}: the trial names file and line", code == 0 and any(n.startswith(wanted) for n in notes(said)), said)
check("cfg: a line for each file", len(notes(said)) == len(FORMS), said)

code, said = run("build", "picks")
check("a cfg, build: no clean verdict", code == 0 and PARTLY in said and CLEAN_VERDICT not in said, said)
check("a cfg, build: the note", any("crates/picks/src/target.rs:2:" in n for n in notes(said)), said)
code, said = run("build", "picks")
check("a kept answer keeps the note", "Known since" in said and PARTLY in said and len(notes(said)) == 1, said)

code, said = run("build", "above")
check("a cfg in a crate below counts", code == 0 and PARTLY in said and any("crates/picks/src/target.rs" in n for n in notes(said)), said)

code, said = run("all", "alone", "picks", "clean")
last = said.strip().splitlines()[-1] if said.strip() else ""
check("all: each note under its library", code == 0 and sum(ALONE in n for n in notes(said)) == 1
      and sum(PICKED in n for n in notes(said)) == 1, said)
check("all: ends by naming what isn't proved for Windows", last.endswith("for a `cfg` on the target: picks"), said)

discard(scratch)
print(f"{len(failed)} failed")
sys.exit(1 if failed else 0)
