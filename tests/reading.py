"""For a test with two runs of `coil` at once.

A run whose output nobody reads stands as soon as its pipe is full, a few thousand bytes, and can hold what the other run
waits for. Each is read from its start on.
"""

import collections.abc
import subprocess
import threading


def read_now(run: subprocess.Popen) -> collections.abc.Callable[[], str]:
    """Reads what the run prints from now on. The result waits for the run's end and gives all of it."""
    said: list[str] = []
    reader = threading.Thread(target=lambda: said.append(run.communicate()[0]), daemon=True)
    reader.start()

    def all_said() -> str:
        reader.join()
        return said[0]

    return all_said
