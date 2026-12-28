# How `coil` avoids work, and how it runs the compiler

This page is about the design that spans several parts. What a single part does stands at the top of its source file.

The order of the steps comes from the crate `plan`, and whether a step has to run from `keep`. Both are proved.
`plan` promises of each list of steps that:

- each input is a source or an output of an earlier step, and no file is written twice,
- the libraries come each after those below it, and the number of steps has a bound,
- nothing is forgotten: each library has its steps, and the last step has each file of the sources, specs and proofs.

`keep` promises that a step is skipped only if the program's digests, all words, and the name and digest of each
input are those with which its outputs were made. Two different steps never have the same text. No promise says that
the words are the ones that the compiler needs. `crates/plan/src/check.rt` proves that a theorem's words name each spec and
proof file of its library, and the stand-in of `tests/replay` refuses a call that names other library files than the
real prover was given.

## What a build takes over

A step's record holds the digests of the compiler and of each input, all words, and the digest of each file that the
step wrote. A build takes an output of an earlier run only while it holds what its step wrote, and reads each of
these files anew. A trial trusts their size and time of last write. No build reads a trial's cache of the prover.

The records are trusted: only `coil` writes them, and the sandbox can't. Someone with your rights who changes both
an output and its record is not caught.

## What all projects share

The check of the logic and the steps of the standard library read the toolchain alone. So they are done once for each
toolchain, and every project takes them. `coil prepare` proves them from nothing. Of two runs at once, one proves and
the other waits. A run that is stopped leaves no record of the step that it was at, so that step runs again.

A toolchain that others use is never changed: a new one has a folder of its own, and the file `current` in the home
names it only when its prepare ended well.

`coil` also packs the files of the toolchain and of the shared part that a prover reads into one file, which the prover
maps into memory instead of opening thousands of them. A file goes in only with the digest that a step of `prepare`
recorded for it. A trial takes the pack by its size and time of last write. A build takes it only after reading it
whole, once in a run, and finding the digest that it was written with: the pack holds outputs that a build takes over.
Its digest stands in the record of each step that was given it. Only the steps that make a library of the project are
given it, in `coil build` and among the steps of `coil all`, which reads the pack whole once in its run. With `--again`
they read the files themselves.

## What a state keeps

- A state belongs to one project folder, so two copies of a repository have their own.
- Of each step of a library, the outputs of its last 4 texts are kept. Going back to one of them, as `git switch`
  does, runs no step.
- What is kept twice is one file with two names, so an earlier text's outputs take room only where they differ. No kept
  file is written in place. A byte that changes on the disk changes under both names: the step then runs again.
- A new compiler or prover empties the state.
- The logs of the trials of copies with planted bugs are kept, one file a call, under the record that a step has: the
  program's digests, its words, and the name and digest of each input. A step runs in a container that reads the
  toolchain, the shared parts and its own stage, and the stage is made to hold the inputs of the step and nothing else.
  Besides them a trial reads the prover's cache, which lets it skip a proof that it checked before and so saves time
  alone. A call that no run made or took for 14 days is forgotten.
- Each kept answer, refusal and call begins with the SHA-256 of what follows. One that holds anything else, as a file
  can after a power cut, isn't taken, and the question is asked again.
  When a run takes no kept refusal or call, the log of times of the state says why: there is none, or the first
  part of the key that differs from what was kept last.

The states and the shared parts take at most 40 GB of the disk together, counted in the clusters that it gave each file
and folder, and one that no run used for 14 days is deleted. `coil`
deletes the states that were used longest ago first, and says each, with its project and size. The state of the
current run stays. The shared part takes about 3 GB.

What all projects share is proved by one run at a time, under a lock. A run takes it only to prove a step that isn't
there, never to look, and prints from a thread of its own while it holds it: else a reader that stops reading would
stop every other run. Locks are taken in one order, the shared part's last.

No run waits for the limit. After its answer it starts `coil sweep`, a process in the background mode of Windows,
which weighs what is kept, moves what has to go out of the way by one rename and deletes it. It can be ended at any
file. The next run says what was deleted.

## The sandbox

A step's program runs in a Windows AppContainer without network, with at most 8 processors and 14 GB, in a folder of
its own, the **stage**. The container is a less privileged one (LPAC): what Windows opens to every AppContainer stays
shut for it, except what it also opens to these, such as its own libraries in `System32`. If `coil` ends, its programs end.

Before a step, the stage is made to hold the step's declared inputs and nothing else. So a step that reads anything
else by name fails at once.

A file in a stage is a second name of the file that is kept, and the logic has some 5,000 files. A step of a build
keeps nothing in its stage, so all libraries of a project take the same two: one for the compiler's steps, which take
no logic, and one for the prover's. So the logic is linked once, and between two steps only the files that differ are
changed. Each library has its own stage for its trial and for each copy that `bugs` tries: they keep AnTT's cache there.
As a run ends, what it copied for its programs goes, since a later run copies it anew anyway.

The logic can't stand in one shared folder that a stage only points to. A stage holds the logic and the outputs of the
check of it together, under paths below the stage, and the prover doesn't follow a junction of Windows: the port takes
one for a symbolic link that it can't read.

| The sandbox may | Where |
|---|---|
| read | the toolchain, the shared part, and what Windows opens to every less privileged container |
| change | the stages of its own project |
| not reach | your project: it is copied into the stage, and is never changed |

A folder of the prover's outputs has to tell upper from lower case. Windows sets that only for someone with full
control of the folder, so `coil` grants it to you where your disk gives less.

## The object-code step is left out

Rattle's own build also compiles each library to object code. `coil` doesn't: no proof rests on that code, and a
program is compiled whole when it gets its verdict. That step can refuse a library with a type that is too large,
such as an array of 2⁴⁰ bytes in a struct. The other steps refused each such case that was tried. If there is one
that they take, `coil` says `proved` where Rattle's own build fails, and no program can use that part.

## A slow run

Each run writes the seconds of each part into `logs/times.log` of its state. A step that was much shorter on a
processor than in all waited, for a processor or for the disk.
