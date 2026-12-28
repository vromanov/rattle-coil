"""Coil's own sources, for a test that changes a copy of them: `coil`, the libraries that it is built from, and the file
that says where they lie.
"""

import pathlib
import shutil

REPOSITORY = pathlib.Path(__file__).resolve().parent.parent


def lay(into: pathlib.Path) -> None:
    """Copies the sources into this folder, which `coil exe INTO/coil` then builds."""
    into.mkdir(parents=True, exist_ok=True)
    for folder in ("coil", "crates"):
        shutil.copytree(REPOSITORY / folder, into / folder)
    shutil.copyfile(REPOSITORY / "crates.paths", into / "crates.paths")
