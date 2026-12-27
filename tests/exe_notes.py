"""`coil exe` leaves out the compiler's notes that say nothing of the program, and `--full` prints them.

    py -I tests/exe_notes.py COIL SCRATCH TOOLCHAIN

COIL is a `coil.exe` of this repository. SCRATCH is an empty folder. TOOLCHAIN is a test toolchain of the stand-in's,
of this test's own. No compiler answers here: the test writes the stand-in's answer to the one call of its program.
"""

import os
import pathlib
import subprocess
import sys

coil, scratch, toolchain = (pathlib.Path(word).resolve() for word in sys.argv[1:])
environment = {name: value for name, value in os.environ.items() if name == "COIL_PLACES" or not name.startswith("COIL_")}
environment |= {"COIL_HOME": str(scratch / "home"), "COIL_TOOLCHAIN": str(toolchain), "COIL_SWEEP_WAIT": "1"}
crate = scratch / "project/noted"
failed = []

#: What the compiler says of a program that it made, and whether it says it to a user of `coil exe`.
SAID = [
    ("note: the address space has room for O3's tables on only 1 of 32 threads", False),
    ("note: `core::slice::words::read_lanes` is left to the baseline generator (lowering: not covered)", False),
    ("note: `windows::console::write` gets a plain frame (lowering: not covered)", False),
    # The program's own code, also inside a type of the standard library.
    ("note: `noted::sum` is left to the baseline generator (lowering: not covered)", True),
    ("note: `alloc::vec::Vec<noted::Item>::push` isn't simplified (lowering: not covered)", True),
    # The program differs from one that was built with more room, and nothing of it is proved.
    ("note: the address space has no room for O3's tables, so the library isn't optimized", True),
    ("note: this build checks no proof, so no theorem covers it", True),
]


def check(name: str, holds: bool, detail: str = "") -> None:
    print(f"{'ok  ' if holds else 'FAIL'} {name}{'' if holds else ': ' + detail}", flush=True)
    if not holds:
        failed.append(name)


def run(*words: str) -> tuple[int, str]:
    done = subprocess.run([str(coil), *words], env=environment, capture_output=True, encoding="utf-8", errors="replace")
    return done.returncode, done.stdout + done.stderr


def write(name: str, text: str) -> None:
    (crate / name).parent.mkdir(parents=True, exist_ok=True)
    (crate / name).write_text(text, encoding="utf-8", newline="\n")


write("WINDOWS.bazel", 'rattle_binary(name = "noted", deps = ["@rattle//library/std"])\n')
write("src/main.rt", '#![dialect(Rust)]\n#![targets("x86_64-windows")]\n\nfn main() {}\n')
code, said = run("prepare")
check("the toolchain is prepared", code == 0, said[-900:])
program = str(scratch / "noted.exe")
code, said = run("exe", str(crate), program)
asked = list((scratch / "home/exe").glob("*/noted.words"))
check("coil writes down what it asked the compiler", code == 0 and len(asked) == 1, f"{code} {asked} {said[-900:]}")
if len(asked) == 1:
    # The stand-in's name of a call: FNV-1a over its words, after which the files below `crates/` would stand, and a
    # program's stage has none there. The first word of the file is the compiler itself.
    name = 0xCBF29CE484222325
    for byte in ("\n".join(asked[0].read_text(encoding="utf-8").splitlines()[1:]) + "\n\n").encode("utf-8"):
        name = ((name ^ byte) * 0x100000001B3) % 2**64
    log = "".join(f"{line}\n" for line, _ in SAID)
    answer = f"code 0\nout out/noted.exe 0\nlog\n{log}"
    (toolchain / "replay" / f"{name:016x}.call").write_text(answer, encoding="utf-8", newline="\n")
    for words, what in (((), "exe"), (("--full",), "exe --full")):
        code, said = run("exe", str(crate), program, *words)
        lines = said.splitlines()
        check(f"{what}: the program is made", code == 0, f"{code} {said[-900:]}")
        wrong = [line for line, is_told in SAID if (line in lines) != (is_told or bool(words))]
        meant = "every note is printed" if words else "only what says something of the program is printed"
        check(f"{what}: {meant}", not wrong, f"wrong: {wrong}\n{said[-900:]}")

print(f"{len(failed)} failed")
sys.exit(1 if failed else 0)
