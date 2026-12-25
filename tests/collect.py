"""Reduces `bazel aquery --output=jsonproto` to Rattle's actions: mnemonic, words, inputs and outputs.

usage: python3 -I collect.py AQUERY.json OUT.json
"""

import json
import pathlib
import sys


def main() -> None:
    aquery, out = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
    text = aquery.read_text(encoding="utf-8")
    graph, _ = json.JSONDecoder().raw_decode(text[text.index("{") :])
    fragments = {f["id"]: f for f in graph["pathFragments"]}
    artifacts = {a["id"]: a["pathFragmentId"] for a in graph["artifacts"]}
    sets = {s["id"]: s for s in graph.get("depSetOfFiles", [])}

    def path(fragment: int) -> str:
        parts = []
        while fragment:
            parts.append(fragments[fragment]["label"])
            fragment = fragments[fragment].get("parentId")
        return "/".join(reversed(parts))

    def files(ids: list[int]) -> list[str]:
        found, seen, todo = [], set(), list(reversed(ids))
        while todo:
            it = todo.pop()
            if it in seen:
                continue
            seen.add(it)
            found += [path(artifacts[a]) for a in sets[it].get("directArtifactIds", [])]
            todo += reversed(sets[it].get("transitiveDepSetIds", []))
        return sorted(found)

    actions = [
        {
            "mnemonic": a["mnemonic"],
            "arguments": a.get("arguments", []),
            "inputs": files(a.get("inputDepSetIds", [])),
            "outputs": [path(artifacts[o]) for o in a["outputIds"]],
        }
        for a in graph["actions"]
        if a.get("mnemonic", "").startswith("Rattle")
    ]
    out.write_text(json.dumps(actions), encoding="utf-8")
    print(len(actions), "actions")


main()
