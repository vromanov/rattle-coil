# Coil

`coil` checks Rattle libraries on Windows, without WSL and without Bazel.

**State: `coil trial`, `coil bugs` and `coil plan` work.** `coil build` comes next.

## Use

```
coil trial FOLDER [--full]                      # the open goals of one library, as `check trial` shows them
coil bugs FOLDER [NAME...] [--full]             # which bugs of `bugs.toml` a trial refuses, as `check bugs` says
coil plan TOOLCHAIN PREFIX THREADS FOLDER...    # the steps that `check build` needs, printed
coil plan-trial TOOLCHAIN PREFIX THREADS FOLDER # the steps of a trial, printed
```

`coil trial` ends with 0 if the library passes, with 1 if it doesn't, and with 2 if `coil` can't tell. A passing trial is
no verdict: only a build checks the rest.

`coil bugs` ends with 0 if each bug is refused. It checks the healthy library first, and stops if that doesn't pass.
Each bug goes into a copy of the library in a stage of its own, with a copy of the healthy library's cache of AnTT, so
only the library's trial runs again. Four run at once, on eight processors and with 16 GB together. Neither the project
nor what the state keeps of the healthy library changes.

| Name | Meaning |
|---|---|
| `FOLDER` | a library's folder below the current one, such as `crates/map`. Those that it depends on are found |
| `TOOLCHAIN` | a file that names the compiler and its logic, such as `tests/toolchain.txt` |
| `PREFIX` | put before each path that a step writes, such as `out/` |
| `THREADS` | threads of a proving step |
| `COIL_TOOLCHAIN` | the folder with the compiler, the logic and `toolchain.txt`. Without it: `toolchain` beside the folder of `coil.exe`. `tests/toolchain.sh FOLDER` lays one out |
| `COIL_STATE` | the folder that keeps outputs and AnTT's cache. Without it: `%LOCALAPPDATA%\coil\<hash of the project folder>` |
| `COIL_TIMES` | set it, and each phase and step prints its seconds. They are written to `logs/times.log` of the state either way |

The first trial after a new compiler also proves the standard library. That takes a few minutes, once.

## What a state keeps

- A state belongs to one project folder, so two worktrees have their own. With one `COIL_STATE` for both, each run finds
  the other's text: it takes the kept outputs of its own, or runs its steps again.
- Of each step of a library of the project, the outputs of its last 4 texts are kept. Going back to one of them, as
  `git switch` does, runs no step.
- A new `rattle.exe` or `antt.dll` empties the state: every step runs again, and no output, cache, stage or grant of the
  old one stays. To replace the toolchain, put the new files in its folder.

## A slow run

`logs/times.log` has each part of each run. The line of a step's program says how long it ran and how long it was on a
processor. Much less on a processor than in all means that it waited, for a processor or for the disk. The program runs
at the priority of `coil`: below the normal one it waited 89 s for 5 s of work, while others computed on its processors.

## Parts

| Folder | What | Proofs |
|---|---|---|
| `plan/` | the order of the libraries, a circle with its names, the steps, and checks of the finished list | proved |
| `keep/` | whether a step has to run, and the text that a step is known by | proved |
| `coil/` | reads files, asks Windows for digests and a sandbox, runs the steps, prints | none |

What `plan` promises of each list of steps that it gives out:

- each input is a source or an output of an earlier step, and no file is written twice,
- the libraries come each after those below it, and the number of steps has a bound,
- **nothing is forgotten:** each library has its steps, and the theorem step has each file of the sources, specs and
  proofs, and what the steps of the libraries below made and it needs.

What `keep` promises: a step is skipped only if the program's digests, all words, and the name and digest of each input
are the same as when its outputs were made. Two different steps never have the same text.

No promise says that the words are the ones the compiler needs: `tests/words.sh` compares them with Bazel's.

## The sandbox

A step's program runs in an AppContainer without network, with at most 8 processors and 14 GB, in a stage folder. If
`coil` ends, the job ends its programs.

A library has one stage for each kind of step, `stage/<library>/<kind>` in the state, and it stays between runs. Before
a step, the stage is made to hold the step's declared inputs and nothing else: whatever else is there goes. What is under
the store's `crates` is the project's or was made from it, and is copied anew each time. Every other file, of the
toolchain, the check of the logic and the standard library, has a second name there. So a step that reads anything else
by the names of its words fails at once. A trial's cache of AnTT stays in its stage. A run that didn't end leaves a mark,
and the next one deletes that cache.

The paths in the stage are relative on purpose: with full paths or junctions for the logic, AnTT stops with "the file of
`X` has changed since this step began".

| The container may | Where | How long |
|---|---|---|
| read | the toolchain, `checked/`, `store/external/` | granted once, stays |
| change | the stages | granted once to each, while it is empty, stays |
| anything | the project, the store's `crates/` | never |

The rights stay with the number of the container, which comes from the state's folder. No program runs in it between
runs. Deleting the state folder removes its rights. Those on the toolchain stay until
`icacls TOOLCHAIN /remove:g *SID /t`.

## Build and test

In Git Bash:

```
MSYS_NO_PATHCONV=1 wsl -d Ubuntu-24.04 -u root -- bash tmp/rattle-win/build.sh   # out/coil.exe
~/.claude/skills/rattle/scripts/check build tmp/rattle-win/plan                       # the proofs
~/.claude/skills/rattle/scripts/check bugs  tmp/rattle-win/plan                       # the deliberate bugs
tests/words.sh C:/some/work/folder                                             # Bazel's words, 4 min
py -I tests/forgets.py C:/some/new/folder C:/some/work/folder/root             # a forgetful builder is refused, 4 min
```

`keep/` is checked as `plan/` is.

## Where `coil` differs from Bazel

- Code for the linker, lists of tests and the copy of an executable are left out: they check nothing.
- Bazel declares more actions that no step reads, so a build never runs them: a program's contracts and interface, and
  the contracts and linked theorem of each library's tests.
- Each library's list of the logic's digests is one step here, and its other steps read the list, not the sources.
- A library whose code doesn't compile fails `check build`, and these steps don't see that.
- A rule attribute that `coil` doesn't know stops it. A program with `cc_deps` gets another verdict, which it doesn't know.
