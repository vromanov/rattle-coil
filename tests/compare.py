"""Compares the plan of `coil` with the actions of Bazel: the words, inputs and outputs of each step.

usage: py -I compare.py ACTIONS.json PLAN.txt [--show N]

ACTIONS.json is what `aquery.sh` or the probe wrote, PLAN.txt the output of `coil plan` run with Bazel's prefix.
A step of the plan and an action are the same if they write the same first file. The exit code is 1 if a step of the
plan differs, or a proving action of Bazel for one of the plan's libraries has no step.
"""

import json
import sys

PREFIX = "bazel-out/k8-fastbuild/bin/"
# Bazel lists these among the inputs of each step that reads the logic. The plan stands the list of digests for them.
LOGIC = ("external/rattle+/antt/", "external/rattle+/logic/", "external/rattle++call_table+call_table/")
# Actions that check nothing: code for the linker, lists of tests, a copy of the executable.
NOT_PROVING = {"RattleObject", "RattleMir", "RattleTestList", "RattleShims", "RattlePublish"}


def plan_steps(path: str) -> list[dict]:
    steps: list[dict] = []
    with open(path, encoding="utf-8") as lines:
        for line in lines:
            tag, _, value = line.rstrip("\n").partition(" ")
            if tag == "step":
                kind, library = value.split(" ")
                steps.append({"kind": kind, "library": library, "w": [], "i": [], "o": []})
            else:
                steps[-1][tag].append(value)
    return steps


def words_of(action: dict) -> list[str]:
    """Bazel runs a logic step in a shell that first copies the base's cache. The words of rattle come after."""
    words = action["arguments"]
    if words[0] != "/bin/bash":
        return words
    script = words[2]
    return [PREFIX + "external/rattle+/rattle", *words[4:], *script[script.index('"$@"') + 4 :].split()]


def is_logic(path: str) -> bool:
    return path.removeprefix(PREFIX).startswith(LOGIC)


def specs_of(step: dict) -> set[str]:
    """The specs that a shared library's theorem has as inputs. Bazel lets it read them only through its contracts."""
    if step["kind"] != "theorem":
        return set()
    folder = step["o"][0].removeprefix(PREFIX).rsplit("/", 1)[0]
    return {i for i in step["i"] if i.startswith((folder + "/specs/", folder + "/lemmas/"))}


def first_difference(mine: list[str], theirs: list[str]) -> str:
    at = next((i for i, (a, b) in enumerate(zip(mine, theirs)) if a != b), min(len(mine), len(theirs)))
    return f"{len(mine)} and {len(theirs)}, first at {at}: coil {mine[at:at + 3]} bazel {theirs[at:at + 3]}"


def main() -> int:
    with open(sys.argv[1], encoding="utf-8") as file:
        actions = json.load(file)
    steps = plan_steps(sys.argv[2])
    shown = int(sys.argv[sys.argv.index("--show") + 1]) if "--show" in sys.argv else 10
    if not any(step["kind"] != "hashes" for step in steps):
        print(f"{sys.argv[2]} has no step, so there is nothing to compare")
        return 2
    by_output = {action["outputs"][0]: action for action in actions}
    problems, same, matched = [], {}, set()
    extra_specs = 0
    for step in steps:
        if step["kind"] == "hashes":
            continue
        name = f"{step['kind']} {step['library']}"
        action = by_output.get(step["o"][0])
        if action is None:
            problems.append(f"{name}: Bazel has no action that writes {step['o'][0]}")
            continue
        matched.add(step["o"][0])
        theirs_words = words_of(action)
        theirs_inputs = sorted({i for i in action["inputs"] if not is_logic(i)})
        more = specs_of(step) - set(theirs_inputs)
        extra_specs += len(more)
        mine_inputs = sorted({i for i in step["i"] if not is_logic(i)} - more)
        wrong = []
        if step["w"] != theirs_words:
            wrong.append("words " + first_difference(step["w"], theirs_words))
        if mine_inputs != theirs_inputs:
            only_mine = sorted(set(mine_inputs) - set(theirs_inputs))
            only_theirs = sorted(set(theirs_inputs) - set(mine_inputs))
            wrong.append(f"inputs: only coil {only_mine[:3]} ({len(only_mine)}), only bazel {only_theirs[:3]} ({len(only_theirs)})")
        if step["o"] != action["outputs"]:
            wrong.append("outputs " + first_difference(step["o"], action["outputs"]))
        if wrong:
            problems.append(f"{name}: " + "; ".join(wrong))
        else:
            same[step["kind"]] = same.get(step["kind"], 0) + 1
    libraries = {step["o"][0].rsplit("/", 1)[0] for step in steps if step["library"] != "-"}
    left = [
        a for a in actions
        if a["outputs"][0] not in matched and a["mnemonic"] not in NOT_PROVING
        and a["outputs"][0].rsplit("/", 1)[0] in libraries
    ]
    tests_code = [a for a in left if ".tests." in a["outputs"][0] and a["mnemonic"] in ("RattleInterface", "RattleBodies")]
    left = [a for a in left if a not in tests_code]
    # Bazel runs only what something that it builds reads. A program's contracts and interface are read by nothing, and
    # the contracts of tests only by the linked theorem of tests, which only a verdict of the tests would read.
    built = {i for a in actions if a["outputs"][0] in matched for i in a["inputs"]}
    unread = [
        a for a in left
        if not any(output in built for output in a["outputs"])
        and (a["mnemonic"] != "RattleTheorem" or a["outputs"][0].endswith(".tests.linked-theorem"))
    ]
    left = [a for a in left if a not in unread]
    print(f"(Bazel declares and never runs: {len(unread)} actions whose outputs no step reads)")
    print(f"same words, inputs and outputs: {sum(same.values())} of {sum(1 for s in steps if s['kind'] != 'hashes')} steps {same}")
    print(f"(left out on purpose: {extra_specs} specs that coil declares for a theorem and Bazel doesn't)")
    print(f"different: {len(problems)}")
    for problem in problems[:shown]:
        print("  " + problem[:400])
    kinds: dict[str, list[str]] = {}
    for action in left:
        output = action["outputs"][0].removeprefix(PREFIX)
        kind = action["mnemonic"] + (" of tests" if ".tests." in output else "")
        kinds.setdefault(kind, []).append(output)
    print(f"Bazel's proving actions of these libraries with no step: {len(left)}")
    for kind, outputs in sorted(kinds.items()):
        print(f"  {kind}: {len(outputs)}, such as {outputs[:2]}")
    print(f"  (left out on purpose: {len(tests_code)} interface and bodies actions of test harnesses)")
    return 1 if problems or left else 0


if __name__ == "__main__":
    sys.exit(main())
