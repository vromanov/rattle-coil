# Contributing

Thank you for looking. A contribution is under the [Apache License 2.0](LICENSE), the license of the repository, as
its section 5 says. There is no other agreement to sign. Everyone who takes part follows the
[code of conduct](CODE_OF_CONDUCT.md).

For a bug or an idea, open an issue. For a change larger than a fix, open the issue first, so that we agree on what
it has to do.

## Build and check

You need a `coil.exe` to build `coil`, see [the toolchain](docs/toolchain.md). In the root of the repository:

```
coil exe coil out/coil.exe     # the changed coil
coil all crates examples/luhn  # the proof and the planted bugs of its libraries
```

While you work, `coil all ... --sample` is the quicker check: every library is built, and the bugs run of the libraries
alone whose `bugs.toml` begins with `sample = true`. A pull request and a release take the whole `all`.

What decides lies in `crates`, the proved libraries. `coil` itself starts programs and moves files. The file
`crates.paths` tells `coil` where the libraries are.

The tests try `out/coil.exe` on folders that they make. They need Python. `SCRATCH` is a folder for their files,
`EMPTY` one that doesn't exist yet, and `CRATES` the folder `crates` of rattle-base.
`TOOLCHAIN` is a proved toolchain of the tests' own, with its shared part, never the installed one: every test refuses
that. A test's `coil` that stands, or that writes there, stops or spoils every run that shares it. A run by hand of a
`coil` that you changed takes its own `COIL_SHARED` for the same reason.

```
py -I tests/answers.py out/coil.exe SCRATCH EMPTY TOOLCHAIN     # a kept answer is of its text alone
py -I tests/kept_compiled.py out/coil.exe SCRATCH NEW TOOLCHAIN OTHER  # a build without a verdict, kept
py -I tests/key.py out/coil.exe PROJECT EMPTY TOOLCHAIN         # which changes of coil drop the kept answers
py -I tests/logic.py out/coil.exe PROJECT EMPTY TOOLCHAIN       # new digests of the logic drop a trial's cache
py -I tests/place.py out/coil.exe PROJECT EMPTY TOOLCHAIN       # a toolchain at a new place, two first runs at once
py -I tests/shared.py out/coil.exe EMPTY TOOLCHAIN               # what all projects share
py -I tests/noanswer.py out/coil.exe SCRATCH EMPTY TOOLCHAIN    # a lost answer is never a refusal
py -I tests/kept_bugs.py out/coil.exe EMPTY TOOLCHAIN           # which planted bugs run again after a change
py -I tests/closed_bodies.py out/coil.exe EMPTY TOOLCHAIN       # no goal reads another function's body
py -I tests/twins.py out/coil.exe EMPTY TOOLCHAIN                # no file is changed by a second name
py -I tests/few_files.py out/coil.exe EMPTY TOOLCHAIN           # a state that holds less still answers right
py -I tests/tidy.py out/coil.exe SCRATCH EMPTY TOOLCHAIN        # the limit of what is kept
sh tests/kept_searches.sh out/coil.exe EMPTY                    # when lazy, needless and find give a kept answer
py -I tests/chosen.py out/coil.exe PROJECT EMPTY TOOLCHAIN PORT PROGRAMS   # a new toolchain beside the one in use
py -I tests/edits.py out/coil.exe PROJECT EMPTY TOOLCHAIN        # a build sees each edit
py -I tests/first_user.py out/coil.exe EMPTY TOOLCHAIN           # what a first user meets
py -I tests/target_note.py out/coil.exe EMPTY TOOLCHAIN          # a verdict says what isn't proved for Windows
py -I tests/forgets.py out/coil.exe EMPTY TOOLCHAIN CRATES       # a plan that forgets a step is refused
py -I tests/sample.py out/coil.exe NEW TOOLCHAIN                 # `all --sample` runs the marked bugs alone
py -I tests/container.py out/coil.exe EMPTY TOOLCHAIN            # runs at once start their programs, none fails
py -I tests/damaged.py out/coil.exe EMPTY TOOLCHAIN              # a damaged file is no answer
py -I tests/checkout.py out/coil.exe NEW                        # a crate of Rattle's own repository, and its logic
py -I tests/plan.py out/coil.exe EMPTY TOOLCHAIN                 # `plan` takes the folders that all commands take
py -I tests/licenses.py SCRATCH                                  # a release's missing license is named
py -I tests/archive.py EMPTY                                     # what the zip of a release holds
py -I tests/misfit.py out/coil.exe SCRATCH NEW TOOLCHAIN         # a fault of bugs.toml is told first
py -I tests/rerun.py out/coil.exe NEW TOOLCHAIN                  # `all` reruns only what can pass
py -I tests/held.py out/coil.exe SCRATCH NEW TOOLCHAIN          # a file held for a moment is waited for
py -I tests/waits.py out/coil.exe EMPTY TOOLCHAIN                # every wait is said, and ends
py -I tests/stages.py out/coil.exe EMPTY TOOLCHAIN               # a step sees its inputs alone in a shared stage
py -I tests/sweep.py out/coil.exe EMPTY TOOLCHAIN                # no run waits for the clean-up
py -I tests/blocked.py out/coil.exe EMPTY TOOLCHAIN SHARED       # a run that nobody reads holds up no other
py -I tests/two_drives.py out/coil.exe TOOLCHAIN EMPTY_ON_ANOTHER_DRIVE  # home and toolchain on two drives
py -I tests/drive.py out/coil.exe EMPTY [EMPTY_ON_LARGE_CLUSTERS] # the note of a drive with large clusters
py -I tests/beside.py out/coil.exe SCRATCH NEW TOOLCHAIN         # side by side, within the computer's limit
py -I tests/pool.py out/coil.exe NEW TOOLCHAIN                   # no false verdict from the pool of `all`
py -I tests/threads.py out/coil.exe NEW TOOLCHAIN                # what the pool does on threads changes nothing that is said
py -I tests/digests.py out/coil.exe NEW TOOLCHAIN                # a step's record names the logic as its list does
```

The two `sh` tests take the toolchain that `coil` takes. `PROJECT` is a folder with the library `words` of
[rattle-base](https://github.com/vromanov/rattle-base). `PORT` and `PROGRAMS` are what
[`coil lay`](docs/toolchain.md) takes.

### A new toolchain

Before a new toolchain is taken as `current`, one command runs the tests that ask the real prover:

```
py -I tests/real.py out/coil.exe TOOLCHAIN SCRATCH CRATES
```

It prints at most 20 lines, with what failed and the time of each test. Here `CRATES` is the folder `crates` of the disk
map, whose `crates.paths` names the other crates: some tests need both. `--other` and `--port` add the two tests that
need a second toolchain or the port. TOOLCHAIN is only read by the tests that would change it: they get a copy.

### Without the real prover

For the tests that `tests/run.py` lists, a stand-in can take the place of `rattle.exe`. It gives back what the real one
answered, from `tests/replay/records`, and proves nothing. Its test toolchain is small, under 1 MB, so what thousands
of files, long lists and long paths can break shows only with a real toolchain: `pool.py` on one.
One test takes three commands:

```
coil exe tests/replay out/replay.exe                              # the stand-in
py -I tests/replay.py make out/replay.exe TOOLCHAIN NEW           # a test toolchain around it, in a new folder
py -I tests/pool.py out/coil.exe SCRATCH NEW                     # the test, on that toolchain
```

`py -I tests/run.py out/coil.exe out/replay.exe TOOLCHAIN SCRATCH` runs all such tests side by side.
`closed_bodies.py` asks the prover itself what a goal reads, so it has no records and needs the real one.
Two faults can pass on the stand-in, so after a change of what they touch, run the test on a real toolchain:

- a program that a killed run leaves behind (`few_files.py`): the small stand-in starts too fast to be caught,
- a build that reads a trial's damaged cache (`pool.py`): a recorded answer doesn't depend on any cache.

"No record of this call" means that the call differs from every recorded one: its words, or a file of a library.
"Names other library files than the recorded one" means that `coil` drops, doubles or adds a file of a library.
After such a change that you meant, record the test again through the real prover, and commit the records:

```
py -I tests/replay.py make out/replay.exe TOOLCHAIN NEW --record  # the real prover, watched
py -I tests/pool.py out/coil.exe SCRATCH NEW
py -I tests/replay.py keep NEW                                    # its records go into tests/replay/records
```

## Rules

- Say "proved" only after `coil build`, and name the promise. A library that builds can still have a wrong
  contract: only a program that uses it shows that.
- What decides belongs into a proved library. The program around it reads, calls and prints.
- A change that alters an answer, such as a verdict or a refusal, comes with a test that shows it.
- A source that can't decide a verdict may say `//! Not part of the key of kept answers: nothing here may decide a
  verdict.` at the start of one of its first lines. Look at who calls it, not at its name. If unsure, leave it out: that costs only time.
- No path of your computer goes into a file.

## How a promise is written

`requires` says what the caller has to know, and `ensures` what is true afterwards. Describe the whole answer: a
clause that a lazy body also meets says too little. Each new promise gets a planted bug in the crate's `bugs.toml`.
[Promises](skill/references/promises.md) lists what all code promises.

## The flow

- `main` always builds.
- Work on a short branch named `area/what`, such as `bugs/timeout`.
- The first line of a commit is `area: what it does`, in the imperative, at most 72 characters. The body says why.
- A pull request with passing checks is merged by squash, and the branch is deleted.
- Outside contributors work in a fork.

GitHub keeps this flow: no push to `main`, and no merge before the checks `crates` and `coil` have passed. The
maintainer sets that up with one command:

```
gh api repos/{owner}/{repo}/rulesets --method POST --input .github/ruleset.json
```

## A pull request needs

- `coil all crates examples/luhn` as wanted,
- for a new or changed promise, a planted bug that it refuses,
- a line in [CHANGELOG.md](CHANGELOG.md) under `Unreleased`, if a user notices the change.

## Versions and releases

Versions follow [Semantic Versioning](https://semver.org/), from `0.1.0`. A change of a command, of an exit code or
of what a verdict says is a breaking change. A release has `coil-X.Y.Z-windows-x64.zip` and `SHA256SUMS`.

The version stands in [coil/src/version.rt](coil/src/version.rt). On `main` it ends in `-dev`, so that no build between
two releases passes for one: `coil version` there says `coil 0.2.0-dev (1a2b3c4)`, the commit of the sources. A release
is one commit that takes `-dev` away, with the section of the version in `CHANGELOG.md`. Its tag is `v` and the
version. The next commit names the version to come, with `-dev` again.

A **candidate**, `X.Y.Z-rc.1`, comes first when the toolchain changed. It is a prerelease with the zip that the steps
below make, and the [release workflow](docs/workflows.md#a-release-of-coil) takes its toolchain from there.

Before each candidate, and before a release without one:

1. Build `coil` with itself: `coil exe coil out/coil.exe`, then `out/coil.exe exe coil out/release.exe`. A `coil.exe`
   in another folder than yours has no toolchain there: for this step and the next, set `COIL_TOOLCHAIN` to the one
   that `coil` without words names.
2. Run `out/release.exe all --again` once over each of the four repositories of Rattle libraries. It takes no kept
   answer, so a source that is wrongly out of the [key](docs/commands.md#kept-answers) shows here.
3. Make the folder `licenses` for the zip: `py -I release/licenses.py FORK licenses`, with the `FORK` of the
   [`coil dll`](docs/toolchain.md) that built the release's `antt.dll`. If it names a missing text, find out why.
   Don't write the text by hand.
4. Prove the release's toolchain with its own `coil`: `out/release.exe lay tests/toolchain.txt PORT PROGRAMS FOLDER`,
   then `out/release.exe prepare FOLDER`.
5. `py -I release/archive.py out/release.exe FOLDER licenses out/dist` writes the zip and its `SHA256SUMS`.
6. Try the zip as a stranger does. Unpack it into a folder whose name has a blank and letters of another script, set
   no `COIL_` variable, put no other `coil` on `PATH`, and follow the README and [a first program](docs/first-program.md).
