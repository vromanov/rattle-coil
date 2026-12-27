---
name: rattle
description: "Write, prove, break and measure Rattle code with coil: .rt and .antt files, promises, contracts, proofs, planted bugs, a new Rattle program."
---

# Rattle

Rattle is a Rust-like language whose contracts are proved. A contract is a promise in `requires` and `ensures`.
A proof covers every input, and it covers only what the promise says.

## Commands

One tool checks and builds, on Windows: `coil`, from [rattle-coil](https://github.com/vromanov/rattle-coil). It has to be on `PATH`: see [Get started](https://github.com/vromanov/rattle-coil#get-started).

| Command | Shows | Time |
|---|---|---|
| `coil trial CRATE` | the open goals. The first trial of a crate folder takes longer | 3 to 15 s, 0.3 s if nothing changed |
| `coil trial CRATE --full` | what is known at each open goal | the same |
| `coil trial CRATE --cost` | the 10 declarations that take most checking steps, all checked anew | a cold trial |
| `coil build CRATE` | the verdict. `proved, if these hold` lists what it takes as given. `nothing is proved` and `none: built and tried, foreign code` are no proof | 15 s to 3 min, 0.1 s if nothing changed |
| `coil bugs CRATE [NAME...]` | which of the bugs in `CRATE/bugs.toml` are refused, or only the named ones. Each bug says what broke. Bugs in different functions share a run | 0.3 s if nothing changed, about 5 s after a change inside one function |
| `coil all FOLDER...` | `build` and `bugs` of each crate in the folders: only what changed and what rests on it is checked. One summary, and what failed is printed whole. `--sample` runs the bugs only of libraries whose `bugs.toml` begins with `sample = true`, and names the rest: no release check | 1 s if all is known, 16 s for 47 crates after a new `coil` |
| `coil exe CRATE FILE.exe` | the program, for Windows, or for Linux with `--target x86_64-linux`. This checks no proof | 1 to 20 s |
| `coil exe CRATE FILE.exe --proved` | builds, then writes the Windows program only if each function of the program has the proved machine code, and names what differs. For a `rattle_binary` without foreign code or `asm fn` | a `build`, then seconds |

Which check when:

| After | Run |
|---|---|
| each edit | `trial` |
| a function that is done | `build`, then `bugs` |
| a change that other crates use | `all` over their folders |
| a program that Windows is to get | `exe --proved` |
| a new toolchain | `all --sample` |
| the last change before a release | `all --again` |

Before you write, and to find what is there already:

| Command | Shows |
|---|---|
| `coil new CRATE` | makes a new crate that passes, with the library `steps` beside it |
| `coil new --program FOLDER` | makes a proved program that prints: `main` promises its whole output, through `io::write_all` |
| `coil new --extremes FOLDER` | makes the program that `coil extremes` runs, to fill in, with the library `probe` beside it |
| `coil docs [NAME...]` | the authors' documents. Read `coil docs rattle 2` to `8` once before you write code, one part at a time, and `errors` for a message. `coil docs NAME parts` lists the parts of any document |
| `coil look WORD...` | what a function promises, and lemmas with the word: in the authors' library, in the crates here and in those of `crates.paths` |
| `coil examples PATTERN...` | how the authors' own tests and proofs write something: the lines that a regular expression finds |
| `coil show FILE:FROM-TO...` | lines of a file that `look`, `examples` or a document named, with the path as it was printed |

To write no needless proof, and to find a weak promise:

| Command | Shows |
|---|---|
| `coil find CRATE [GOAL...]` | a lemma of the library, or a ready set of lemmas, that closes an open goal. Run it before you prove by hand |
| `coil needless CRATE [--lemmas]` | which proofs by hand Rattle doesn't need, and with `--lemmas` which lemmas the rule set can lose. `--write FOLDER` writes the files without them there |
| `coil promises CRATE` | which functions lack a promise that all code keeps |
| `coil lazy CRATE [FUNCTION...]` | whether a contract lets a lazy answer pass |
| `coil run CRATE [WORD...]` | makes the program and runs it with these words. This checks no proof |
| `coil extremes CRATE` | runs the program's cases on 1,000 to 1,000,000 items: crashes, and time or memory that grows too fast |

`find`, `needless`, `lazy` and `bugs` try copies. They never change the crate. `CRATE` is a folder with `BUILD.bazel`, `src/`, `specs/` and `proofs/`. A program without proofs has `WINDOWS.bazel`
in place of `BUILD.bazel`, so `build` and `all` leave it out.
A proved crate says `#![targets("x86_64-linux")]`, also for a program for Windows: every proof is about the Linux
build. Files have LF line ends.
`name` in `BUILD.bazel` is the name of the folder. `coil` doesn't refuse another one, and then two crates can have the same name. A crate can use the one beside it as `deps = ["//crates/NAME"]`. For one that lies in another folder, the folder that holds the
crates has a file `crates.paths`: such folders, one path a line, from that folder, and `#` begins a comment. With the file, a name in two places is an error,
and beside is a place like the listed ones. A crate found there looks for its own crates from there.
`build`, `bugs`, `lazy`, `needless` and `find` keep each answer that is as wanted, for all worktrees, and the last line says since when
it is known. A `build` rests on each file of the crate and of all below it. The others rest on the crate's files and on what a trial reads
of those below, so a changed body there keeps their answer and a changed contract drops it. So never leave a check out to save time.
`bugs` also keeps each refused bug: after a change inside one function only its bugs run again. What the prover said of a
copy is kept too, so a new `coil` starts no prover for an unchanged one.
A `build` without a verdict, for foreign code or `proved = False`, is kept when it ended as wanted. It stays a no: exit 1.
`--again` checks anew. A kept answer is for exactly this text, so don't add `--again` to be safe.
Run a long one in the background, not under `timeout`. A run never waits in silence: `coil: waiting for ...` on stderr names the other run, or the program and its log. After
an hour it gives up and ends the program, which is no answer about the crate. `COIL_WAIT_SECONDS` sets another limit.
If `coil` says that the drive of its home has large clusters, tell the user and name `docs/dev-drive.md`. Never make a
drive yourself: that takes administrator rights.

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
   `fails at NAME = VALUE` below a goal means that it is false there, and the kernel checked it: fix the code or the promise, look for no proof.
   Many false goals show no such values. So a goal without them can be false too.
   Write a proof by hand only for a goal that `trial` prints as open and `find` has no lemma for, never ahead of it. For those read [proofs.md](references/proofs.md).
4. Run `build`. Only its verdict counts, `trial` checks less. After a change of a type or a promise, build each crate that uses it too.
5. Write about 10 bugs into `bugs.toml` and run `bugs`. One of them gives a lazy answer, and one copies or allocates.
   A `MISSED` bug shows a missing promise. Add the promise and go back to step 3.
   A `broken` bug doesn't compile, so it tests nothing: fix its `new` and run `bugs` again.
   A bug whose `old` isn't in the file exactly once ends `bugs` and `all` with 1, before anything is proved.
   Run `bugs` whole each time. It runs again only what your change can reach: the bugs of the function whose body you changed, or all of them after a changed promise.
   Spread the bugs over the functions. Two bugs of one function never share a run, and each run costs as much as a trial.
   `only NAME` and "the proof doesn't fit" mean that an invariant or a proof broke, and no clause of the promise was seen to fail. For a bug in a loop that is usual. It can hide a hole: show that the promise itself forbids the bug. If a line under the bug says that the promise states `result` or a part, check only that the bug changes it.
   A bug that adds a loop, or that breaks an `omega` inside an answer, is refused that way, so look whether `ensures fast` forbids it.
   Run `lazy` until it finds no hole: it asks of each contract whether it [forbids a lazy answer](references/practices.md#how-to-state-a-promise). It answers a `Result` with each answer of an `Ok` and of an `Err`, an enum with each variant, a tuple side by side, and `false`, `true`, `0`, `None`, `Vec::new()`, `Steps::none()`, `()`. It makes nothing for a struct, a reference, a slice or a type of another crate. Its last line counts the functions that it didn't try, or tried only in part (a `Result<Sums, Why>` gets only its `Err`s): break those in `bugs.toml`. It ends with a failure if nothing was tried.
   Model the function and its bugs in a few lines of Python, and test them against the contract on all small inputs.
6. Run the real code on all small inputs and compare its answers with a plain model. Count the steps in the model, since `Steps` exists only in proofs, and look at the worst. Then add that shape to the crate's
   extremes and run `extremes`: a proof covers neither the stack, nor the time, nor how much memory `add` takes. Code with no memory and a proved bound needs none.
   Test `main` and everything else that has no promise in the usual way.
7. Run `needless`: a hand proof that Rattle doesn't need hides what the promise forbids. Take out what it names, a lemma also from the `use` lines.
   Then `needless --lemmas`: take out of the rule set what it says can go, and run `build` again. A new lemma comes from `find`, for an open goal.
   Commit the code, `specs/`, `proofs/` and `bugs.toml` together.
8. If this skill lacked something or was wrong, say so, with what you ran as the evidence.

## Say it honestly

| Say | Only when |
|---|---|
| "proved" | `build` passed, and you name the promise |
| nothing about a proof | `the toolchain calls itself: ...` stands in the answer: that toolchain is for development or tests, and its verdicts don't count |
| "proved, if these hold" | `build` says so: give its list too. It has axioms, foreign contracts and unproved modules |
| "proved for Linux" | `build` says `proved for Linux, but not what a cfg gives Windows`, or a `note:` line stands under its verdict: give the note too |
| "it builds and its tests pass" | `build` says `nothing is proved` (the rule has `proved = False`: tests and timings) or `none: built and tried, foreign code`. Never count such a crate as proved |
| "the library is proved" | the same, and you say that no whole program was: a library can build with a false contract, and only the verdict of a program that uses it can be relied on |
| "has no bugs", "can't crash" | never: a promise can be wrong or missing, `main` has none, and nothing covers the stack |
| "the exe has the proved code" | `coil exe --proved` wrote it, never `coil exe` alone, and you add that the system layer, the linker, the loader and Windows aren't proved. Never "the exe is proved" |
| "fast" | you measured it. A promise can bound the steps, never the seconds |
| "the fastest" | never: no proof here says that other code can't be faster |
| "pure" | the audit agrees. Rattle accepts a hidden change of a `static` or a `Cell` |
| "refused" | a goal is open, or the contract forbids its IO. "The proof doesn't fit" only shows that the proof is for other code. `broken` and `unknown` are never refused |

## The tool

- What a trial and `bugs` say rests on AnTT's cache, its weakest part. Only `build` checks from scratch.
- Never search from `/` or `C:/`: `find /` in Git Bash walks the whole disk for minutes.
- `coil` with no words says where its home and its toolchain are. Only `coil` writes there.
- One compiler does everything, the one in the toolchain. It is built from the sources of the port `qubitpage/rattle-windows`, commit `31a6c67`, with the changes in the
  repository `rattle-windows`. What proves in it is Anthropic's: AnTT, the logic and `compiler/proving`. The port changed how code is made.
  `coil dll` and `coil rattle` build it on Windows: see [the toolchain](https://github.com/vromanov/rattle-coil/blob/main/docs/toolchain.md). To write a program you never need them.
- A `.rt` that is built without its proofs checks nothing at run time, not even an index. If a part gets no proofs, start it with
  `#![dialect(Rust)]`, which checks each index and each sum while it runs. `#[unconfined]` means "may read files, print, start programs or end the process": only a proof reads
  that mark, so it says nothing in a program without proofs.
- No theorem covers the `.exe`, though it comes from the proved source: see [from a proof to an .exe](https://github.com/vromanov/rattle-coil/blob/main/docs/proof-and-exe.md).
- Run the compiler only through `coil`, which keeps it in a sandbox. Nobody has reviewed all of the port's sources.
