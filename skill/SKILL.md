---
name: rattle
description: "'напиши на раттл', Rattle, AnTT, .rt files, обещания, контракты, доказательства: write, prove, break and measure Rattle code here."
---

# Rattle

Rattle is a Rust-like language whose contracts are proved. A contract is a promise in `requires` and `ensures`.
A proof covers every input, and it covers only what the promise says.

## Commands

Before you write code, read `docs rattle` once: the authors' own guide to syntax, imports, invariants and goals (4,000 tokens).
This skill adds what to promise, how to check it on this machine, and what you can honestly say.

| Command | Shows | Time |
|---|---|---|
| `~/.claude/skills/rattle/scripts/check docs rattle` | the language. Also `errors` for a message, `lemmas`, `large` for fast code, `antt` | 1 s |
| `... new CRATE` | makes a new crate that passes, with the library `steps` beside it: a type, a loop, a change in place, `bugs.toml` | 1 s |
| `... look WORD...` | what a library function promises, such as `Vec::remove`, and lemmas with a word, such as `append` | 1 s |
| `... examples PATTERN...` | how the authors' own tests and proofs write something, such as `is_parametric` | 5 s |
| `... show FILE:FROM-TO` | lines of a file that the two before named | 1 s |
| `... promises CRATE` | which functions lack a promise that all code keeps, and which loops have no counted bound on their steps | 1 s |
| `... trial CRATE` | the open goals. The first trial of a crate folder, and one after a change below it, take 10 to 20 s, more under load | 5 s |
| `... trial CRATE --full` | what is known at each open goal | 5 s |
| `... build CRATE` | the verdict. `proved, if these hold` lists what it takes as given. The first one after a new compiler proves the standard library: up to 9 min | 20 s |
| `... exe CRATE FILE.exe` | makes the Windows program of a `rattle_binary` from the proved MIR, and compares its functions with the proved Linux program. Not for one that calls foreign code | 40 s |
| `... bugs CRATE [NAME...]` | which of the bugs in `CRATE/bugs.toml`, or of those named, are refused, which don't compile (`broken`), and which ended in an unknown way. Up to 8 at a time. 96 bugs took 70 to 280 s, by the load. After 15 min it stops, and names the bugs without an answer | 1 min |
| `... find CRATE [GOAL...]` | which lemma closes an open goal: of the crate, of the crates below, and of Rattle and AnTT. It tries the authors' sets and lemmas for each kind of code first, then lemmas by their names. It puts them into the default tactic of copies, a few at a time, and prints the lines to write into `proofs/Lib.antt`. `not found` means none of the first 192 did, not that none exists: it found one for 4 of 8 goals at random, and the other four needed a term or two or three facts. Exit 1: a goal has no lemma | 20 to 90 s, more for a large crate |
| `... lazy CRATE [FUNCTION...]` | gives each body a lazy answer, such as `false`, no change or a variant of the crate's enum, without the function's proofs. `HOLE`: `trial` passes. `refused`: the default tactic left a goal of the clause open. 3 answers took 15 s | 30 s |
| `... needless CRATE [--lemmas] [--write FOLDER]` | which hand proofs of goals Rattle doesn't need, and which lemmas nothing uses. `--lemmas` also finds the fewest lemmas for the rule set, with the line to paste: it starts from the set that the crate has, so it also names the entries that can go. A public lemma of `specs/Lemmas.antt` with no user in sight is named apart, not as unused: another repository can use it. It works on copies, and `--write` puts the slim proofs into `FOLDER`. Exit 1: something is needless | 30 s, with `--lemmas` 1 to 16 min |
| `... all FOLDER...` | `build` and `bugs` of each crate in the folder, or of each crate named: only what changed and what rests on it is checked. One summary, and what failed is printed whole | 2 s if all is known |
| `... extremes CRATE` | runs a `rattle_binary` on its worst inputs, 1,000 to 1,000,000 items: crashes, time or memory that grows too fast, memory that is kept | 30 s |
| `... run CRATE` | the output of a `rattle_binary`, for tests and timing, and its status when that isn't 0. It has 3 GB: a program that needs more swaps, and its times mean nothing | 10 s |

`CRATE` is a folder with `BUILD.bazel`, `src/`, `specs/` and `proofs/`. A path like `C:/...` works.
A crate can use the one beside it as `deps = ["//crates/NAME"]`. For one that lies in another folder, the folder that holds the
crates has a file `crates.paths`: such folders, one path a line, from that folder, and `#` begins a comment. With the file, a name in two places is an error,
and beside is a place like the listed ones. A crate found there looks for its own crates from there.
`build`, `bugs`, `lazy` and `needless` keep each answer that is as wanted: the same text, tool and compiler get it in 1 s, in each worktree, and the last
line says since when it is known. So never leave a check out to save time. `--again` checks anew.
Three checks run at a time. The first `build` after a new compiler runs alone. More of them wait, so run a long one in the background, not under `timeout`.

## What all code promises

The whole list, with how to write each and who checks it: [promises.md](references/promises.md). The short form:

1. **Pure.** What decides reads its arguments and returns a result. It changes nothing else,
   and it is as fast as a change in place. A copy made only to look pure is an error.
2. **Right.** The contract describes the whole answer. The function ends and never panics. An error changes nothing.
3. **Fast.** Each loop has a proved bound on its steps, [counted in the proof](references/practices.md#count-steps), for the worst input. No recursion over data: a loop with a fixed array,
   because Rattle checks an index and never the stack. The seconds are measured.
4. **Small.** It takes no memory, or says for what. Every list has a limit.
5. **Convenient.** Each action answers within 100 ms, can be undone, and never loses input.

## The order of work

[new-program.md](references/new-program.md) goes this way once, on a small program, with every file and what each command said.

1. Split the program into `update(state, event) -> state`, `view(state) -> picture` and a thin `main` with the IO.
2. Write the promises before the proofs. [practices.md](references/practices.md) says how to state them.
   Run `promises` until it finds no gap.
3. Run `trial` before you write any proof: Rattle tries each goal first. For a goal that stays open, run `find`: a lemma can close it.
   Write a proof by hand only for a goal that `trial` prints as open and `find` has no lemma for, never ahead of it. For those read [proofs.md](references/proofs.md).
4. Run `build`. Only its verdict counts, `trial` checks less. After a change of a type or a promise, build each crate that uses it too.
5. Write about 10 bugs into `bugs.toml` and run `bugs`. One of them gives a lazy answer, and one copies or allocates.
   A `MISSED` bug shows a missing promise. Add the promise and go back to step 3.
   A `broken` bug doesn't compile, so it tests nothing: fix its `new` and run `bugs` again.
   While you work on one function, run only its bugs: `bugs CRATE NAME...`. Run all of them once at the end.
   "The proof doesn't fit" can hide a hole: show that the promise itself forbids the bug.
   A bug that adds a loop, or that breaks an `omega` inside an answer, is refused that way, so look whether `ensures fast` forbids it.
   Run `lazy` until it finds no hole: it asks of each contract whether it [forbids a lazy answer](references/practices.md#how-to-state-a-promise).
   Model the function and its bugs in a few lines of Python, and test them against the contract on all small inputs.
6. Run the real code on all small inputs, count its steps, and look at the worst. Then add that shape to the crate's
   extremes and run `extremes`: a proof covers neither the stack, nor the time, nor how much memory `add` takes.
   Test `main` and everything else that has no promise in the usual way.
7. Run `needless`: a hand proof that Rattle doesn't need hides what the promise forbids. Take out what it names, a lemma also from the `use` lines.
   Then `needless --lemmas`. Take its rule set only if a trial gets less than twice as slow, or if `bugs` refuses more bugs by a promise. Run `build` again.
   Commit the code, `specs/`, `proofs/` and `bugs.toml` together.
8. If this skill lacked something or was wrong, fix it now, with what you ran as the evidence. A subagent changes nothing here and reports it.

## Say it honestly

| Say | Only when |
|---|---|
| "proved" | `build` passed, and you name the promise |
| "proved, if these hold" | `build` says so: give its list too. It has axioms, foreign contracts and unproved modules |
| "the library is proved" | the same, and you say that no whole program was: a library can build with a false contract, and only the verdict of a program that uses it can be relied on |
| "has no bugs", "can't crash" | never: a promise can be wrong or missing, `main` has none, and nothing covers the stack |
| "the exe has the proved code" | `check exe` wrote it, and you add: the linker, the loading, the system layer and Windows aren't proved. Never "the exe is proved" |
| "fast" | you measured it. A promise can bound the steps, never the seconds |
| "the fastest" | never: no proof here says that other code can't be faster |
| "pure" | the audit agrees. Rattle accepts a hidden change of a `static` or a `Cell` |
| "refused" | a goal is open, or the contract forbids its IO. "The proof doesn't fit" only shows that the proof is for other code. `broken` and `unknown` are never refused |

## The lab

- The lab is in WSL `Ubuntu-24.04`, `~/lab`. `scripts/check` runs and finds everything there, so you need no `wsl` command.
- `trial`, `bugs` and `lazy` keep each crate folder's trial script and AnTT cache in `lab/states`: at most 10 GB, gone after 3 days unused.
  So they rest on that cache, AnTT's weakest part. Only `build` checks from scratch.
- Never search from `/` or `C:/`: `find /` in Git Bash walks the whole disk for minutes. The authors' examples are not in your project.
  `examples PATTERN` prints a path and a line, and `show` takes that path as it is printed: `show rattle/tests/programs/allowing/proofs/Lib.antt:1-60`.
- The tool is written in Rattle too: `tool/judge` decides and is proved, `tool/check` reads and prints, and `scripts/check` starts
  the programs. After a change in `tool/`, the next call proves and builds it first, in about 30 s.
  A change there or in `scripts/check` makes all kept answers count for nothing. After one of `scripts/check` run `sh tool/tests/kept_answers.sh FOLDER`, 40 s.
- One compiler does everything: `lab/src/rattle/build/rattle`, built here from the sources of the port `qubitpage/rattle-windows`, commit `31a6c67`. `scripts/check`
  proves with it. `rattle/build.sh` in `../diskmap` makes a Windows `.exe` with the same file, `port-main/kit/rattle`.
  What proves in it is Anthropic's, without a changed line: AnTT, the logic, `compiler/proving` and the Bazel rules. The port changed how code is made.
- A `.rt` that is built without its proofs checks nothing at run time, not even an index. If a part gets no proofs, start it with
  `#![dialect(Rust)]`, which checks each index and each sum while it runs.
- The proof covers the Linux executable. No theorem covers the `.exe`, though it comes from the same source. For a whole proved program without foreign code,
  `verdict --mir`, `compile --target x86_64-windows` and the port's `same_code.py` show that each function in the `.exe` has the proved machine code. Tried with
  714 functions: see `docs/proof-to-exe.md` of the disk map. The linker and the system layer stay without a proof.
- Run the compiler only in the sandbox, as `scripts/check` and `rattle/build.sh` do. Nobody has reviewed all of the port's sources.
- Never run `wsl --shutdown`: another distribution of the user is running.
