"""Tests longest.exe: against a second implementation on all small inputs, and the edges of the program.

    py -I test_exe.py LONGEST_EXE
"""

import itertools
import random
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from functools import partial
from pathlib import Path

EXE = Path(sys.argv[1]).resolve()

EXIT_OK, EXIT_FILE, EXIT_USAGE = 0, 1, 2


def expected(data: bytes) -> bytes:
    """What longest must print, by splitting and sorting, not by the way the program does it."""
    *ended, tail = data.split(b"\n")
    lines = [line.removesuffix(b"\r") for line in ended] + ([tail] if tail else [])
    best = sorted(enumerate(lines, 1), key=lambda item: (-len(item[1]), item[0]))[:3]
    return b"".join(b"line %d, %d bytes: %s\n" % (number, len(line), line) for number, line in best)


def run(*arguments: str | Path) -> subprocess.CompletedProcess[bytes]:
    return subprocess.run([EXE, *arguments], capture_output=True, timeout=60)


def check_input(scratch: Path, job: tuple[int, bytes]) -> str | None:
    index, data = job
    path = scratch / f"in{index}.txt"
    path.write_bytes(data)
    got = run(path)
    path.unlink()
    if got.returncode != EXIT_OK or got.stdout != expected(data):
        return f"{data!r}: exit {got.returncode}, printed {got.stdout!r}, expected {expected(data)!r}"
    return None


def small_inputs() -> list[bytes]:
    every = [bytes(word) for size in range(9) for word in itertools.product(b"a\r\n", repeat=size)]
    dice = random.Random(1)
    longer = [bytes(dice.choices(b"ab\r\n\x00\xff", k=dice.randrange(9, 80))) for _ in range(2000)]
    return every + longer


def check_edge(name: str, got: subprocess.CompletedProcess[bytes], code: int, out: bytes, err: bytes) -> bool:
    good = got.returncode == code and got.stdout == out and err in got.stderr
    shown = got.stderr.decode(errors="replace").strip().replace("\n", " | ")[:150]
    print(f"{'ok  ' if good else 'FAIL'} {name}: exit {got.returncode}, {len(got.stdout)} bytes out; {shown}")
    return good


def edges(scratch: Path) -> list[bool]:
    def file(name: str, data: bytes) -> Path:
        path = scratch / name
        path.write_bytes(data)
        return path

    long_line = b"short\n" + b"x" * 10_000_000 + b"\nmid line\r\nz"
    many = b"ab\n" * 3_000_000 + b"abcd\n"
    results = [
        check_edge("no argument", run(), EXIT_USAGE, b"", b"usage: longest FILE"),
        check_edge("two arguments", run("a", "b"), EXIT_USAGE, b"", b"usage: longest FILE"),
        check_edge("missing file", run(scratch / "absent.txt"), EXIT_FILE, b"", b"cannot read"),
        check_edge("empty name", run(""), EXIT_FILE, b"", b"cannot read"),
        check_edge("folder", run(scratch), EXIT_FILE, b"", b"is a folder"),
        check_edge("empty file", run(file("empty.txt", b"")), EXIT_OK, b"", b"is empty"),
        check_edge("no final newline", run(file("tail.txt", b"a\nbbb")), EXIT_OK,
                   b"line 2, 3 bytes: bbb\nline 1, 1 bytes: a\n", b""),
        check_edge("name not in ASCII", run(file("файл ü.txt", b"ok\n")), EXIT_OK, b"line 1, 2 bytes: ok\n", b""),
    ]
    for name, data in (("line of 10 MB", long_line), ("3,000,001 short lines", many)):
        path = file("large.txt", data)
        start = time.perf_counter()
        got = run(path)
        took = time.perf_counter() - start
        results.append(check_edge(f"{name} ({took * 1000:.0f} ms)", got, EXIT_OK, expected(data), b""))
    return results


def main() -> int:
    with tempfile.TemporaryDirectory() as folder:
        scratch = Path(folder)
        inputs = small_inputs()
        with ThreadPoolExecutor(8) as pool:
            wrong = [report for report in pool.map(partial(check_input, scratch), enumerate(inputs)) if report]
        print(f"small inputs: {len(inputs)} run, {len(wrong)} wrong")
        for report in wrong[:5]:
            print(report)
        results = edges(scratch)
    return 0 if not wrong and all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
