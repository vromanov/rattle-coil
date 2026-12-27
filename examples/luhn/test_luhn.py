"""Compares the real code of `luhn`, and what `luhn_say` prints, with a model written from the usual description.

    py -I test_luhn.py LUHN_TRY_EXE LUHN_SAY_EXE

The model knows nothing of the code or of the proof: it doubles every second digit from the right and adds the digits.
"""

import itertools
import random
import subprocess
import sys
from collections.abc import Iterator
from pathlib import Path

LUHN_TRY, LUHN_SAY = (Path(word).resolve() for word in sys.argv[1:3])
DIGITS = b"0123456789"
NUMBER_LIMIT, LACKING_LIMIT = 19, 18
# What `luhn_say` asks about.
SAID = (b"4539578763621486", b"79927398713", b"7992739871x", b"7992739871", b"")


def total(digits: bytes) -> int:
    """The Luhn sum of a whole number."""
    result = 0
    for place, byte in enumerate(reversed(digits)):
        value = byte - ord("0")
        if place % 2 == 1:
            value = sum(int(digit) for digit in str(2 * value))
        result += value
    return result


def refusal(text: bytes, limit: int) -> tuple[str, int] | None:
    if not text:
        return "empty", 0
    if len(text) > limit:
        return "too long", 0
    return next((("no digit at byte", place) for place, byte in enumerate(text) if byte not in DIGITS), None)


def judged(text: bytes) -> str:
    return "right" if total(text) % 10 == 0 else "wrong"


def digit_for(text: bytes) -> str:
    good = [digit for digit in DIGITS if total(text + bytes([digit])) % 10 == 0]
    assert len(good) == 1, f"{text!r}: {len(good)} digits fit"
    return chr(good[0])


def tried(text: bytes) -> tuple[str, str]:
    """The two lines of `luhn_try`, which counts places from 0."""
    def words(why: tuple[str, int]) -> str:
        return {"empty": "empty", "too long": "long"}.get(why[0], f"bad {why[1]}")

    first, second = refusal(text, NUMBER_LIMIT), refusal(text, LACKING_LIMIT)
    return (words(first) if first else str(judged(text) == "right").lower(),
            words(second) if second else digit_for(text))


def said(text: bytes) -> bytes:
    """The line of `luhn_say`, which counts places from 1."""
    def words(why: tuple[str, int]) -> str:
        return f"{why[0]} {why[1] + 1}" if why[0] == "no digit at byte" else why[0]

    first, second = refusal(text, NUMBER_LIMIT), refusal(text, LACKING_LIMIT)
    verdict = words(first) if first else judged(text)
    digit = words(second) if second else digit_for(text)
    return b'"%s": %s; digit to append: %s\n' % (text, verdict.encode(), digit.encode())


def texts() -> Iterator[bytes]:
    """Every short text of digits, short texts with other bytes, random longer ones, and the limits."""
    for length in range(6):
        yield from map(bytes, itertools.product(DIGITS, repeat=length))
    for length in range(5):
        yield from map(bytes, itertools.product(b"09/:x\x00\xff", repeat=length))
    chance = random.Random(1)
    for _ in range(200_000):
        text = bytearray(chance.choice(DIGITS) for _ in range(chance.randint(1, 25)))
        if chance.random() < 0.3:
            for _ in range(chance.randint(1, 2)):
                text[chance.randrange(len(text))] = chance.choice(b"/:x \xff")
        yield bytes(text)
    yield from (b"9" * length for length in (18, 19, 20, 21, 1000))
    yield from (b"5" * 19, b"0" * 19)


def main() -> None:
    asked = list(texts())
    run = subprocess.run([LUHN_TRY], input=b"".join(text + b"\n" for text in asked), capture_output=True, check=True,
                         timeout=600)
    got = run.stdout.decode().splitlines()
    wanted = [line for text in asked for line in tried(text)]
    different = [place for place, (one, other) in enumerate(zip(got, wanted)) if one != other]
    print(f"library: {len(asked)} texts, {len(got)} of {len(wanted)} answers, {len(different)} different")
    for place in different[:5]:
        print(f"  {asked[place // 2]!r}: got {got[place]}, the model says {wanted[place]}")

    printed = subprocess.run([LUHN_SAY], capture_output=True, check=True, timeout=60).stdout
    expected = b"".join(map(said, SAID))
    print(f"program: {'as the model says' if printed == expected else f'got {printed!r}, the model says {expected!r}'}")
    sys.exit(0 if len(got) == len(wanted) and not different and printed == expected else 1)


if __name__ == "__main__":
    main()
