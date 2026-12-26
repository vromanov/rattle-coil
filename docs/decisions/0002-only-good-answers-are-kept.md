# 2. Only an answer that came out as wanted is kept

## Question

A build takes long. When may `coil` give an earlier answer again?

## Decision

A `build`, `bugs`, `lazy`, `needless` or `find` that came out as wanted is kept, under the command, `coil.exe`, the toolchain and each file that
the answer depends on. It is kept only if the files still give that question when the run ends. A refusal and an
error are never kept, and a trial's answer isn't either.

## Why

A kept refusal can be the trace of a damaged file or of a machine without memory, and would stay. A trial rests on the
prover's cache, which no build trusts.

## Rejected

To keep each answer by the time of the files.
