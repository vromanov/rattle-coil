"""Does `coil` refuse to give a plan that forgets something? The builder of the steps has no proof, so each mutation here
makes it forget one thing, builds coil with it and asks for a plan.

    py -I tests/forgets.py COIL WORK TOOLCHAIN CRATES [NAME...]

COIL builds each mutated coil, by `coil exe`. WORK doesn't exist yet: the script fills and deletes it. TOOLCHAIN is a
toolchain folder, whose standard library the plans read, and CRATES a folder of crates that has `words`, such as
`crates` of rattle-base. The exit code is 0 if every mutated coil refuses to give the plan.
"""

import os
import pathlib
import shutil
import subprocess
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import own  # noqa: E402

HERE = pathlib.Path(__file__).resolve().parent
PROJECT = HERE.parent
# What a plan reads of a library.
PARTS = ("BUILD.bazel", "src", "specs", "lemmas", "proofs")
STANDARD = "external/rattle+/library"
# name: (what is forgotten, the text in plan/src/make.rt, what stands for it, the command that asks)
MUTATIONS = {
    "proof_file": (
        "a proof file is no input of a theorem step",
        "        words.items.push(word);\n        inputs.items.push(path);\n    }\n    if alone {",
        "        words.items.push(word);\n    }\n    if alone {",
        "plan",
    ),
    "spec": (
        "the specs are no inputs of a shared library's theorem step",
        "        inputs.files(&library.folder, &library.specs);\n        if library.sliced {",
        "        if library.sliced {",
        "plan",
    ),
    "library_below": (
        "a standard library below is missing from what the steps read",
        "            if other.standard {\n                read.push(number);",
        "            if other.standard && !read.is_empty() {\n                read.push(number);",
        "plan",
    ),
    "step": (
        "a shared library gets no typing step",
        "            typing_step(&mut steps, libraries, tools, number, library, under);",
        "            let _ = under;",
        "plan",
    ),
    "unread_step": (
        "a shared library that no program uses gets no typing step",
        "        if !library.program {\n            typing_step(",
        "        if !library.program && used.get(number) == Some(&true) {\n            typing_step(",
        "plan",
    ),
    "trial_records": (
        "a trial's step doesn't have the records of the contracts below as inputs",
        "    inputs.each(b\"\", libraries, below, b\".contracts.records\");\n    for file in &library.specs {",
        "    for file in &library.specs {",
        "plan-trial",
    ),
    "trial_library_below": (
        "a trial's plan has no contracts step for the libraries below",
        "            contracts_step(&mut steps, libraries, tools, number, library, under);\n        }\n    }\n    steps\n}\n",
        "            let _ = under;\n        }\n    }\n    steps\n}\n",
        "plan-trial",
    ),
}


def copy_parts(source: pathlib.Path, target: pathlib.Path) -> None:
    target.mkdir(parents=True)
    for part in PARTS:
        if (source / part).is_dir():
            shutil.copytree(source / part, target / part)
        elif (source / part).is_file():
            shutil.copyfile(source / part, target / part)


def lay_root(root: pathlib.Path, toolchain: pathlib.Path, crates: pathlib.Path) -> None:
    """The folder that the plans are asked in: the crates in `crates`, and a toolchain that has the standard library alone."""
    root.mkdir(parents=True)
    shutil.copyfile(HERE / "toolchain.txt", root / "toolchain.txt")
    for library in sorted((toolchain / STANDARD).iterdir()):
        copy_parts(library, root / STANDARD / library.name)
    for crate in sorted(crates.iterdir()):
        if (crate / "BUILD.bazel").is_file():
            copy_parts(crate, root / "crates" / crate.name)
    # A plan asks the compiler whether it writes maps.
    (root / STANDARD).parent.joinpath("rattle").write_bytes(b"")


def build(coil: pathlib.Path, tree: pathlib.Path, toolchain: pathlib.Path) -> subprocess.CompletedProcess[str]:
    (tree / "out").mkdir()
    words = ["exe", str(tree / "coil"), str(tree / "out" / "coil.exe")]
    environment = os.environ | {"COIL_TOOLCHAIN": str(toolchain), "COIL_HOME": str(tree.parent / "home")}
    return subprocess.run([str(coil), *words], env=environment, capture_output=True, text=True)


def ask(coil: pathlib.Path, command: str, root: pathlib.Path) -> subprocess.CompletedProcess[str]:
    folders = ["crates/words"] if command == "plan-trial" else sorted(f"crates/{p.name}" for p in (root / "crates").iterdir())
    environment = os.environ | {"COIL_TOOLCHAIN": str(root), "COIL_HOME": str(root.parent / "home")}
    return subprocess.run([str(coil), command, *folders], cwd=root, env=environment, capture_output=True, text=True)


def main() -> int:
    coil, work, toolchain, crates = (pathlib.Path(word).resolve() for word in sys.argv[1:5])
    # A test's coil that stands stops every run on what it shares, so a test takes a toolchain of its own.
    for given in (toolchain,):
        if given.parent.name == "toolchains" and (given.parent.parent / "current").is_file():
            sys.exit(f"{given} is the installed toolchain that all runs use: give this test a toolchain of its own")
    names = sys.argv[5:] or list(MUTATIONS)
    work.mkdir(parents=True, exist_ok=False)
    root = work / "root"
    failed = 0
    try:
        lay_root(root, toolchain, crates)
        # A refusal says nothing if the folder can't be planned anyway.
        for command in ("plan", "plan-trial"):
            done = ask(coil, command, root)
            if done.returncode:
                print(f"{coil} gives no `{command}` of these folders: {(done.stderr or done.stdout).strip()[:300]}")
                return 1
        for name in names:
            meaning, old, new, command = MUTATIONS[name]
            tree = work / name
            for part in own.crates():
                shutil.copytree(PROJECT / part, tree / part)
            source = tree / "plan" / "src" / "make.rt"
            text = source.read_text(encoding="utf-8")
            if text.count(old) != 1:
                print(f"{name}: the text to mutate is in make.rt {text.count(old)} times")
                failed += 1
                continue
            source.write_text(text.replace(old, new), encoding="utf-8", newline="\n")
            built = build(coil, tree, toolchain)
            if built.returncode:
                print(f"{name}: broken, it doesn't build: {(built.stdout + built.stderr)[-300:]}")
                failed += 1
                continue
            done = ask(tree / "out" / "coil.exe", command, root)
            # Either check may see it first: a step that reads what nothing wrote, or a step that lacks something.
            refused = done.returncode == 2 and done.stderr.startswith("coil: the plan")
            failed += not refused
            said = done.stderr.strip() or f"a plan of {done.stdout.count(chr(10))} lines"
            print(f"{name:20} {'refused' if refused else 'MISSED'}: {meaning}. coil: {said[:200]}")
    finally:
        shutil.rmtree(work)
    print(f"{len(names) - failed} of {len(names)} forgetful plans are refused")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
