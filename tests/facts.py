"""Prints the facts that a trial's --full output gives for the functions named, without the lines that every goal has.

usage: py -I facts.py OUTPUT FUNCTION...
"""

import sys

SKIPPED = ("this-call", "target", "wide_words", "ranges", "--", "given", "range-", "|", "^")


def main() -> None:
    text = open(sys.argv[1], encoding="utf-8").read()
    for part in text.split("\nerror: "):
        if not any(part.startswith(f"`{name}`") for name in sys.argv[2:]):
            continue
        for line in part.split("\n"):
            stripped = line.strip()
            if stripped.startswith("if a goal"):
                break
            if stripped and not stripped.startswith(SKIPPED) and not stripped.startswith("goal loop") and not stripped.startswith("goal overflow"):
                print(line[:230])


main()
