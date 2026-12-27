"""Crates that lie in different folders: where `crates.paths` leads, what it refuses, and which answers stay kept.

    py -I tests/apart.py COIL SCRATCH TOOLCHAIN

SCRATCH doesn't exist yet: it gets the crates and, as the folder of `coil`, its states and answers. It is deleted at the
end. The crates are two libraries and a program of a few lines, so a run proves in seconds.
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
environment |= {"COIL_HOME": str(scratch / "home"), "COIL_TOOLCHAIN": str(toolchain), "COIL_KIT": str(toolchain / "kit")}
# No clean-up goes on after a run: the test looks at its folders, and deletes them.
environment["COIL_SWEEP_WAIT"] = "1"
failed: list[str] = []

RULES = 'load("@rattle//bazel:rules.bzl", "rattle_library")\n'
LOW = '#![targets("x86_64-linux")]\n\npub fn one() -> u32\n    ensures { result ≡ 1 }\n{\n    1\n}\n'
TOP = '#![targets("x86_64-linux")]\n\npub fn two() -> u32\n    ensures { result ≡ 2 }\n{\n    low::one() + low::one()\n}\n'
MAIN = '#![targets("x86_64-linux")]\n\nfn main() {\n    println!("{}", top::two());\n}\n'
PROGRAM = 'rattle_binary(name = "say", deps = ["//crates/top", "@rattle//library/std"])\n'


def write(file: pathlib.Path, text: str) -> None:
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_bytes(text.encode())


PROOFS = (
    "from RattleGenerated.Prelude use ThisTarget\nmod proofs ⦃this_target : ThisTarget⦄ where\n\n"
    "from Rattle.core.specs.Lemmas.Auto use auto\n\npub ruleset default_tactic = (auto)\n"
)


def crate(folder: pathlib.Path, name: str, source: str, below: str = "") -> None:
    deps = f'"//crates/{below}", ' if below else ""
    write(folder / name / "BUILD.bazel", f'{RULES}rattle_library(name = "{name}", deps = [{deps}"@rattle//library/std"])\n')
    write(folder / name / "src" / "lib.rt", source)
    write(folder / name / "proofs" / "Lib.antt", PROOFS)


def apart(name: str) -> pathlib.Path:
    """`top` and the program in `app`, and `low` in `base`, which the app's `crates.paths` names."""
    root = scratch / name
    crate(root / "app", "top", TOP, "low")
    write(root / "app" / "say" / "WINDOWS.bazel", PROGRAM)
    write(root / "app" / "say" / "src" / "main.rt", MAIN)
    crate(root / "base", "low", LOW)
    write(root / "app" / "crates.paths", "# libraries\n\n../base\n")
    return root


def add_line(file: pathlib.Path, line: str) -> None:
    write(file, file.read_text(encoding="utf-8") + line + "\n")


def check(name: str, holds: bool, detail: str = "") -> None:
    print(f"{'ok  ' if holds else 'FAIL'} {name}{'' if holds else ': ' + detail}", flush=True)
    if not holds:
        failed.append(name)


def run(*words: str) -> tuple[int, str]:
    done = subprocess.run(
        [str(coil), *words], env=environment, capture_output=True, encoding="utf-8", errors="replace", timeout=600
    )
    return done.returncode, (done.stdout + done.stderr).replace("\\", "/")


def passes(name: str, *words: str) -> str:
    code, said = run(*words)
    check(name, code == 0, f"{code} {said[-400:]}")
    return said


def answer(name: str, folder: pathlib.Path, known: bool) -> None:
    code, said = run("build", str(folder / "top"))
    is_known = "\nKnown since " in said
    check(f"{name}: {'the kept answer' if known else 'asks again'}", code == 0 and is_known == known, f"{code} {said[-400:]}")


def refuses(name: str, folder: pathlib.Path, *parts: str) -> None:
    code, said = run("trial", str(folder / "top"))
    check(name, code == 2 and all(part in said for part in parts), f"{code} {said[-400:]}")


def homes() -> None:
    """Where all that `coil` writes lies, without `COIL_HOME`."""
    copy = scratch / "installed" / "coil.exe"
    copy.parent.mkdir(parents=True)
    shutil.copyfile(coil, copy)
    bare = {name: value for name, value in os.environ.items() if not name.startswith("COIL_")}
    bare["LOCALAPPDATA"] = str(scratch / "local")

    def home() -> str:
        said = subprocess.run([str(copy)], env=bare, capture_output=True, encoding="utf-8")
        return (said.stdout + said.stderr).split("home: ", 1)[1].split(",", 1)[0]

    check("with no toolchain beside it, the home is in LOCALAPPDATA", home() == (scratch / "local" / "coil").as_posix(), home())
    (copy.parent / "toolchains").mkdir()
    check("with a toolchain beside it, the home is its folder", home() == copy.parent.as_posix(), home())


def main() -> int:
    scratch.mkdir(parents=True)
    try:
        homes()
        one = apart("one")
        passes("a trial finds the crate below in another folder", "trial", str(one / "app" / "top"))
        answer("its build", one / "app", known=False)
        answer("the same text in another folder", apart("same") / "app", known=True)
        flat = scratch / "flat" / "app"
        shutil.copytree(one / "app" / "top", flat / "top")
        shutil.copytree(one / "base" / "low", flat / "low")
        answer("the same crates side by side", flat, known=True)
        changed = apart("changed")
        add_line(changed / "base" / "low" / "src" / "lib.rt", "")
        answer("a changed byte in the other folder", changed / "app", known=False)
        passes("`all` of the folder", "all", str(one / "app"))
        passes("`exe` of a program over both folders", "exe", str(one / "app" / "say"), str(scratch / "say.exe"))
        said = subprocess.run([str(scratch / "say.exe")], capture_output=True, encoding="utf-8").stdout
        check("the program answers", said.strip() == "2", repr(said))
        deep = scratch / "two" / "deep" / "say.exe"
        passes("`exe` makes the folders of its file", "exe", str(one / "app" / "say"), str(deep))
        check("and the file is there", deep.is_file())
        (scratch / "a-file").write_bytes(b"x")
        under = scratch / "a-file" / "say.exe"
        code, said = run("exe", str(one / "app" / "say"), str(under))
        check("`exe` below a file is refused", code == 2 and "can't be made" in said, f"{code} {said[-400:]}")
        check("and the file is as it was", (scratch / "a-file").read_bytes() == b"x")

        twice = apart("twice")
        add_line(twice / "app" / "crates.paths", "../base/../base")
        passes("one folder that two lines name is one", "trial", str(twice / "app" / "top"))
        two = apart("two")
        shutil.copytree(two / "base" / "low", two / "also" / "low")
        add_line(two / "app" / "crates.paths", "../also  # a second one")
        refuses("a crate in two listed folders", two / "app", "stands in two places", "two/base/low", "two/also/low")
        both = apart("both")
        shutil.copytree(both / "base" / "low", both / "app" / "low")
        refuses("a crate beside and in a listed folder", both / "app", "stands in two places", "both/app/low", "both/base/low")
        nowhere = apart("nowhere")
        add_line(nowhere / "app" / "crates.paths", "../nowhere")
        refuses("a line that leads nowhere", nowhere / "app", "crates.paths line 4: `../nowhere` leads to no folder")
        none = apart("none")
        shutil.rmtree(none / "base" / "low")
        refuses("a crate in no folder", none / "app", "there is no crate", "none/app/low, nor in a folder of its crates.paths")

        ring = apart("ring")
        write(ring / "base" / "low" / "BUILD.bazel", f'{RULES}rattle_library(name = "low", deps = ["//crates/top"])\n')
        write(ring / "base" / "crates.paths", "../app\n")
        refuses("a circle between two folders ends", ring / "app", "circle")
    finally:
        discard(scratch)
    print(f"{len(failed)} not as wanted" if failed else "all as wanted")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
