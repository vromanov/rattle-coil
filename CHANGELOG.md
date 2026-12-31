# Changelog

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow
[Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added

- `coil trial`, `bugs` and the other commands take the crates of a checkout of Rattle itself. They read `logic`, labels such
  as `//compiler/backend/bodies:mir_library`, and sources that a rule writes. A crate whose `logic` lacks a library that it or
  a crate below takes is refused, and so is a checkout whose library or logic isn't the toolchain's.

### Changed

- `coil plan` and `coil plan-trial` take the folders of libraries, as every other command does. They wanted three more
  words, one of them a file that the help called a toolchain.
- A step's program runs in a less privileged AppContainer, which doesn't see what Windows opens to every container.
- Coil's proved libraries lie in `crates/`: `coil all crates` in a checkout proves them all.
- A pull request here is merged only after its checks, which now run the tests that need no real prover too.
- The toolchain's `antt.dll` has 19 commits of [rattle-foundation](https://github.com/rattle-foundation/rattle). `grind`,
  `cc` and `omega` prove more goals, and seven made-up texts that were read otherwise than written are refused. The
  [fork's changelog](https://github.com/vromanov/rattle-windows/blob/main/CHANGELOG.md) names them.

### Fixed

- A kept answer is taken only as it was written: its file begins with the SHA-256 of the rest. Before, any file in its
  place gave the exit code 0, also an empty one, as a power cut can leave. An answer that is taken is no longer written
  again, only dated anew.
- A verdict whose list of conditions is in words that Coil doesn't know, or is empty, is said to be conditional. It was
  "the whole crate is proved".
- `exe --proved` refuses every `cfg` that picks by the target. It let `not(windows)`, `any(unix, ..)`, `target_env`,
  `target_vendor` and a condition over several lines pass, and the program for Windows took the branch for Linux.
- A changed pool of `coil all` drops the kept answers, as every other source of Coil does.
- A folder that isn't there is named as such. It was "Windows error 2".
- A home on another drive than the toolchain is named, with the two ways out. It was "linking ... failed, Windows error 17".
- `coil all` refuses a folder without libraries. Beside other folders it was left out without a word, and the run ended
  well.
- `prepare` takes a toolchain with a file `name` into use only when that file is gone, as docs/commands.md says.

## [0.1.0] - 2026-12-28

The first version that others can use.

### Added

- `trial`, `build`, `bugs` and `all`: proofs of Rattle libraries on Windows, without WSL, Bazel or Docker.
- `new`, `promises`, `lazy`, `needless` and `find`: a first crate, and help to find what a promise or a proof lacks.
- `look`, `examples`, `docs` and `show`: what the standard library promises and how it is written.
- `exe`, `run` and `extremes`: Windows programs.
- `exe --proved`: a Windows program that is written only if each of its functions has the machine code of the proved
  Linux program, and `same`, which asks that of two programs.
- `new --extremes`: the program that `extremes` runs, and the library `probe` that measures for it.
- `docs` names Coil's commands, and reads a long document by its headings.
- A file with CR LF line ends is refused before anything is proved, with the cure.
- `examples/longest`: a small program with a proved library.
- `examples/luhn`: a proved library, a proved program that prints, and the `.exe` with the proved code.
- `coil new --program` makes a proved program that prints, to replace.
- `trial --cost`: the declarations whose check takes most steps, with an `antt.dll` that reports them.
- Proofs that an earlier run of a library found are checked by the kernel again in place of a search.
- `trial` and `bugs` say at which values a refuted goal fails.
- What the prover said of each copy with planted bugs is kept: a new `coil` starts no prover for the same call.
- `trial`, `build` and `all` say it when a verdict is less than it reads for Windows: a library that names Windows
  alone, and a `cfg` on the target in a `.rs` file.
- `lay`, `prepare` and `authors`: a toolchain built from its sources.
- `dll` and `rattle`: `antt.dll` and `rattle.exe` built on Windows from a fork of the port, the same bytes from any
  folder, with a map of the functions of `rattle.exe`.
- Kept answers: the same question is answered at once, also after a change that can't alter the answer, and after
  the toolchain is copied or moved. `bugs` keeps each refused bug too: after a change inside one function only its
  bugs run again.
- `all` proves all its libraries together, several programs at once: the steps of their builds, their healthy trials
  and their planted bugs. One limit of programs holds for the whole computer.
- A proved toolchain can be copied to another computer: it is checked there file by file, and proves nothing again.
- A run says what it waits for, also below `all`, and gives up after a limit that `COIL_WAIT_SECONDS` can change.
- Old states are deleted after the answer, by a process that gives way to everything else.
- A note, once a day at most, when the home lies on a drive with clusters over 64 KB, and `docs/dev-drive.md` with a
  script that makes a Dev Drive. Both are in the zip of a release.
- The Apache License 2.0.
- The folder `licenses` of a release, made from the sources by `release/licenses.py`.
- `coil version` and `coil help`.
