# rattle-coil

`coil` proves libraries and builds programs written in Rattle, on Windows, without WSL, Bazel or Docker.

[Rattle](https://github.com/anthropics/rattle) is a Rust-like language. A function states **promises** about what it
does, and the build proves them for every input, or fails. The command is `coil`. The repository is `rattle-coil`.

## What it looks like

A function promises to count the line ends of a text. Break it so that it counts carriage returns, and the build
says which statement doesn't hold:

```
> coil trial lines
error: `count` has goals that its tactic doesn't prove
 --> crates/lines/src/lib.rt:9:1
    goal loop-byte-preserved, line 16 : ...
```

Put it right again, and it is proved:

```
> coil build lines
verdict: the whole crate is proved
```

## What you can do with it

| You want to | Command |
|---|---|
| start a library that already passes | `coil new FOLDER` |
| start a program that already passes | `coil new --program FOLDER` |
| see in seconds what isn't proved yet | `coil trial FOLDER` |
| prove a library, with all that it uses | `coil build FOLDER` |
| check that the promises refuse wrong code | `coil bugs FOLDER` |
| find a function that promises too little | `coil promises FOLDER`, `coil lazy FOLDER` |
| close an open goal with a lemma that exists | `coil find FOLDER` |
| make a Windows program | `coil exe CRATE FILE.exe` |
| make it with the machine code that was proved | `coil exe CRATE FILE.exe --proved` |
| check everything that changed, at once | `coil all FOLDER...` |

## Get started

You need:

- Windows 11, 64-bit,
- 16 GB of memory,
- disk for the toolchain and its proofs, about 5 GB of contents, and up to 40 GB for what `coil` keeps. A disk with large
  clusters takes more for the same files: with clusters of 1 MiB the proofs alone take 10 GB.

### Get `coil`

**There is no release yet.** A release will be one file, `coil-X.Y.Z-windows-x64.zip`, with `coil.exe`, the toolchain,
the proved standard library and the folder `licenses`, and its checksum in `SHA256SUMS`. Until then you need a copy of
`coil.exe` to [build it from source](docs/toolchain.md), so today only people who have one can go on.

The program is not signed. At the first start of a downloaded copy, Windows SmartScreen shows **Windows protected
your PC**, with an unknown publisher. Before you go on, check that the file is the released one:

```
Get-FileHash .\coil-X.Y.Z-windows-x64.zip -Algorithm SHA256
```

The 64 characters under `Hash` have to be those in the line of `SHA256SUMS` with the same file name. Upper and
lower case don't matter. If they match, choose **More info**, then **Run anyway**. If they don't, delete the file.

Unpack the zip into a folder that you can write to, not below `Program Files`: `coil` keeps its work there. The
folder's own path can have 80 characters at most: `coil` writes longer paths below it, and Windows ends a path at 260.
In a folder with a longer path `coil` says so and proves nothing.

### Tell it where to work

Put the folder of `coil.exe` on your `PATH`. All that `coil` writes lies in its home: the folder of `coil.exe` if a
toolchain lies there, else `%LOCALAPPDATA%\coil`. The variable `COIL_HOME` names another one.

`coil` takes the toolchain that `COIL_TOOLCHAIN` names. Without it, it takes the one that `coil prepare` last took
into use, or else the folder `toolchain` in the home. `coil` without words prints the home and the toolchain.

After unpacking, run `coil prepare` once. It proves nothing: it reads the proofs that came with the zip, and writes
one file of 1.2 GB from them, which makes each check quicker. It takes about half a minute.

### The first proof

In an empty folder:

```
> coil new lines
lines/BUILD.bazel
lines/bugs.toml
lines/proofs/Invariants.antt
lines/proofs/Lib.antt
lines/specs/Lib.antt
lines/src/lib.rt
lines/.gitattributes
steps/BUILD.bazel
steps/bugs.toml
steps/proofs/Invariants.antt
steps/proofs/Lib.antt
steps/src/lib.rt
steps/.gitattributes
> coil trial lines
lines passes its trial. Only a build checks the rest, and gives a verdict.
> coil build lines
verdict: the whole crate is proved
```

The first build took under a minute. A toolchain that was never used proves the standard library first, once, which
takes about 7 minutes and needs about 12 GB of free memory. `coil prepare` does the same ahead of time in about
4 minutes, on a computer with 32 processors and the memory for it.

[A first program](docs/first-program.md) goes on from here to a proved line counter and its `.exe`.
[examples/luhn](examples/luhn) is a proved library and a proved program that prints what it says, down to the `.exe`
with the proved code. [examples/longest](examples/longest) is a program that reads a file: its proved library, its
test and its worst inputs.

## How to use it

| To | Read |
|---|---|
| write a program from an empty folder | [a first program](docs/first-program.md) |
| see each command, its options and what it writes | [the commands](docs/commands.md) |
| decide what to promise | [promises](skill/references/promises.md), [practices](skill/references/practices.md) |
| close a goal that stays open | [proofs](skill/references/proofs.md) |
| let a coding agent write Rattle | copy the folder [`skill/`](skill/SKILL.md) to `~/.claude/skills/rattle` |
| understand a word | [glossary](docs/glossary.md) |

A trial is quick and rests on earlier runs. A build is the proof. An answer of a build that passed is kept: the same
text, `coil` and toolchain get it in 0.1 s, in each copy of a repository.

## What is proved, and what isn't

`coil` skips a step when nothing that it was made from changed. That decision is itself proved, in
[`keep`](keep/src/lib.rt):

```rust
pub fn has_to_run(made_with: &[u8], now: &[u8]) -> bool
    ensures { result ≡ false → made_with.now ≡ now.now }
    ensures { made_with.now ≡ now.now → result ≡ false }
```

`made_with` describes the step that made an output, and `now` the step that would run: the program, each word, and
the name and digest of each input. The first clause says: a step is skipped only if both are the same. The second
says: if both are the same, it is skipped. It holds for every pair, not for those that a test tried.

Also proved: the order of the steps, and that no step or file is forgotten (`plan`), and which crates a program
needs (`link`).

Not proved:

- the rest of `coil`, which reads files, starts the compiler and prints,
- that the words that `coil` gives the compiler are the right ones: a test compares them with those of Rattle's own
  build,
- any `.exe`, `coil.exe` included: see [from a proof to an .exe](docs/proof-and-exe.md),
- the compiler, the prover and Windows.

## Limits

- Windows 11, 64-bit only. Windows 10 wasn't tried.
- A proof is about the Linux build of the code. The Windows program is compiled from the same source.
- A program that calls C code gets no verdict.
- Sources need LF line ends. A clause over two lines with CR LF is refused: `carriage return (U+000D)`.
- Windows programs come from a third party's port of the compiler, whose sources nobody here has reviewed in full.
  It runs in a sandbox without network.
- `find`, `docs`, `show` and `examples` need `authors.pack` in the toolchain.
- One run at a time works on a project. A second one waits.

## Build from source and test

```
coil exe coil out/coil.exe            # coil itself
coil all judge keep link plan same table examples/luhn   # the proof and the planted bugs of its libraries
```

[The toolchain](docs/toolchain.md) says how to make a toolchain from the sources.

## Help, contributing, license

- Questions, bugs and ideas: open an issue, with what `coil version` prints. Maintained by
  [@vromanov](https://github.com/vromanov).
- [CONTRIBUTING.md](CONTRIBUTING.md), [code of conduct](CODE_OF_CONDUCT.md), [security](SECURITY.md).
- [Apache License 2.0](LICENSE).

## The other repositories

- [rattle-base](https://github.com/vromanov/rattle-base): proved libraries for any program.
- [rattle-gui](https://github.com/vromanov/rattle-gui): an engine for windows with proved parts.
- [gui-hands](https://github.com/vromanov/gui-hands): works a window without a person, for tests.
- [diskmap](https://github.com/vromanov/diskmap): a program that shows what fills a disk.
- [rattle-windows](https://github.com/vromanov/rattle-windows): the Rattle prover and compiler for Windows.
- [langbench](https://github.com/vromanov/langbench): the same tasks in several languages, timed.
