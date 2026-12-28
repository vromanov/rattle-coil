"""A home on another drive than the toolchain is named, with both drives and what to set.

    py -I tests/two_drives.py COIL TOOLCHAIN SCRATCH

SCRATCH doesn't exist yet, lies on another drive than TOOLCHAIN, and is deleted at the end. Nothing is proved.
"""

import os
import pathlib
import shutil
import subprocess
import sys

coil, toolchain, scratch = (pathlib.Path(word).resolve() for word in sys.argv[1:])
if toolchain.drive == scratch.drive:
    sys.exit(f"{scratch} lies on the drive of the toolchain: name a folder on another one")
environment = {name: value for name, value in os.environ.items() if not name.startswith("COIL_")}
environment |= {"COIL_HOME": str(scratch / "home"), "COIL_TOOLCHAIN": str(toolchain), "COIL_SWEEP_WAIT": "1"}
scratch.mkdir(parents=True)
failed = 0
try:
    subprocess.run([str(coil), "new", "fresh"], cwd=scratch, env=environment, check=True, capture_output=True)
    # `all` ends with 1 if a library isn't as wanted, whatever the reason.
    for command, code in (("build", 2), ("all", 1)):
        done = subprocess.run([str(coil), command, "fresh"], cwd=scratch, env=environment, capture_output=True, encoding="utf-8")
        said = done.stdout + done.stderr
        wanted = f"the toolchain lies on {toolchain.drive}/ and the home on {scratch.drive}/"
        holds = done.returncode == code and wanted in said and "Set COIL_HOME to a folder on" in said
        failed += not holds
        print(f"{'ok  ' if holds else 'FAIL'} {command}{'' if holds else f': {done.returncode} {said[-400:]}'}")
finally:
    shutil.rmtree(scratch)
print(f"{failed} failed")
sys.exit(1 if failed else 0)
