# Coil

Coil proves Rattle libraries and builds Windows programs on Windows, without WSL, Bazel or Docker.
This is the main repository: it says how to check, how to prove without doing anything twice, and how all of it stays fast.

## The first proved library

```
coil/coil.exe trial work/rattle/lines             # the open goals, a few seconds
coil/coil.exe build work/rattle/lines             # the verdict
coil/coil.exe exe work/rattle/lines_exe lines.exe # the Windows program
```

[skill/references/new-program.md](skill/references/new-program.md) writes this program from an empty folder, with every file. A person or an agent who
did it for the first time needed about 6 minutes.

A computer without Coil needs a toolchain first: [docs/tools.md](docs/tools.md).

## Where to read

| Question | Read |
|---|---|
| What do I promise, and how do I write it? | [promises.md](skill/references/promises.md), [practices.md](skill/references/practices.md) |
| A goal stays open | [proofs.md](skill/references/proofs.md) |
| What does each command do, what does it keep, where does it write? | [docs/commands.md](docs/commands.md) |
| How is the `.exe` made? | [docs/exe.md](docs/exe.md) |
| What is the proof of a program worth on Windows? | [docs/proof-to-exe.md](docs/proof-to-exe.md) |
| What is next, and what was decided? | [docs/todo.md](docs/todo.md), [docs/handoff.md](docs/handoff.md) |

## Nothing is proved twice

1. **Rattle goes first.** `trial` tries every goal. A proof by hand is only for what it leaves open, and `check needless` finds those that it doesn't need any more.
2. **What was proved helps the next proof.** A lemma goes into the rule set of its library, a set that others need into `specs/Lemmas.antt`, and a fact that
   two goals need into the body, with `prove!`.
3. **An answer is kept.** The same text, tool and compiler give the known answer in 0.1 s, in each copy of a repository.
4. **The standard library is proved once** for a toolchain, by `coil prepare`.

## The repositories

| Repository | Holds | Uses |
|---|---|---|
| `rattle-coil` | this one: the checks, the builds, the skill for agents | |
| `rattle-base` | proved libraries for any program: lists of words, buffers, sorting, searching, counting steps | |
| `rattle-gui` | the engine for windows: layout, drawing, animation, controls | `rattle-base` |
| `gui-hands` | works a window without a person, compares pictures, measures | `rattle-base` |
| `diskmap` | the disk map, a program on all of these | the three above |
| `rattle-windows` | the prover and the compiler for Windows, as changes to sources that aren't ours | |
| `langbench` | the same tasks in several languages, timed | |

They lie beside each other in one folder. A library names another as `//crates/NAME`. If it isn't beside, the file `rattle/crates.paths` says in which
other folder to look, one path a line. A name that stands in two places is an error.

## Rules

- "Proved" is said only after `build`, and with the promise it is about.
- `coil` writes only below `coil`. No check reads or writes the user's drive as a whole.
- A finding goes into the skill at once, in the same change as the work.
