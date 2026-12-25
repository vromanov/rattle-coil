# Coil

`coil` is to check Rattle libraries on Windows, without WSL and without Bazel.

**State: only `coil plan` exists.** It prints the steps that check the libraries of a project. `coil trial|build|bugs`
come next; nothing starts a checking step yet.

## Use

```
coil plan TOOLCHAIN PREFIX THREADS FOLDER...
```

| Word | Meaning |
|---|---|
| `TOOLCHAIN` | a file that names the compiler and its logic, such as `tests/toolchain.txt` |
| `PREFIX` | put before each path that a step writes, such as `out/` |
| `THREADS` | threads of a proving step |
| `FOLDER` | a library's folder below the current one, such as `crates/map`. Those that it depends on are found |

For each step it prints `step KIND LIBRARY`, then its words (`w`), inputs (`i`) and outputs (`o`).

## Parts

| Folder | What | Proofs |
|---|---|---|
| `plan/` | the order of the libraries, a circle with its names, the steps, and a check of the finished list | proved |
| `coil/` | reads `BUILD.bazel` and folders, prints | none |

What `plan` promises of every list that it gives out: each input is a source or an output of an earlier step, no file
is written twice, the libraries come each after those below it, and there are at most `6 * libraries + 4` steps. The
promises don't say that the words or the list of inputs are the ones the compiler needs: `tests/words.sh` compares
them with Bazel's.

## Build and test

In Git Bash:

```
MSYS_NO_PATHCONV=1 wsl -d Ubuntu-24.04 -u root -- bash tmp/rattle-win/build.sh   # out/coil.exe
~/.claude/skills/rattle/scripts/check build tmp/rattle-win/plan                       # the proofs
~/.claude/skills/rattle/scripts/check bugs  tmp/rattle-win/plan                       # the deliberate bugs
tests/words.sh C:/some/work/folder                                                                          # Bazel's words, 4 min
```

## Where `coil plan` differs from Bazel

- Code for the linker, lists of tests and the copy of an executable are left out: they check nothing.
- Bazel declares more actions that no step reads, so a build never runs them: a program's contracts and interface, and
  the contracts and linked theorem of each library's tests.
- Each library's list of the logic's digests is one step here, and its other steps read the list, not the sources.
- A library whose code doesn't compile fails `check build`, and these steps don't see that.
- A rule attribute that `coil` doesn't know stops it. A program with `cc_deps` gets another verdict, which it doesn't know.
