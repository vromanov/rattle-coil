"""`coil exe --proved` writes a program for Windows only if it has the proved code, and `coil same` names what differs.

    py -I tests/proved.py COIL SCRATCH TOOLCHAIN

TOOLCHAIN is a proved toolchain. If its compiler writes no `FILE.map`, `--proved` says so before it proves anything,
and the rest is skipped. SCRATCH doesn't exist yet. The test writes a small proved program, has it built, then changes one byte of the program for Windows in each kind of item and asks `coil same`
about the two files. Last come the programs and maps that are refused.
"""

import os
import pathlib
import shutil
import struct
import subprocess
import sys

coil, scratch, toolchain = (pathlib.Path(word).resolve() for word in sys.argv[1:])
base = {name: value for name, value in os.environ.items() if name == "COIL_PLACES" or not name.startswith("COIL_")}
environment = base | {"COIL_HOME": str(scratch / "home"), "COIL_TOOLCHAIN": str(toolchain), "COIL_SWEEP_WAIT": "1"}
failed = []

RULE = """load("@rattle//bazel:rules.bzl", "rattle_binary")

rattle_binary(name = "{name}", deps = ["@rattle//library/std"])
"""
# A constant with pointers, calls, jumps, and the variables that printing brings.
WORDS = """#![targets("x86_64-linux")]
#![total]

//! Prints the word for the number of its arguments.

const NAMES: &[&str] = &["none", "one", "two"];

fn word(count: usize) -> &'static str {
    match NAMES.get(count) {
        Some(name) => name,
        None => "many",
    }
}

#[unconfined]
#[partial]
fn main() {
    let count = std::env::args().count();
    println!("{}", word(count.saturating_sub(1)));
}
"""
EXTERN = """#![targets("x86_64-linux")]

unsafe extern "C" {
    fn getpid() -> i32;
}

#[unconfined]
fn main() {
    println!("{}", unsafe { getpid() });
}
"""
BRANCH = """#![targets("x86_64-linux")]

mod system;

#[unconfined]
fn main() {
    println!("{}", system::name());
}
"""
# Only a `.rs` file can name the system in a `cfg`. What holds on Linux, and what holds on Windows, in each form.
CONDITIONS = {
    "the system": ('target_os = "linux"', 'target_os = "windows"'),
    "a name alone": ("unix", "windows"),
    "not": ("not(windows)", "not(unix)"),
    "any": ("any(unix, test)", "all(not(test), not(unix))"),
    "the vendor": ('not(target_vendor = "pc")', 'target_vendor = "pc"'),
    "the environment": ('not(target_env = "msvc")', 'target_env = "msvc"'),
    "several lines": ('\n    target_os = "linux"\n', '\n    target_os = "windows"\n'),
}


def of_the_system(form: str) -> str:
    """A source with one function for each system, picked by this form of a condition."""
    parts = zip(CONDITIONS[form], ("linux", "windows"))
    return "\n".join(f"#[cfg({condition})]\npub fn name() -> &'static str {{\n    \"{name}\"\n}}\n" for condition, name in parts)


# The port's smallest `asm fn`, which a file of MIR can't hold.
ASSEMBLY = {
    "src/main.rt": """#![targets("x86_64-linux")]

#[total]
asm fn same(x: u8) -> u8
    ensures { result ≡ x }
    for "x86-64-v3" { specs.copy }
{
    x
}

fn main() -> u8
    ensures { result ≡ 0 }
{
    same(0)
}
""",
    "specs/Lib.antt": """from RattleAssembly.Body use Body
from RattleAssembly.Notation use mov, rax, rdi, reg, ret
from std.List use [], ◌∷◌

abbrev pub copy : Body
copy = record { code = [ mov rax (reg rdi), ret ]; Claims = Unit }
""",
    "proofs/Lib.antt": """from RattleGenerated.Prelude use ThisTarget
mod proofs ⦃this_target : ThisTarget⦄ where

use Rattle.assembly.crate.assembly as assembly
pub from Rattle.core.specs.Lemmas.Auto use auto as default_tactic
from RattleAssembly.Machine use performs, returns
from std.Path use refl

pub same-asm-by_hand {𝓁} : assembly.same {𝓁}
same-asm-by_hand _ x valid _ = record {
  result = x;
  left = tt;
  is_valid = (valid.0, tt);
  is_allowed = refl;
  is_only = λ _ _ _ allowed. (allowed, refl);
  computes = record {
    floats_fit = omega;
    runs = λ _ entered. performs _ _ (refl, refl) (returns (refl, entered.passes.0, tt));
  };
}
""",
}


def check(name: str, holds: bool, detail: str = "") -> None:
    print(f"{'ok  ' if holds else 'FAIL'} {name}{'' if holds else ': ' + detail}", flush=True)
    if not holds:
        failed.append(name)


def run(*words: object) -> tuple[int, str]:
    done = subprocess.run(
        [str(coil), *map(str, words)], env=environment, capture_output=True, encoding="utf-8", errors="replace"
    )
    return done.returncode, (done.stdout + done.stderr)


def write_crate(name: str, source: str) -> pathlib.Path:
    folder = scratch / "project" / name
    (folder / "src").mkdir(parents=True)
    (folder / "BUILD.bazel").write_text(RULE.format(name=name), encoding="utf-8", newline="\n")
    (folder / "src" / "main.rt").write_text(source, encoding="utf-8", newline="\n")
    return folder


# ---- what a map and a program for Windows say


def read_map(path: pathlib.Path) -> tuple[list[str], list[dict]]:
    """The lines of a map, and its items: each with the numbers of its own line and of the lines below it."""
    lines = path.read_text(encoding="utf-8").split("\n")
    items: list[dict] = []
    for number, line in enumerate(lines[2:], 2):
        if line.startswith("  "):
            items[-1]["below"].append((number, line.split()))
        elif line:
            kind, key, address, size, name = line.split(" ", 4)
            items.append({
                "kind": kind, "key": key, "address": int(address, 16), "size": int(size), "name": name, "line": number,
                "below": [],
            })
    return lines, items


def file_offset(program: bytes, address: int) -> int | None:
    """Where the file of a Windows program has the byte that it has at this address."""
    header = struct.unpack_from("<I", program, 0x3C)[0]
    count, optional = struct.unpack_from("<H12xH", program, header + 6)
    for number in range(count):
        size, start, raw, at = struct.unpack_from("<IIII", program, header + 24 + optional + 40 * number + 8)
        if start <= address < start + raw:
            return at + address - start
    return None


def is_named(item: dict, at: int) -> bool:
    """Whether the byte at this place of the item is one that names another item."""
    for _, words in item["below"]:
        start = int(words[1])
        length = 4 if words[2] == "near" else 7 if words[2].startswith("lea:") else 8 if words[0] == "r" else 0
        if start <= at < start + length:
            return True
    return False


def plain_byte(program: bytes, items: list[dict], kind: str) -> tuple[dict, int] | None:
    """An item of this kind of the program's own, and the place in the file of a byte of it that names nothing."""
    for item in items:
        if item["kind"] != kind or item["size"] == 0:
            continue
        for at in range(item["size"] - 1, -1, -1):
            where = file_offset(program, item["address"] + at)
            if where is not None and not is_named(item, at):
                return item, where
    return None


def jump(program: bytes, items: list[dict]) -> tuple[dict, int] | None:
    """A function and the place in the file of the distance of one of its jumps or calls."""
    for item in items:
        if item["kind"] != "f":
            continue
        for _, words in item["below"]:
            if words[2] == "near":
                where = file_offset(program, item["address"] + int(words[1]))
                if where is not None:
                    return item, where
    return None


def changed(built: pathlib.Path, name: str, where: int) -> tuple[int, str]:
    """What `coil same` says once the byte at `where` of the program for Windows is another one."""
    folder = scratch / "changed" / name
    shutil.copytree(built, folder)
    program = bytearray((folder / "program.exe").read_bytes())
    program[where] ^= 1
    (folder / "program.exe").write_bytes(program)
    return run("same", folder / "program.linux", folder / "program.exe")


def with_maps(built: pathlib.Path, name: str, edit) -> tuple[int, str]:
    """What `coil same` says once both maps are edited."""
    folder = scratch / "changed" / name
    shutil.copytree(built, folder)
    for file in ("program.linux.map", "program.exe.map"):
        lines, items = read_map(folder / file)
        edit(lines, items)
        (folder / file).write_text("\n".join(lines), encoding="utf-8", newline="\n")
    return run("same", folder / "program.linux", folder / "program.exe")


def twice_the_same_field(lines: list[str], items: list[dict]) -> None:
    item = next(item for item in items if item["kind"] == "f" and item["below"])
    number = item["below"][0][0]
    lines.insert(number, lines[number])


def longer_than_its_room(lines: list[str], items: list[dict]) -> None:
    item = next(item for item in items if item["kind"] == "f" and item["size"] > 0)
    words = lines[item["line"]].split(" ", 4)
    words[3] = str(int(words[3]) + 4096)
    lines[item["line"]] = " ".join(words)


# ---- the program that passes

crate = write_crate("words", WORDS)
made = scratch / "out" / "words.exe"
code, said = run("exe", crate, made, "--proved")
if "can't do `--proved`" in said:
    check("it says so before it proves anything", code == 2 and "verdict" not in said and not made.exists(),
          f"{code} {said[-600:]}")
    print(f"skipped: {said.strip()}")
    sys.exit(1 if failed else 0)
check("a proved program is written", code == 0 and made.is_file(), f"{code} {said[-900:]}")
check("it says what is proved and what isn't", "functions have the proved code" in said
      and "nothing proves" in said, said[-600:])
if made.is_file():
    done = subprocess.run([str(made), "a", "b"], capture_output=True, encoding="utf-8", errors="replace")
    check("the program runs as its source says", done.stdout.strip() == "two" and done.returncode == 0,
          f"{done.returncode} {done.stdout!r}")

# What `build` proved is not proved again for `--proved`: each step's program ran once.
ran = [
    line.split(":")[0].strip()
    for log in (scratch / "home" / "states").glob("*/logs/times.log")
    for line in log.read_text(encoding="utf-8", errors="replace").splitlines()
    if line.lstrip().startswith("the program of words.")
]
twice = sorted({step for step in ran if ran.count(step) > 1})
check("no step of the build runs twice", "the program of words.verdict" in ran and not twice, f"{len(ran)} runs, twice: {twice}")

# ---- one byte changed

states = list((scratch / "home" / "states").glob("*/store/crates/words/words.proved"))
check("the two programs and their maps are kept", len(states) == 1, f"{len(states)} folders")
if len(states) == 1:
    built = states[0]
    check("there is no second verdict: the MIR is that of `build`", not (built / "program.mir").exists()
          and (built.parent / "words.verdict").is_file(), str(sorted(path.name for path in built.iterdir())))
    code, said = run("same", built / "program.linux", built / "program.exe")
    check("`same` takes the two as they are", code == 0, f"{code} {said[-600:]}")
    program = (built / "program.exe").read_bytes()
    _, items = read_map(built / "program.exe.map")
    for what, found in (
        ("a function", plain_byte(program, items, "f")),
        ("a constant", plain_byte(program, items, "c")),
        ("a variable's start value", plain_byte(program, items, "v")),
        ("a jump's target", jump(program, items)),
    ):
        if found is None:
            check(f"the program has {what}", False, "it has none")
            continue
        item, where = found
        code, said = changed(built, what.split()[1], where)
        check(f"a byte of {what} is changed: it is named", code == 1 and f"`{item['name']}`" in said,
              f"{item['name']}: {code} {said[-400:]}")
    code, said = with_maps(built, "fields", twice_the_same_field)
    check("a map with fields that overlap is refused", code == 1 and "not the same" in said, f"{code} {said[-400:]}")
    code, said = with_maps(built, "items", longer_than_its_room)
    check("a map with items that overlap is refused", code == 2 and "overlaps" in said, f"{code} {said[-400:]}")

# ---- what is refused

crate, made = write_crate("foreign", EXTERN), scratch / "out" / "foreign.exe"
code, said = run("exe", crate, made, "--proved")
check("a program with foreign code is refused", code != 0 and "which is foreign" in said and not made.exists(), f"{code} {said[-500:]}")
crate, made = write_crate("branch", BRANCH), scratch / "out" / "branch.exe"
for form in CONDITIONS:
    (crate / "src" / "system.rs").write_text(of_the_system(form), encoding="utf-8", newline="\n")
    code, said = run("exe", crate, made, "--proved")
    check(f"a program with a `cfg` is refused, {form}",
          code != 0 and "`cfg` on the system" in said and not made.exists(), f"{code} {said[-500:]}")

crate = write_crate("assembly", ASSEMBLY["src/main.rt"])
for file in ("specs/Lib.antt", "proofs/Lib.antt"):
    (crate / file).parent.mkdir(exist_ok=True)
    (crate / file).write_text(ASSEMBLY[file], encoding="utf-8", newline="\n")
code, said = run("build", crate)
check("a program with an `asm fn` is still proved", code == 0, f"{code} {said[-700:]}")
made = scratch / "out" / "assembly.exe"
code, said = run("exe", crate, made, "--proved")
check("`--proved` refuses it before it proves anything", code == 2 and "`asm fn`" in said and "verdict" not in said,
      f"{code} {said[-400:]}")

print(f"{len(failed)} of the checks failed" if failed else "all checks passed")
sys.exit(1 if failed else 0)
