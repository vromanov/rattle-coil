"""`all` runs again only what can come out another way. What the files decide is said once, first, and with no rerun.

    py -I tests/rerun.py COIL SCRATCH TOOLCHAIN

The project is a copy of `tests/libs`. SCRATCH doesn't exist yet. TOOLCHAIN is a proved one.
"""

import os
import pathlib
import shutil
import subprocess
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from stand_in import slow  # noqa: E402

coil, scratch, toolchain = (pathlib.Path(word).resolve() for word in sys.argv[1:])
project = pathlib.Path(__file__).resolve().parent / "libs"
# A test's coil that stands stops every run on what it shares, so a test takes a toolchain of its own.
for given in (toolchain,):
    if given.parent.name == "toolchains" and (given.parent.parent / "current").is_file():
        sys.exit(f"{given} is the installed toolchain that all runs use: give this test a toolchain of its own")
base = {name: value for name, value in os.environ.items() if name == "COIL_PLACES" or not name.startswith("COIL_")}
environment = base | {"COIL_HOME": str(scratch / "home"), "COIL_TOOLCHAIN": str(toolchain)}
# No clean-up goes on after a run: the test looks at its folders, and deletes them.
environment["COIL_SWEEP_WAIT"] = "1"
crates = scratch / "project"
failed = []


def check(name: str, holds: bool, detail: str = "") -> None:
    print(f"{'ok  ' if holds else 'FAIL'} {name}{'' if holds else ': ' + detail}", flush=True)
    if not holds:
        failed.append(name)


def run(*words: str) -> tuple[int, str]:
    done = subprocess.run(
        [str(coil), *words], env=environment, capture_output=True, encoding="utf-8", errors="replace"
    )
    return done.returncode, (done.stdout + done.stderr).replace("\r\n", "\n")


def once(what: str, code: int, said: str, told: str) -> None:
    check(f"{what}: told once", said.count(told) == 1, f"{said.count(told)} times: {said[:900]}")
    check(f"{what}: no rerun, no machine", "run again" not in said and "machine" not in said, said[-900:])
    check(f"{what}: ends with 1", code == 1, f"{code} {said[-600:]}")


def written(file: pathlib.Path, text: str) -> None:
    file.write_text(text, encoding="utf-8", newline="\n")


for library in ("steps", "buffer", "words"):
    shutil.copytree(project / library, crates / library)

# A line of crates.paths that leads nowhere.
written(crates / "crates.paths", "# more places\n../nowhere\n")
code, said = run("all", str(crates / "words"))
missing = f"crates.paths line 2: `../nowhere` leads to no folder: there is no {scratch.as_posix()}/nowhere"
once("a line that leads nowhere", code, said, missing)
check("it names the library that it stops", "none of their runs started: words\n" in said, said[:600])
check("nothing was opened or proved", not (scratch / "home/states").exists(), "a state was made")
code, said = run("build", str(crates / "words"))
check("`build` says the same, with 2", code == 2 and missing in said, f"{code} {said[-600:]}")
(crates / "crates.paths").unlink()

# A crate that isn't there: what stands without it runs.
(crates / "buffer").rename(scratch / "buffer-away")
code, said = run("all", str(crates))
once("a crate that isn't there", code, said, "there is no crate")
check("the other library is built", "build steps: as wanted" in said, said[-900:])
check("the summary counts the stopped one", "builds: 1 of 2 as wanted" in said, said[-900:])
(scratch / "buffer-away").rename(crates / "buffer")

# A circle, and a rule that can't be read.
rule = crates / "buffer/BUILD.bazel"
original = rule.read_text(encoding="utf-8")
assert original.count("deps = [") == 1
written(rule, original.replace("deps = [", 'deps = [\n        "//crates/words",'))
code, said = run("all", str(crates))
once("a circle", code, said, "in a circle")
written(rule, original.replace("rattle_library(", "rattle_library(\n    nonsense =", 1))
code, said = run("all", str(crates))
check("a broken rule: no rerun, no machine", "run again" not in said and "machine" not in said, said[-900:])
check("a broken rule: ends with 1", code == 1, f"{code} {said[-600:]}")
written(rule, original)

# A library that doesn't pass: its bugs say nothing, and that is no matter of luck.
source = crates / "words/src/lib.rt"
healthy = source.read_text(encoding="utf-8")
old, new = "        rest = rest / 10;\n        if rest == 0 {", "        rest = rest / 10;\n        if rest < 10 {"
assert healthy.count(old) == 1
written(source, healthy.replace(old, new))
code, said = run("all", str(crates / "words"))
check("a library that doesn't pass: no rerun", "run again" not in said and "machine" not in said, said[-900:])
check("its build and its bugs are not as wanted", "build words: NOT as wanted" in said and "bugs words: NOT as wanted" in said, said[-900:])
check("and it ends with 1", code == 1, f"{code} {said[-600:]}")
written(source, healthy)

# A prover that is ended by somebody. `all` starts its pool's provers itself: what one of those left is proved by the
# command of its own that `all` starts next. That command's prover is ended too: that can pass, so it runs again.
slow(toolchain, 3000)
running = subprocess.Popen(
    [str(coil), "all", str(crates / "words"), "--again"], env=environment, stdout=subprocess.PIPE,
    stderr=subprocess.STDOUT, encoding="utf-8", errors="replace",
)
of_pool = (
    f"Get-CimInstance Win32_Process -Filter \"ParentProcessId={running.pid} and Name='rattle.exe'\" | "
    "Select-Object -First 1 -ExpandProperty ProcessId"
)
of_command = (
    f"$mine = Get-CimInstance Win32_Process -Filter \"ParentProcessId={running.pid} and Name='{coil.name}'\"; "
    "foreach ($one in $mine) { Get-CimInstance Win32_Process -Filter \"ParentProcessId=$($one.ProcessId) and "
    "Name='rattle.exe'\" | Select-Object -First 1 -ExpandProperty ProcessId }"
)


def end(find: str) -> bool:
    """Ends the first prover that `find` names, as soon as one runs."""
    while running.poll() is None:
        found = subprocess.run(["powershell", "-NoProfile", "-Command", find], capture_output=True, text=True).stdout.split()
        if found:
            stop = f"Stop-Process -Id {found[0]} -Force"
            return subprocess.run(["powershell", "-NoProfile", "-Command", stop]).returncode == 0
    return False


ended = [end(of_pool), end(of_command)]
slow(toolchain, 0)
said = running.communicate()[0].replace("\r\n", "\n")
check("a prover of the pool was ended", ended[0], said[-600:])
check("and then one of a command", ended[1], said[-600:])
check("its run runs again", said.count("no answer, run again") == 1, said[-900:])
check("and then all is as wanted", running.returncode == 0 and "build words: as wanted" in said, f"{running.returncode} {said[-900:]}")

print(f"{len(failed)} failed")
sys.exit(1 if failed else 0)
