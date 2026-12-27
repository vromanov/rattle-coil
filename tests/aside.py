"""Removes a test's scratch folder without making the test wait: it is renamed at once, and a process that nobody
waits for deletes it. Deleting a state of `coil` can take minutes."""

import pathlib
import shutil
import subprocess
import sys
import time

DELETE = "import shutil, sys; shutil.rmtree(sys.argv[1], ignore_errors=True)"


def discard(folder: pathlib.Path) -> None:
    folder = pathlib.Path(folder)
    if not folder.exists():
        return
    aside = folder.with_name(f"{folder.name}.gone-{time.time_ns()}")
    try:
        folder.rename(aside)
    except OSError:
        # A file in it is open, as of an earlier deletion below it: then this one waits.
        shutil.rmtree(folder, ignore_errors=True)
        return
    # DETACHED_PROCESS: it outlives the test, and has no window.
    subprocess.Popen(
        [sys.executable, "-I", "-c", DELETE, str(aside)], creationflags=0x8, stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
