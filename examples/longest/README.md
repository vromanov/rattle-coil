# longest: a small program with a proved library

`longest FILE` prints the three longest lines of a file, longest first, each with its number and its length in bytes.
Of two equal lines the earlier one comes first. A CR before an LF is part of the line end.

| Folder | Holds | Proved |
|---|---|---|
| `lines` | the library that decides which lines. `specs/` says what the answer is | yes |
| `steps` | counts the rounds of loops, as `coil new` makes it | yes |
| `longest_exe` | `main`: reads the file, calls the library, prints | no, tested by `test_exe.py` |
| `longest_extremes` | the worst inputs, for `coil extremes` | no, measured |
| `probe` | measures for it, as `coil new --extremes` makes it | no |

In this folder:

```
coil all .                              # the proof and the planted bugs
coil exe longest_exe longest.exe        # the program. This checks no proof
py -I test_exe.py longest.exe           # the program against a second implementation, and its edges
coil extremes longest_extremes          # time and memory on 1,000 to 1,000,000 bytes, with 1 MB of stack
```

## What is proved

For `lines::longest`, on every text:

- The answer is the first three of all lines, ordered by length. `lines/specs/Lib.antt` says what a line is and what
  the order is.
- It reads each byte once, takes no memory, never panics and ends.

`main` and the `.exe` have no proof. The proof is about the Linux build of the library, see
[from a proof to an .exe](../../docs/proof-and-exe.md).

## Where to look

- [`lines/specs/Lib.antt`](lines/specs/Lib.antt): the crate's own `struct` and `enum` in a specification.
- [`lines/proofs/Lib.antt`](lines/proofs/Lib.antt): three short lemmas. They say that to keep the best three after
  each line is to keep them at the end.
- [`lines/proofs/Invariants.antt`](lines/proofs/Invariants.antt): what is true before each round of the loop.
- [`lines/bugs.toml`](lines/bugs.toml): eleven wrong versions of the code that the promises or the proof refuse.
