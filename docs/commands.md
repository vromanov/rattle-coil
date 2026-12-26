# Coil

`coil` checks Rattle libraries on Windows, without WSL and without Bazel.

**State: `coil trial`, `coil build`, `coil bugs`, `coil all` and `coil plan` work.**

## Where it is

The build for its users is `coil/coil.exe`. It works from any folder, with no environment variable: it takes the
toolchain that `coil/current` names (see [a new toolchain](#a-new-toolchain)). `coil` with no words says where its
home and its toolchain are.

It is built by `coil exe coil NEW.exe` in the root of this repository. `coil/coil.exe` is replaced only as a whole, by a build that passed the tests.

## Use

```
coil new FOLDER                                 # a new library that passes, with `steps` beside it
coil promises FOLDER                            # which functions lack a promise that all code keeps
coil look WORD...                               # what a function promises, and lemmas with the word
coil examples PATTERN...                        # how the authors write something: lines that a regular expression finds
coil show FILE:FROM-TO...                       # lines of a file that `look` or a document named
coil docs [NAME...]                             # the documents about the language
coil needless FOLDER [--lemmas] [--write FOLDER] # hand proofs and lemmas that Rattle does not need
coil find FOLDER [GOAL...]                      # a library lemma or a ready set that closes an open goal
coil run CRATE[:NAME] [WORD...]                 # builds the program as `exe` does, which checks no proof, and runs it with 3 GB
coil extremes CRATE[:NAME]                      # its cases on 1,000 to 1,000,000 items: crashes and growth of time and memory
coil lazy FOLDER [FUNCTION...] [--full]         # whether a contract lets a lazy answer pass
coil trial FOLDER [--full]                      # the open goals of one library, as `check trial` shows them
coil build FOLDER [--full] [--again]            # the verdict of a library or a program, as `check build` says it
coil lay LINES PORT PROGRAMS                    # a new toolchain, in a folder of its own
coil prepare [TOOLCHAIN] [--full]               # proves what all projects share, then takes that toolchain into use
coil authors PORT TOOLCHAIN                     # writes `authors.pack` alone into a toolchain
coil bugs FOLDER [NAME...] [--full] [--again]   # which bugs of `bugs.toml` a trial refuses, as `check bugs` says
coil all FOLDER... [--full] [--again]           # build and bugs of each library, one summary
coil plan TOOLCHAIN PREFIX THREADS FOLDER...    # the steps that `check build` needs, printed
coil plan-trial TOOLCHAIN PREFIX THREADS FOLDER # the steps of a trial, printed
```

`coil trial` ends with 0 if the library passes, with 1 if it doesn't, and with 2 if `coil` can't tell. A passing trial is
no verdict: only a build checks the rest.

`coil build` runs each step that checks the library and all below it, with their tests. For a program the last step is
the verdict. It says `verdict: the whole crate is proved`, or `verdict: proved, if these hold` with the list, in the
words of `check build`. It ends with 0 if it says so, with 1 if a step refuses, and with 2 if `coil` can't tell.

A program whose rule says `proved = False` is only compiled, for Windows: `coil build` says `verdict: nothing is
proved` and ends with 1, and `coil all` counts it apart, not as a fault. `coil trial` refuses it.

A program that calls foreign code is built with its C stand-in and run, with no verdict: see [exe.md](exe.md).

`coil bugs` ends with 0 if each bug is refused. It checks the healthy library first, and stops if that doesn't pass.
Each bug goes into a copy of the library in a stage of its own, with the healthy library's cache of AnTT, so only the
library's trial runs again. Four run at once, on eight processors and with 16 GB together. Neither the project nor what
the state keeps of the healthy library changes.

A bug's cache names the compiled modules of the healthy one (`theorem.cache/**/*.oantt`, but not below `carried`) instead
of holding copies: AnTT writes such a file whole and renames it into place. All that it writes in place is copied. The
healthy cache's digest is taken before and after all bugs: if it changed, the cache is deleted and there is no answer.

`coil look` also searches the libraries of the current folder, or those beside the crate that it is, and those that
`crates.paths` there lists. `docs` and `show` read `authors.pack` of the toolchain, which `coil lay` writes: documents,
tests and examples in one file. It lies outside `external`, so it changes the key of no proof. `coil authors` adds or renews it in a toolchain that is laid out.

`needless` and `find` try copies of the library, four at once, as `bugs` does. The project never changes.
`needless --write FOLDER` writes the files without the needless proofs into that folder.

| Name | Meaning |
|---|---|
| `FOLDER` | a library's folder below the current one, such as `crates/map`. Those that it depends on are found |
| `TOOLCHAIN` | a file that names the compiler and its logic, such as `tests/toolchain.txt` |
| `PREFIX` | put before each path that a step writes, such as `out/` |
| `THREADS` | threads of a proving step |
| `COIL_HOME` | the folder of all that `coil` writes. Without it: `coil` |
| `COIL_TOOLCHAIN` | the folder with the compiler, the logic and `toolchain.txt`. Without it: the one that `current` in `COIL_HOME` names, else `toolchain` there. `coil lay` makes one, see [tools.md](tools.md) |
| `COIL_STATE` | the folder that keeps outputs and AnTT's cache. Without it: `states/<hash of the project folder>` in `COIL_HOME` |
| `COIL_SHARED` | the folder with what all projects share. Without it: `proved` in the toolchain's folder. It has to be on the toolchain's disk |
| `COIL_LIMIT_GB` | what all states may take, in GB of 10⁹ bytes. Without it: 10 |
| `COIL_DAYS` | a state that no run used for so many days is deleted. Without it: 14 |
| `COIL_TIMES` | set it, and each phase and step prints its seconds. They are written to `logs/times.log` of the state either way |

## Kept answers

A `build`, `bugs`, `lazy`, `needless` or `find` that came out as wanted is kept, and the next run with the same question gives it at once, in about
0.1 s. Its last line says `Known since DATE`. `--again` checks anew. A trial's answer is never kept, nor that of
`needless --write`. For `needless` the question also has the `specs` and `proofs` of the crates beside, and for `find`
the authors' pack.

The question is the command and its words, `coil.exe`, the toolchain (name, size, time and number of each file), and
each file of the library and of all below it: `src`, `specs`, `lemmas`, `proofs`, `BUILD.bazel`, and for `bugs` also
`bugs.toml`. Files count by their path below the folder that holds the libraries, so each worktree asks the same
question. An answer is kept only if the files and their copies in the state still give that question when the run ends.
An error or a refusal is never kept. The answers lie in `answers` of `COIL_HOME`, and one that no run asked for in 30
days is deleted.

`coil all` takes libraries, or folders that hold them. It runs `build` and, with a `bugs.toml`, `bugs` of each, one
after the other, prints a line for each and a summary, prints what isn't as wanted whole, and ends with 1 then.

`tests/answers.py` changes a byte, a proof two libraries below, a file name, the line ends and a file in the middle of a
run, and checks that each asks again.

## Crates in other folders

`//crates/NAME` is the folder NAME beside the crate that names it, or a folder NAME in one of the folders that the file
`crates.paths` lists. That file lies in the folder that holds the crate: one path a line, from that folder, and `#` begins
a comment. A name in two places is an error that names both. A crate found elsewhere looks for its own from there.
`trial`, `build`, `bugs`, `all`, `exe` and `plan` follow it, as the lab's `check` does. A kept answer has each file by
its path from NAME on, so it doesn't matter where the crates lie.

## Where coil writes

All of it lies in `coil`: the toolchain, what all projects share, and the states. A step's program gets folders of
its stage as its temporary and local folders.

One thing is on `C:`: the profile of the container, `%LOCALAPPDATA%\Packages\coil.prover` (4 KB) and its keys in the
registry. Windows starts a program in a container only if the container has one. It is made once.

On a disk with large clusters each small file takes one of them: with 1 MB clusters the toolchain's 146 MB take 4.3 GB.

## No answer

A step can fail for a reason that says nothing of the library: a damaged or stale file, a program that was ended or had
too little memory. `coil` knows these by the exit code, which is neither 0 nor 1, or by the message, and calls none of
them a refusal. `trial` and `build` end with 2. In `bugs` such a bug is `unknown: no answer, run it again`, it doesn't
count as refused, and `coil` ends with 2 and names the bugs to run again. The next run reads every file anew, so a
damaged output is found and its step runs again. `check` of the lab calls such a bug `broken`.

Two runs with one state take turns: the second says that it waits.

`tests/noanswer.py` damages an interface and ends a prover.

## What all projects share

The check of the logic and the standard library's steps read the toolchain alone. So they are done once for each
toolchain, in `proved/<key>` of the toolchain's folder, and every project and state takes them. The key is made from the
name and digest of each file of the toolchain.

- Run `coil prepare` after you lay out a toolchain: it proves all of this from nothing, so that no first check waits.
  `coil exe` doesn't: it asks for `coil prepare`.
- One prepare of a toolchain runs at a time, and `coil exe` waits for it. A second `coil prepare` of a prepared
  toolchain says so and does nothing.
- The rules are those of every step: a record with the digests of its inputs, and each output read anew by a build.
- Of two runs at once, one proves and the other waits for it. A run that is killed leaves no record of the step that it
  was at, so the step runs again.
- The container may only read it: the grant is to a capability that each of `coil`'s programs has.
- A new toolchain has another key. The old one's part stays until the limit deletes it by age.

`tests/shared.py` tries two runs at once, a killed one and the rights.

## A new toolchain

A toolchain that others use is never changed. `coil lay LINES PORT PROGRAMS` puts a new one into
`toolchains/<digest of its files>` of Coil's home, and `coil prepare FOLDER` proves what it shares. Only when that ended
well, `current` in the home names it, replaced whole by a rename. So a failed or a half done prepare changes nothing for
anyone.

A run reads `current` once, at its start, and holds that folder until it ends: `coil all` and what it starts keep to
one. After a prepare, the prepared toolchains that are older than the one in use and the one before it are deleted,
unless a run holds them. `tests/chosen.py` lays and prepares one while trials run.

## The pack

**On** (`IS_USED` in `coil/src/pack.rt`). It needs a `rattle.exe` and an `antt.dll` that read packs.

`coil prepare` packs what a project's trial reads below `external`, of the toolchain's files and of the shared ones,
into `pack/external.pack` of the shared part, so that a prover can map one file instead of opening thousands. A trial
gets it, and its stage leaves those files out. The other steps, and each build, read the disk. The format is at the head
of `coil/src/pack.rt`. Beside it, `external.pack.kept` has its digest, size, time and number.
`tests/pack.py` reads the pack by the format alone and compares each file, and `tests/packed.py` runs a trial with it.

## What a state keeps

- A state belongs to one project folder, so two worktrees have their own. With one `COIL_STATE` for both, each run finds
  the other's text: it takes the kept outputs of its own, or runs its steps again.
- Of each step of a library of the project, the outputs of its last 4 texts are kept. Going back to one of them, as
  `git switch` does, runs no step.
- A new `rattle.exe` or `antt.dll` empties the state: every step of the project runs again, and no output, cache, stage
  or grant of the old one stays.

## What a build takes over

A step is skipped only if its record says that nothing changed. The record holds the digests of the compiler and of each
input, all words, and the digest of each file that the step wrote. So a build takes an output of an earlier run, be it a
trial, a build or bugs, only while it holds what its step wrote. A build reads each of these files anew. A trial trusts
their size and time of last write. No build reads a trial's cache of AnTT.

The records are trusted: only `coil` writes them, and the container can't. Someone with your rights who changes both an
output and its record is not caught.

`tests/planted.py` changes outputs, keeps their size and time, and checks that none is believed.

## The limit of the states

The states and the shared parts take at most 10 GB in all, and one that no run used for 14 days is deleted. `coil` looks after each build
that ran a step, and otherwise once a day. It deletes the states used longest ago first, and says each, with its project and size.

- A file counts once, however many names it has. The toolchain's files don't count: a stage only names them.
- The state of the run stays, and so does one that another run holds.
- If the state of the run alone is over the limit, its stages of other libraries and its earlier outputs go. What a
  build rests on stays, and `coil` says how much that is.
- With `COIL_STATE`, only that state is looked at, and nothing beside it.

The shared part takes about 3 GB. A state of a project with 34 libraries and programs takes about 1 GB.

`tests/tidy.py` tries this on made-up states in a scratch folder.

## The object-code step is left out

`check build` of a library also compiles it to object code, with `rattle object -O3`. `coil` doesn't: no proof rests on
that code. A program is compiled whole by its verdict step, which `coil` runs.

The step can still refuse a library. By the compiler's sources it does so for a type that is too large or nests too
deeply, and for code that is too large. I found no library that the other steps take and it refuses. The lab built each
of these, with the object step:

| Library | `check build` | `coil build` |
|---|---|---|
| an array of 1 GiB or of 1 TiB on the stack, also of a generic type | proved | proved |
| an array of 2⁷⁰ bytes behind a reference | proved | proved |
| a generic function that calls itself with a type twice as large | proved | proved |
| a static that holds a `dyn` or a generic function | proved | proved |
| two functions with one `no_mangle` name | proved | proved |
| `[u8; 1 << 40]` in a struct, `static` of `[u8; 1 << 33]` | refused by the theorem step | refused by it, in the same words |

If there is such a library, `coil` says `proved` where `check build` fails. No program can use the part that fails: its
verdict would compile it.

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
| read | the toolchain | granted once to the container, stays |
| read | the shared part | granted once to `coil`'s capability, while it is empty, stays |
| change | the stages | granted once to each, to the state's capability, while it is empty, stays |
| anything | the project, the store's `crates/` | never |

All runs have one container, `coil.prover`. Each program has two capabilities of `coil`'s own: one reads the shared
part, and one, made from the state's folder, changes that state's stages. So a program of one project can't change what
another's keeps. A second name in a stage keeps the rights of the file: what is shared or of the toolchain is read only.
The rights stay until `icacls FOLDER /remove:g *SID /t`, and go with a deleted state.

A folder of AnTT's outputs has to tell upper from lower case. Windows sets that only for someone who has full control of
the folder, so `coil` grants it to you where your disk gives less.

## Build and test

In Git Bash:

```
coil exe coil out/coil.exe
~/.claude/skills/rattle/scripts/check build tmp/rattle-win/plan                       # the proofs
~/.claude/skills/rattle/scripts/check bugs  tmp/rattle-win/plan                       # the deliberate bugs
tests/words.sh C:/some/work/folder                                             # Bazel's words, 4 min
py -I tests/forgets.py C:/some/new/folder C:/some/work/folder/root             # a forgetful builder is refused, 4 min
py -I tests/edits.py out/coil.exe SCRATCH STATE TOOLCHAIN [BASH CHECK]         # each edit is seen, as the lab sees it
py -I tests/planted.py out/coil.exe SCRATCH STATE TOOLCHAIN                    # no changed output is believed
py -I tests/tidy.py out/coil.exe SCRATCH EMPTY TOOLCHAIN                       # the limit of the states
py -I tests/shared.py out/coil.exe SCRATCH EMPTY TOOLCHAIN                     # what all projects share
py -I tests/noanswer.py out/coil.exe SCRATCH EMPTY TOOLCHAIN                   # a lost answer is never a refusal
py -I tests/twins.py out/coil.exe SCRATCH EMPTY TOOLCHAIN                      # no file is changed by a second name
py -I tests/answers.py out/coil.exe SCRATCH EMPTY TOOLCHAIN                    # a kept answer is of its text alone
py -I tests/apart.py out/coil.exe SCRATCH TOOLCHAIN                           # crates in other folders, 2 min
py -I tests/pack.py out/coil.exe SCRATCH EMPTY TOOLCHAIN                       # the pack, 10 min, only with it on
```

`keep/` is checked as `plan/` is.

## Where `coil` differs from Bazel

- Code for the linker, lists of tests and the copy of an executable are left out: they check nothing.
- Bazel declares more actions that no step reads, so a build never runs them: a program's contracts and interface, and
  the contracts and linked theorem of each library's tests.
- Each library's list of the logic's digests is one step here, and its other steps read the list, not the sources.
- The object-code step of a library is left out, as said above.
- A rule attribute that `coil` doesn't know stops it. A program with `cc_deps` gets another verdict, which it doesn't know.
