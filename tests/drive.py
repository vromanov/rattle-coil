"""A home on a drive with large clusters gets a note, at most once a day, and a home on any other drive gets none.

    py -I tests/drive.py COIL SCRATCH [LARGE]

SCRATCH and LARGE don't exist yet, and are deleted at the end. SCRATCH lies on a drive with clusters of 64 KB at most.
LARGE lies on a drive with larger ones. Without it only the silence is tried. Nothing is proved.
"""

import os
import pathlib
import shutil
import subprocess
import sys
import time

coil, scratch = (pathlib.Path(word).resolve() for word in sys.argv[1:3])
large = pathlib.Path(sys.argv[3]).resolve() if sys.argv[3:] else None
NOTE = "docs/dev-drive.md"
failed: list[str] = []


def check(name: str, holds: bool, detail: str = "") -> None:
    print(f"{'ok  ' if holds else 'FAIL'} {name}{'' if holds else ': ' + detail}", flush=True)
    if not holds:
        failed.append(name)


def said(home: pathlib.Path) -> str:
    """What `coil` without words says on the error stream. It looks for no toolchain that way."""
    environment = {name: value for name, value in os.environ.items() if not name.startswith("COIL_")}
    environment |= {"COIL_HOME": str(home), "COIL_TOOLCHAIN": str(scratch / "none")}
    done = subprocess.run([str(coil)], env=environment, capture_output=True, encoding="utf-8", errors="replace", timeout=60)
    return done.stderr


def main() -> int:
    homes = [folder / "home" for folder in (scratch, large) if folder]
    try:
        for home in homes:
            home.mkdir(parents=True)
        first = said(homes[0])
        check("a drive with small clusters gets no note", NOTE not in first, first)
        if large:
            missing = said(large / "missing")
            check("a home that isn't there gets none", NOTE not in missing and not (large / "missing").exists(), missing)
            first = said(homes[1])
            check("a drive with large clusters gets it", NOTE in first and " KB" in first, first)
            second = said(homes[1])
            check("and not again the same day", NOTE not in second, second)
            then = time.time() - 2 * 86_400
            os.utime(homes[1] / "told-of-clusters", (then, then))
            later = said(homes[1])
            check("but two days later", NOTE in later, later)
    finally:
        for folder in (scratch, large):
            if folder and folder.exists():
                shutil.rmtree(folder)
    print(f"{len(failed)} not as wanted" if failed else "all as wanted")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
