# 3. No prover stays loaded between checks

## Question

Each check loads the standard library anew. A prover that stays loaded would save 0.35 to 0.45 of 0.7 seconds for
each planted bug. Is it worth it?

## Decision

No. A verdict comes from a new process. The planted bugs run side by side instead.

## Why

It needs about 600 changed lines in the prover, with 104 fields to set back between two checks. One missed field is a
wrong verdict.

## Rejected

A session of the prover that keeps the standard library loaded.
