# 4. Use goes one way between the repositories

## Question

The disk map was split into libraries, a GUI engine and a driver for windows. Which repository may use which?

## Decision

`rattle-base` is used by `rattle-gui` and `gui-hands`, and `diskmap` uses all of them. Nothing is used the other way.

## Why

Each repository builds and is checked without the ones that use it. A change in the disk map can't break a library.

## Rejected

A library that needs the program that uses it. Two such uses were cut before the split.
