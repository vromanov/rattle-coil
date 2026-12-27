"""`all --sample` builds every library and runs the bugs of the marked ones alone, and says which it left out.

    py -I tests/sample.py COIL SCRATCH TOOLCHAIN

The project is a copy of `tests/libs`. SCRATCH doesn't exist yet. TOOLCHAIN is a proved one.
"""

import os
import pathlib
import shutil
import subprocess
import sys

coil, scratch, toolchain = (pathlib.Path(word).resolve() for word in sys.argv[1:])
environment = {name: value for name, value in os.environ.items() if name == "COIL_PLACES" or not name.startswith("COIL_")}
environment |= {"COIL_HOME": str(scratch / "home"), "COIL_TOOLCHAIN": str(toolchain), "COIL_SWEEP_WAIT": "1"}
crates = scratch / "project"
failed = []
LINE = "sample = true"
# A bug that no trial refuses: it changes a comment alone.
MISSED = """
[[bug]]
name = "only_a_comment"
meaning = "changes a comment alone, so the trial passes"
old = "/// Adds a number in decimal digits."
new = "/// Adds a number in digits."
"""


def check(name: str, holds: bool, detail: str = "") -> None:
    print(f"{'ok  ' if holds else 'FAIL'} {name}{'' if holds else ': ' + detail}", flush=True)
    if not holds:
        failed.append(name)


def run(*words: str) -> tuple[int, str]:
    done = subprocess.run(
        [str(coil), "all", str(crates), *words], env=environment, capture_output=True, encoding="utf-8", errors="replace"
    )
    return done.returncode, (done.stdout + done.stderr).replace("\r\n", "\n")


def bugs_file(library: str) -> pathlib.Path:
    return crates / library / "bugs.toml"


def rewrite(file: pathlib.Path, text: str) -> None:
    file.write_text(text, encoding="utf-8", newline="\n")


def mark(library: str) -> None:
    """Puts the line first, after the comments that a list of bugs can begin with."""
    lines = bugs_file(library).read_text(encoding="utf-8").split("\n")
    at = next(at for at, line in enumerate(lines) if line and not line.startswith("#"))
    rewrite(bugs_file(library), "\n".join([*lines[:at], LINE, *lines[at:]]))


for library in ("steps", "buffer", "words"):
    shutil.copytree(pathlib.Path(__file__).resolve().parent / "libs" / library, crates / library)
rewrite(bugs_file("words"), bugs_file("words").read_text(encoding="utf-8") + MISSED)

code, said = run("--sample")
check("a project with no marked library is refused", code == 2, f"{code} {said[-600:]}")
check("and told the line to write", f"`{LINE}`" in said and "Write that line" in said, said[-600:])
check("before anything is proved", not (scratch / "home" / "states").exists(), "a state was made")

mark("steps")
code, said = run("--sample")
check("an unmarked bug that isn't refused doesn't fail the sample", code == 0, f"{code} {said[-900:]}")
check("every library is built", "builds: 3 of 3 as wanted" in said, said[-900:])
check("the marked library's bugs run", "bugs steps: as wanted" in said and "bugs: 1 of 1 as wanted" in said, said[-900:])
check("no other library's bugs do", "bugs words:" not in said and "bugs buffer:" not in said, said[-900:])
# `all` runs bugs side by side before it tells of them: a copy that ran there and is not told would cost its time.
logged = "".join(log.read_text(encoding="utf-8", errors="replace") for log in (scratch / "home").glob("states/*/logs/times.log"))
check("nor is a copy of them made", "the copy one_counts" in logged and "digit_lost" not in logged, logged[-900:])
check(
    "the end names what was left out",
    "bugs of 2 libraries were NOT run: buffer words. Run `coil all` without --sample before a release" in said,
    said[-900:],
)

code, said = run()
check("a whole run finds the bug that the sample left out", code == 1 and "bugs words: NOT as wanted" in said, f"{code} {said[-900:]}")
check("and takes what the sample refused", "bugs steps: as wanted, known" in said, said[-900:])
check("without the flag nothing is left out", "were NOT run" not in said, said[-900:])

mark("words")
code, said = run("--sample")
check("a marked library with a bug that isn't refused fails", code == 1 and "bugs words: NOT as wanted" in said, f"{code} {said[-900:]}")
check("and one library is left out", "bugs of 1 library were NOT run: buffer." in said, said[-900:])

rewrite(bugs_file("buffer"), bugs_file("buffer").read_text(encoding="utf-8") + f"\n{LINE}\n")
code, said = run("--sample")
check("the line stands first, or it is a fault of the list", "bugs buffer: NOT as wanted" in said and code == 1, f"{code} {said[-900:]}")

print(f"{len(failed)} failed")
sys.exit(1 if failed else 0)
