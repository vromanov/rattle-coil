"""Does `coil` refuse to give a plan that forgets something? The builder of the steps has no proof, so each mutation here
makes it forget one thing, builds coil with it and asks for a plan.

usage: py -I forgets.py WORK ROOT [NAME...]

It builds with out/coil.exe, by `coil exe`. JUDGE names the folder of the `judge` crate.

ROOT is a folder that `make_root.sh` laid out, WORK a new folder outside the repository, which this script fills and
deletes. The exit code is 0 if every mutated coil refuses to give the plan.
"""

import os
import pathlib
import shutil
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
PROJECT = HERE.parent
JUDGE = pathlib.Path(os.environ.get("JUDGE", pathlib.Path.home() / ".claude/skills/rattle/tool/judge"))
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


def build(tree: pathlib.Path) -> subprocess.CompletedProcess[str]:
    (tree / "out").mkdir()
    shutil.copytree(JUDGE, tree / "judge")
    words = ["exe", str(tree / "coil"), str(tree / "out" / "coil.exe")]
    return subprocess.run([str(PROJECT / "out" / "coil.exe"), *words], capture_output=True, text=True)


def ask(coil: pathlib.Path, command: str, root: pathlib.Path) -> subprocess.CompletedProcess[str]:
    folders = ["crates/words"] if command == "plan-trial" else sorted(f"crates/{p.name}" for p in (root / "crates").iterdir())
    toolchain = (HERE / "toolchain.txt").as_posix()
    return subprocess.run([str(coil), command, toolchain, "", "8", *folders], cwd=root, capture_output=True, text=True)


def main() -> int:
    work, root = pathlib.Path(sys.argv[1]).resolve(), pathlib.Path(sys.argv[2]).resolve()
    names = sys.argv[3:] or list(MUTATIONS)
    work.mkdir(parents=True, exist_ok=False)
    failed = 0
    try:
        for name in names:
            meaning, old, new, command = MUTATIONS[name]
            tree = work / name
            for part in ("plan", "keep", "link", "table", "coil"):
                shutil.copytree(PROJECT / part, tree / part)
            source = tree / "plan" / "src" / "make.rt"
            text = source.read_text(encoding="utf-8")
            if text.count(old) != 1:
                print(f"{name}: the text to mutate is in make.rt {text.count(old)} times")
                failed += 1
                continue
            source.write_text(text.replace(old, new), encoding="utf-8", newline="\n")
            built = build(tree)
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
