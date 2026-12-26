# 1. The checks run natively on Windows

## Question

Rattle builds on Linux, with Bazel. Where do the checks of a Windows user run?

## Decision

On Windows itself. `coil` runs the prover and the compiler as Windows programs, and takes the place of Bazel: it runs
the steps in their order, and only those whose inputs changed.

## Why

A check has to be fast and simple to set up. Windows is slower than Linux only where many small files are opened, and
one file that the prover maps into memory takes that away.

## Rejected

- Docker or another Linux virtual machine: it takes gigabytes of memory, and a second system to set up.
- Bazel on Windows: its rules need a Unix shell, and its start took most of a first check.
