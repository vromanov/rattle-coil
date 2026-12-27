"""What a test asks of the stand-in of `tests/replay`. Under the real prover each of these does nothing."""

import pathlib


def slow(toolchain: pathlib.Path, millis: int) -> None:
    """Under the stand-in a call ends at once. A run that is to be found at work needs calls that take a while: the
    stand-in reads how long from this file."""
    records = toolchain / "replay"
    if records.is_dir():
        (records / "delays").write_text(f"{millis} --\n" if millis else "", encoding="utf-8")
