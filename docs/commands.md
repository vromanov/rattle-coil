# The commands of `coil`

`coil` without words prints its home folder, its toolchain and this list. `FOLDER` and `CRATE` are folders of crates
below the current one, such as `lines`. The crates that they depend on are found. New words are in the
[glossary](glossary.md).

## Writing and checking

| Command | What it does |
|---|---|
| `coil new FOLDER` | makes a crate that passes, to replace, with the crate `steps` beside it |
| `coil new --program FOLDER` | makes a proved program that prints a line, to replace: the promise of `main` is its whole output |
| `coil new --extremes FOLDER` | makes a program for `extremes`, to fill in, with the library `probe` beside it |
| `coil trial FOLDER [--full] [--cost]` | shows the open goals of one crate. `--full` shows what is known at each. `--cost` checks all of it anew and names the 10 declarations that take most checking steps |
| `coil build FOLDER [--full] [--again]` | gives the verdict: proves the crate and all below it |
| `coil bugs FOLDER [NAME...] [--full] [--again] [--alone]` | says which planted bugs of `bugs.toml` are refused |
| `coil all FOLDER... [--full] [--again] [--sample]` | `build` and `bugs` of each crate in the folders, and one summary. A folder without crates is refused |

```
> coil trial lines
lines passes its trial. Only a build checks the rest, and gives a verdict.
> coil build lines
verdict: the whole crate is proved
> coil all .
build lines: as wanted
bugs lines: as wanted
...
builds: 2 of 2 as wanted, 0 of them known before
bugs: 2 of 2 as wanted, 0 of them known before
```

- `all` first proves all that isn't known, of all its libraries together and several programs side by side: the steps
  of their builds, their healthy trials and their bugs. Each starts as soon as what it reads is there. A library whose
  steps all pass is judged there, in the words of `build`, and its bugs are answered in the words of `bugs`. A step
  that fails is left to `build`, which runs it alone and tells why. The answers come in the order of the libraries.
- `all --sample` builds every library, and runs the bugs only of those whose `bugs.toml` begins with `sample = true`,
  after comments alone. Its end names the libraries whose bugs did not run. A project with lists of bugs of which none
  has the line is refused, before anything is proved. What the sample refused is kept, so a whole `all` later doesn't
  repeat it. A release takes a whole `all`.
- `all` reads each shared proof once, after it opens, and judges every library from that. A `build` reads them each
  time it runs.
- Each program that proves takes a place of the computer: one for each 2 processors and 4 GB of memory, at most 16, over
  every home. A run that finds no place waits, and says once for whom: the command and since when.
- Beside others, `all` and `prepare` start a program only if the computer keeps 8 GB of memory and 16 GB of commit free.
  What runs can still grow to what its kind took before, and so can the new one. `coil` keeps those sizes in its home.
  Of the theorems of `core` and `std`, about 11 GB each, it knows the size before it has seen one.
- `trial` ends with 0 if the crate passes, with 1 if it doesn't, and with 2 if `coil` can't tell. A passing trial is no
  verdict.
- `build` ends with 0 if it says `verdict: the whole crate is proved` or `verdict: proved, if these hold` with the list
  of what is taken for granted. It ends with 1 if a step refuses, and with 2 if `coil` can't tell.
- A program whose rule says `proved = False` is only compiled: `build` says `verdict: nothing is proved` and ends
  with 1. `all` counts it apart, not as a fault.
- A program that calls foreign code is built with its C stand-in and run, and gets no verdict, see
  [programs](#programs).
- `bugs` ends with 0 if each bug is refused. It checks the healthy crate first, and stops if that one doesn't pass.
  Your files don't change.
- Under a bug that no promise refused, `bugs` names each part of the answer that the function's promise states by an
  equation, such as `result` or what a `&mut` argument holds afterwards, `x.new`: the promise forbids a bug that changes
  it. A clause under a condition, an inequality or a count of steps states none, and neither does an unproved module.
- `trial`, `build`, `all` and the healthy crate of `bugs` keep the proofs that they find, and the next run of the
  library takes them. The kernel checks each against today's statement, so one that no longer fits is only searched
  again. A line for each library that was proved says how many were taken, also when none was. `--again`, `trial --cost`
  and the copies with planted bugs take none and get no line, as a step that was made before gets none. This
  needs an `antt.dll` that knows `RATTLE_FOUND`.
- Where checked values refute a goal, the short output of `trial` and `bugs` ends it with `fails at name = value`.
  It names what the prover's message names, and that list can be cut: `--full` shows the message.
- A `bugs.toml` with a bug that can't be put in ends with 1 before anything is proved. The message names the bug, the
  file and the `old` that is missing. `all` says it first and runs no bug of that library.
- Bugs inside the bodies of different functions share one run: a caller never sees a body. A bug is said to be refused
  from a shared run only if an error stands in its own function. Else it runs again alone. `--alone` gives each bug a
  run of its own.
- Runs go at once below the normal priority: one for each 3 GB of free memory, at least 4 and at most 12, and never
  more than there are processors. Together they have 4 GB for each, 16 GB at least. That holds for `needless`, `find`
  and `lazy` too.

## Looking for gaps

| Command | What it does |
|---|---|
| `coil promises FOLDER` | lists which functions lack a promise about the answer, the end, the steps or the memory. Where the end or the memory can't be a clause, as for a `main` that prints, a line `/// Ends: why` or `/// Memory: why` above the function says it: the cell shows `in words` |
| `coil lazy FOLDER [FUNCTION...] [--full] [--again]` | puts an answer that does no work into each body, and says whether the promise lets it pass. A `Result` gets an `Ok` and an `Err`, an enum each variant. The last line counts what wasn't tried, and the exit code isn't 0 if nothing was |
| `coil needless FOLDER [--lemmas] [--write FOLDER] [--again]` | says which proofs written by hand, and which lemmas, aren't needed. With `--lemmas` also which lemmas the crate's rule set can lose. `--write` puts the files without them into another folder |
| `coil find FOLDER [GOAL...] [--again]` | looks for a lemma or a ready set that closes an open goal |

```
> coil promises lines
src/lib.rt            answer    ends      steps     memory    changes
  count               yes       yes       bounded   none      nothing: pure
every function says what it has to
> coil lazy lines
count  (0, Steps::none())  refused: returns-clause-right
0 holes in 1 function, 0 weren't tried. Of 1 lazy answers 1 are refused and 0 not tried
```

`needless` and `find` try copies of the crate. Your files don't change.

## Reading what there is

| Command | What it does |
|---|---|
| `coil look WORD...` | what a library function promises, and lemmas with the word in their name, or else those that state it. Lemmas that read the same each get their import line |
| `coil examples PATTERN...` | lines that a regular expression finds in how the authors of Rattle write |
| `coil docs [NAME...]` | the documents about the language, with `coil`'s commands in them |
| `coil docs NAME parts` | the headings of a document |
| `coil docs NAME PART` | one part: its number, or words of its heading |
| `coil show FILE:FROM-TO\|FOLDER...` | lines of a file that `look` or a document named, or what stands in a folder, such as `rattle/tests/programs` |

```
> coil look Vec::remove
== Vec::remove: 1 functions, 0 lemmas
alloc/src/vec/editing.rt:117  impl<T, A: Allocator> Vec<T, A>
    pub fn remove(&mut self, index: usize) -> T
        ensures value { specs.vec.HasAt self.old index result }
        ensures rest { self.new ≡ take index self.old ++ drop (index + 1) self.old }
        ensures len { length self.old ≡ length self.new + 1 }
        total_if { ⊤ }
        panics_only_if { length self.old ≤ index }
```

`look` also searches the crates of the current folder and those that [`crates.paths`](#crates-in-other-folders)
names. `find`, `examples`, `docs` and `show` need the file `authors.pack` in the toolchain: the authors' documents,
tests and examples. `coil lay` writes it, and `coil authors` adds it to a toolchain that is laid out.

## Programs

| Command | What it does |
|---|---|
| `coil exe CRATE[:NAME] FILE [--target x86_64-linux] [--plain] [--full]` | compiles the program of a crate. It proves nothing |
| `coil exe CRATE FILE.exe --proved [--layer]` | builds the program of a proved `rattle_binary`, and writes FILE only if each of its functions has the proved machine code. `--layer` names what runs besides |
| `coil same LINUX WINDOWS` | asks the same of two programs that have their maps beside them, `LINUX.map` and `WINDOWS.map` |
| `coil run CRATE[:NAME] [WORD...]` | builds the program as `exe` does, and runs it with the words and 3 GB of memory |
| `coil extremes CRATE[:NAME]` | runs a program's cases on 1,000 to 1,000,000 items with 1 MB of stack: crashes, and growth of time and memory |

```
> coil exe lines_exe lines.exe
lines.exe: built in 0.99 s
> coil run lines_exe three.txt
3 three.txt
```

`--proved` ends with 1 and writes nothing if something differs, and names it. It refuses foreign code, a `cfg` on the
system in a `.rs` file, and a toolchain whose compiler writes no `FILE.map`. What it says is in
[From a proof to an .exe](proof-and-exe.md#how-close-the-exe-is-to-what-was-proved).

`NAME` picks one program of a folder that has several. `exe` ends with 0 if the compiler made the program, with 1 if
it refused, and with 2 if `coil` can't tell.

A program names its libraries in `BUILD.bazel`. What only the Windows program needs stands beside it in
`WINDOWS.bazel`:

```
rattle_binary(name = "tool", deps = [...], root = "src/main.rt")    # a program without proofs
rattle_library(name = "driver", deps = [...])                       # a library without proofs
windows_dlls(names = ["kernel32.dll"])                              # the DLLs that its `extern` blocks name
```

A dependency is `//crates/NAME`, `@rattle//library/NAME` of the standard library, or `@kit//windows`. A
`load(...)` line may stand in the file: `coil` passes over it.

`trial`, `build`, `find`, `lazy`, `needless`, `bugs` and `all` refuse a proof file with CR LF line ends before they
prove anything, and `bugs` and `all` also a source or a `bugs.toml`. Git on Windows often writes them. The line
`* text=auto eol=lf` in `.gitattributes`, which `new` writes, keeps them away.

- A program is made for Windows unless `--target x86_64-linux` is given. A crate that needs Windows is refused for
  Linux.
- A `rattle_binary` with `cc_deps` calls C code of its own instead of Windows: its **stand-in**. `coil` compiles it
  with GCC for Windows into a DLL beside the program. It finds `gcc.exe` by the variable `COIL_GCC`, the first line
  of `gcc.txt` in the home folder, or `PATH`.
- The compiler notes where it wrote plainer code than it could. `exe` leaves out what is no word about your program: a
  note on a function of the standard library or of the kit, and on how many threads its optimizer had room. `--full`
  prints all of it.
- `--plain` is for sources that Rust reads too: what stands behind the mark `//@rattle ` at the start of a line is
  read as Rattle.

## The toolchain

You need these only to build a toolchain from its sources, see [toolchain.md](toolchain.md).

| Command | What it does |
|---|---|
| `coil lay LINES PORT PROGRAMS [FOLDER]` | makes a new toolchain, in a folder of its own |
| `coil prepare [TOOLCHAIN] [--full]` | proves what all projects share, then takes the toolchain into use. About 4 minutes on 32 processors. It needs 12 GB of free memory and takes up to 23 GB |
| `coil authors PORT TOOLCHAIN` | writes `authors.pack` into a toolchain |
| `coil dll FORK FOLDER` | builds `antt.dll` from a checkout of the fork of the port, about 25 minutes and 10 GB of memory |
| `coil rattle FORK FOLDER` | builds `rattle.exe` and the names of its functions, about 15 minutes and 17 GB of memory |
| `coil plan FOLDER...` | prints the steps that a build of these libraries of one project needs: the words, inputs and outputs of each. For work on `coil` |
| `coil plan-trial FOLDER` | prints the steps of a trial |

A toolchain that others use is never changed. Without `FOLDER`, `coil lay` puts a new one below `toolchains` in the
home folder. Only when `coil prepare` of it ends well, the file `current` there names it. So a failed or a half done
prepare changes nothing for anyone. A run keeps the toolchain that it started with. After a prepare, the prepared ones
that are older than the one in use and the one before it are deleted, unless a run holds them. One with a file
`name` is never deleted: delete its folder by hand. A toolchain in another folder is taken by `COIL_TOOLCHAIN` only.

`name` is a text file of one line beside `toolchain.txt`, such as `candidate, not yet current`. With it, `coil prepare`
proves a toolchain and doesn't take it into use. `build`, `bugs` and `all` say that line with what the toolchain answers. It is part of no key: write or delete it at any time, and each proof stays.
To take a candidate into use, delete its `name` and run `coil prepare` of its folder, which proves nothing again.

A proved toolchain can be copied to another folder or computer, such as in the zip of a release. `prepare` notes the
digest of each of its files. At the first run at the new place `coil` reads each file against that list, once. Then it
lets the prover read the proofs, so nothing is proved again. A file that differs, is missing or wasn't noted is named,
and the run ends with 2. Nothing is deleted. `pack/` alone may be left out: trials and builds then read from disk. A
toolchain that an older `coil` prepared gets the pack that a build takes by one more `coil prepare`, which reads what was
proved and proves nothing again.

## Which `coil` this is

| Command | What it does |
|---|---|
| `coil help`, `coil --help` | prints the commands |
| `coil version`, `coil --version` | prints the version, and between two releases the commit of the sources: `coil 0.2.0-dev (1a2b3c4)` |

Both need no toolchain and write nothing.

## Kept answers

A `build`, `bugs`, `lazy`, `needless` or `find` that came out as wanted is kept. The same question gets the same answer
at once, and the last line says since when it is known:

```
> coil build lines
verdict: the whole crate is proved
AnTT's cache of a trial isn't read. A proof found earlier counts only once the kernel checked it.
Known since DATE TIME: the text, coil and the toolchain are the same. --again checks anew
```

The question is the command, what `coil.exe` was built from, the toolchain and the files. Files count by their path
below the folder that holds the crates, so each copy of a repository asks the same question. The toolchain counts by
what its files hold, so a copy of it, on this drive or another computer, asks the same question too.

| Command | Files of the question |
|---|---|
| `build` | `src`, `specs`, `lemmas`, `proofs` and `BUILD.bazel` of the library and of all below it |
| `bugs`, `lazy`, `needless`, `find` | those of the library, and of each library below only what a trial reads, such as its contracts |

So a changed body in a library below keeps the bugs' answer, and a changed contract there drops it. `bugs` also has
`bugs.toml`, `needless` the `specs` and `proofs` of the crates beside, and `find` the authors' documents. The answer of
a trial, of `needless --write` and a refusal are never kept, except the refusal of a planted bug:

`bugs` also keeps each refused bug by itself. Its question has what the question of the whole run has, and the bug's
name, file, `old` and `new`. But it leaves out the lines inside the bodies of the other functions, since a caller has
only the callee's contract. So after a change inside one function only its bugs run again, and a change outside the
bodies runs all. A body stays in the question if another goal may read it: that of a `const fn`, of an `async fn`, of a
function whose result is an `impl Trait`, one that declares an item, and each of a module that a specification or a
proof names. With a `macro_rules` in the library nothing is left out. Only a refusal by an error in the goals or the
proofs of the bug's own function is kept: a missed bug, a broken one and a bug outside every body run each time.
`--again`, `--full` and `--alone` run all.

Apart from that, what the prover said of each copy with planted bugs is kept, refused or not: its exit code and its
whole log. So is the log of the healthy library's trial. Each call is known by the digests of the prover, its words and
the name and digest of each input, and not by what `coil` is made of. So a new `coil` starts no prover for a call that
an older one made, and reads the log with its own code. A call that didn't end by itself, lacked memory or found a file
held by another program is not kept. `--again` runs all.

A program with foreign code, or whose rule says `proved = False`, gets no verdict. Its `build` is kept too, if the
program compiled, and ran with its stand-in without a fault. It says the same words as before and ends with 1. Its
question is all that the compile reads:

- `src`, `BUILD.bazel` and `WINDOWS.bazel` of the program and of all below it, the port's `kit/` among them;
- the C files of the stand-in, what they include with `#include "..."`, and `gcc.exe` by its size and time;
- without a stand-in, the Windows DLLs that the crates name.

A new `coil` reads no answer that an older one kept, so such a program runs again. It is compiled again only if the
question, the toolchain or the compiler's words changed: else the program that was compiled then is taken. `--again` and
`coil exe` compile.

The C files and `gcc.exe` count by their full paths, so a moved project asks this question anew. A header that a C
file names in another way, such as by a macro, is not seen. `--again` compiles and runs anew.

What `coil.exe` was built from is each source of its crates, and the toolchain that built it. A source that says
`Not part of the key of kept answers` at the start of one of its first lines doesn't count, so a change of it keeps all answers. A new
file counts.

## Crates in other folders

`//crates/NAME` is the folder `NAME` beside the crate that names it. A file `crates.paths`, in the folder that holds
the crate, names more places: one path a line, from that folder, and `#` begins a comment. A name in two places is
an error that names both. A crate found elsewhere looks for its own from there.

## Where `coil` writes

All of it lies in its **home folder**: the toolchain, the proofs that all projects share, and a **state** for each
project folder with its outputs. The home is the folder that `COIL_HOME` names, else the folder of `coil.exe` if a
toolchain lies there, else `%LOCALAPPDATA%\coil`.

The path of the home can have 100 characters at most, that of the toolchain 90, and 80 for a home that holds its
toolchain, as that of a release does. A command that would write below a longer one says so and ends with 2: Windows ends
a path at 260 characters. A project's folder can lie deeper.

The home and the toolchain have to lie on one drive: `coil` links the toolchain's files into the home. If they don't, a
`build` says so and ends with 2.

If the home's drive has clusters over 64 KB, `coil` says so once a day at most: see [dev-drive.md](dev-drive.md).

| Variable | Meaning |
|---|---|
| `COIL_HOME` | the folder of all that `coil` writes |
| `COIL_TOOLCHAIN` | the toolchain. Without it: the one that `current` in the home names, else `toolchain` there |
| `COIL_STATE` | the folder of outputs. Without it: `states/<a number of the project folder>` in the home |
| `COIL_SHARED` | what all projects share. Without it: `proved` in the toolchain. It has to be on the toolchain's disk |
| `COIL_LIMIT_GB` | what the states and the proved parts may take on the disk, in GB of 10⁹ bytes. Without it: 40. The state of the run stays, also above it |
| `COIL_DAYS` | a state that no run used for so many days is deleted. Without it: 14 |
| `COIL_SWEEP_WAIT` | set it, and a run ends only when the clean-up after it has |
| `COIL_CONTAINER` | a name, and the run's programs start in a container of that name's own. For tests alone, which delete it |
| `COIL_PLACES` | a name, and the run counts places of its own with those of the same name. For tests alone: such a run keeps no limit with the others |
| `COIL_FREE_GB` | a number of GB that is taken as free, resident and committed, in place of what Windows says. For tests alone: too high a number can end a run for lack of memory |
| `COIL_TIMES` | set it, and each step prints its seconds. Where the time of each `all` went is in `all/times.log` of the home, set or not |
| `COIL_WAIT_SECONDS` | the longest that `coil` waits for a lock or a program. Without it: an hour, and 4 hours for a whole command that `all` runs |

`coil` never waits in silence. It says what it waits for: at once for another run, after 10 s for a program. When the
limit passes, it ends the program, says so and gives up. Your own program under `run` has no limit.

`all` says nothing while one of its own commands works, unless it takes 10 times what it last took, or 5 minutes.

One thing lies outside: Windows keeps the profile of `coil`'s sandbox, 4 KB, below `%LOCALAPPDATA%\Packages`.

## No answer

A step can fail for a reason that says nothing about your crate: a damaged file, a program that was ended or had too
little memory. `coil` calls none of them a refusal. `trial` and `build` end with 2. In `bugs` such a bug is
`unknown: no answer, run it again`, it doesn't count as refused, and `coil` ends with 2. Run it again: a damaged
output is found, and its step runs again.

A file that another program holds for a moment is no failure: `coil` waits for it, and starts the compiler again, up to
five times in 15 seconds.

`all` tries such a run a second time, and only such a run: a program that was ended, or a failure that says `Run it
again`. What your files or the setup decide is told once, before anything is proved, with all the libraries that it
stops: a folder of `crates.paths` that isn't there, a missing or circular dependency, a fault of `bugs.toml`.

Two runs on one project take turns: the second says that it waits.

How answers are kept and how the sandbox works: [design/answers-and-sandbox.md](design/answers-and-sandbox.md).
