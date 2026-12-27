"""A run that gave no answer is never a refusal: it is said, and running it again gives the answer.

    py -I tests/noanswer.py COIL PROJECT STATE TOOLCHAIN

PROJECT is a scratch folder with `steps`, `buffer` and `words`. STATE is an empty folder. The two ways to lose an
answer are real ones: an interface with a changed byte, which keeps its size and time, and a prover that is ended.
"""

import os
import pathlib
import subprocess
import sys
import time

coil, project, state, toolchain = (pathlib.Path(word).resolve() for word in sys.argv[1:])
# A test's coil that stands stops every run on what it shares, so a test takes a toolchain of its own.
for given in (toolchain,):
    if given.parent.name == "toolchains" and (given.parent.parent / "current").is_file():
        sys.exit(f"{given} is the installed toolchain that all runs use: give this test a toolchain of its own")
environment = dict(os.environ, COIL_STATE=str(state), COIL_TOOLCHAIN=str(toolchain), COIL_HOME=f"{state}-home")
# No clean-up goes on after a run: the test looks at its folders, and deletes them.
environment["COIL_SWEEP_WAIT"] = "1"
words = project / "words"
failed = []


def run(command: str, *bugs: str) -> tuple[int, str]:
    done = subprocess.run(
        [str(coil), command, str(words), *bugs], env=environment, capture_output=True, encoding="utf-8", errors="replace"
    )
    return done.returncode, done.stdout + done.stderr


def check(name: str, holds: bool, detail: str = "") -> None:
    print(f"{'ok  ' if holds else 'FAIL'} {name}{'' if holds else ': ' + detail}", flush=True)
    if not holds:
        failed.append(name)


def damage() -> None:
    path = state / "store/crates/buffer/buffer.contracts"
    stamp = path.stat()
    data = bytearray(path.read_bytes())
    data[len(data) // 2] ^= 1
    path.write_bytes(bytes(data))
    os.utime(path, ns=(stamp.st_atime_ns, stamp.st_mtime_ns))


def verdicts(said: str, names: list[str]) -> dict[str, str]:
    return {line.split()[0]: line.split(maxsplit=1)[1] for line in said.splitlines() if line.split()[:1] and line.split()[0] in names}


source = words / "src/lib.rt"
original = source.read_bytes()
code, said = run("trial")
check("the library passes", code == 0 and "passes its trial" in said, said[-400:])

damage()
source.write_bytes(original + b"\n// another text\n")
code, said = run("trial")
check("a trial that reads a damaged interface gives no answer", code == 2 and "gave no answer" in said, f"{code} {said[-400:]}")
check("and says to run it again", "Run it again" in said, said[-400:])
code, said = run("trial")
check("run again, it answers", code == 0 and "passes its trial" in said, f"{code} {said[-400:]}")
source.write_bytes(original)
run("trial")

two = ["digit_lost", "leading_zero"]
damage()
code, said = run("bugs", *two)
told = verdicts(said, two)
check("bugs that read it are unknown", code == 2 and all(told.get(name, "").startswith("unknown: no answer") for name in two), said[-600:])
check("none of them counts as refused", "0 of 2 bugs are refused" in said, said[-600:])
code, said = run("bugs", *two)
check("run again, both are refused", code == 0 and "2 of 2 bugs are refused" in said, f"{code} {said[-600:]}")

def ended(*words_of_bugs: str, passed: int = 0) -> tuple[str, str, int]:
    """Runs `bugs`, ends the prover that the run starts after `passed` others, by its process, and gives which, what was
    said and the status. With `--again` the first one tries the healthy library."""
    running = subprocess.Popen(
        [str(coil), "bugs", str(words), *words_of_bugs], env=environment, stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT, encoding="utf-8", errors="replace",
    )
    find = f"Get-CimInstance Win32_Process -Filter \"ParentProcessId={running.pid} and Name='rattle.exe'\" | Select-Object -ExpandProperty ProcessId"
    victim, seen = "", []
    while not victim and running.poll() is None:
        there = subprocess.run(["powershell", "-NoProfile", "-Command", find], capture_output=True, text=True).stdout.split()
        seen += [one for one in there if one not in seen]
        victim = next(iter(seen[passed:]), "")
    if victim:
        subprocess.run(["powershell", "-NoProfile", "-Command", f"Stop-Process -Id {victim} -Force"], check=True)
    said = running.communicate()[0]
    return victim, said, running.returncode


# A prover that is ended while it works on one bug.
four = ["digit_lost", "leading_zero", "digits_turned", "wrong_letter"]
victim, said, status = ended(*four, "--alone")
told = verdicts(said, four)
lost = [name for name in four if told.get(name, "").startswith("unknown: no answer")]
check("a prover was ended", bool(victim), said[-600:])
check("its bug is unknown, and the run says so", len(lost) == 1 and status == 2, f"{victim} {told} {status}")
check("it does not count as refused", "3 of 4 bugs are refused" in said, said[-600:])
code, said = run("bugs", *lost)
check("run again, it is refused", code == 0 and "1 of 1 bugs are refused" in said, f"{code} {said[-600:]}")

# The same while it works on a run that bugs share: they run again, and each gets its answer. Only bugs of different
# functions share one, and the four above are all of `push_number`.
apart = ["digit_lost", "rounded_up", "bytes_with_tenths", "text_turned"]
victim, said, status = ended(*apart, "--again", passed=1)
check("a prover of a shared run was ended", bool(victim), said[-600:])
check("its bugs run again, and each is refused", status == 0 and "4 of 4 bugs are refused" in said, f"{status} {said[-600:]}")
check("the library's file is as it was", source.read_bytes() == original)

print(f"{len(failed)} failed")
sys.exit(1 if failed else 0)
