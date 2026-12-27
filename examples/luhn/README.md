# luhn: a proved library and a proved program

The last digit of a card number is a check digit, made by the Luhn formula. The library `luhn` says whether a number's
check digit is right, and which digit a text of digits still lacks. The program `luhn_say` prints what the library says
of five fixed texts.

| Folder | Holds | Proved |
|---|---|---|
| `luhn` | the library. `specs/` says what the answers are | yes |
| `steps` | counts the rounds of loops, as `coil new` makes it | yes |
| `luhn_say` | the program. The promise of `main` is its whole output | yes |
| `luhn_try` | reads texts from standard input, for `test_luhn.py` | no: Rust dialect, `WINDOWS.bazel` |

Run the commands in this folder. The output below leaves out the closing lines about caches.

## Prove it

```
> coil all .
build luhn: as wanted
bugs luhn: as wanted
build luhn_say: as wanted
bugs luhn_say: as wanted
build steps: as wanted
bugs steps: as wanted
builds: 3 of 3 as wanted, 0 of them known before
bugs: 3 of 3 as wanted, 0 of them known before
```

"As wanted" means that the crate is proved, and that each of its planted bugs is refused.

## See what the proof refuses

Each `bugs.toml` holds wrong versions of the code. `coil bugs` puts them in one at a time and proves again.

```
> coil bugs luhn
lazy_answer       refused: returns-clause-right                 every number is said to be right
doubling          only loop-byte-preserved                      a doubled digit with two places loses 10, not 9
    the promise states `result.0` (ensures right): a change of it is forbidden
parity            only loop-byte-preserved                      the wrong digit of each pair is doubled
    the promise states `result.0` (ensures right): a change of it is forbidden
digit_range       only loop-byte-preserved                      ':' passes as a digit
    the promise states `result.0` (ensures right): a change of it is forbidden
wrong_place       refused: returns-then-byte-gt57-clause-right  the refusal names the byte behind the bad one
off_by_one_limit  refused: returns-then-len-limit-clause-right  a number of the full length is called too long
no_wrap           refused: returns-clause-right                 the check digit is ':' when the sum already ends in 0
slow              refused: returns-then-byte-gt57-clause-fast   each byte counts as two steps
copies            refused: to_vec-_copy-allowed                 the right answer, but by copying the text
9 of 9 bugs are refused: 6 by a promise or a mark, 3 only by an invariant or the proof
an invariant and a proof are no promise. Read whether one forbids: doubling, parity, digit_range
for 3 of them a line says what the promise states: if the bug changes that, the promise forbids it
```

```
> coil bugs luhn_say
silent_success  refused: write_all-always                     nothing is written and the program says that all is well
lazy_failure    refused: the proof doesn't fit                a failed write is reported as success
place_from_0    refused: returns                              the place of the bad byte is printed counted from 0
text_left_out   refused: returns                              a line without its text
4 of 4 bugs are refused: 3 by a promise or a mark, 1 only by an invariant or the proof
an invariant and a proof are no promise. Read whether one forbids: lazy_failure
```

The promise forbids `lazy_failure` too: status 0 means that the whole report was written.

## What is promised

The promises stand in the code as `ensures`. What they speak of stands in `specs/`.

- `judge`: the answer is `specs.judged` of the text: right, wrong, or why there is no answer. At most 19 steps.
- `check_digit`: the answer is `specs.digit_for` of the text. With that byte appended, the number is right
  (`appended_is_right`). At most 18 steps.
- Both: the place of a bad byte lies inside the text. No memory, no panic, and both end.
- `main`: with status 0, the report went to standard output and the program did no other system call. With status 1, a
  write took nothing or failed. It never panics.

Not promised: how long a run takes, that the stack is large enough, and that `main` ends. A specification can also be
wrong: read [`luhn/specs/Lib.antt`](luhn/specs/Lib.antt), and see the comparison with a model below.

There is no program for `coil extremes`: the library takes no memory and the bound on its steps is proved.

## The program, with the proved code

```
> coil exe luhn_say luhn_say.exe --proved
verdict: the whole crate is proved
luhn_say.exe: 142 functions have the proved code, 76 of them call the system layer
luhn_say.exe: 138 functions more run in Windows alone, 82 KB of code that nothing proves: its entry and system layer (--layer names them)
luhn_say.exe: built in 3.86 s

> luhn_say.exe
"4539578763621486": right; digit to append: 8
"79927398713": right; digit to append: 8
"7992739871x": no digit at byte 11; digit to append: no digit at byte 11
"7992739871": wrong; digit to append: 3
"": empty; digit to append: empty
```

| It says | It doesn't say |
|---|---|
| the whole crate is proved. A verdict is about the Linux build | anything about Windows itself |
| 142 functions of the `.exe` have the same machine code as that build | anything of the 138 others: the entry and the system layer |
| the file is written only if the two builds agree | that the linker, the loader and Windows are right. They are tested |

So say "the functions of this `.exe` have the proved code", never "the `.exe` is proved". See
[from a proof to an .exe](../../docs/proof-and-exe.md#how-close-the-exe-is-to-what-was-proved). Plain `coil exe`, without
`--proved`, checks no proof.

## The real code on many inputs

A proof covers the code and its specification. `test_luhn.py` asks a second question: does the specification say what
Luhn says? It gives the real code every text of up to 5 digits, short texts with other bytes, and 200,000 random ones.
It compares each answer with a model in Python.

```
> coil exe luhn_try luhn_try.exe
note: this build checks no proof, so no theorem covers it
luhn_try.exe: built in 0.61 s

> py -I test_luhn.py luhn_try.exe luhn_say.exe
library: 313919 texts, 627838 of 627838 answers, 0 different
program: as the model says
```

## Where to look

- [`luhn/src/lib.rt`](luhn/src/lib.rt): the promises, and a loop that needs no index.
- [`luhn/proofs/Invariants.antt`](luhn/proofs/Invariants.antt): what is true before each round of the loop.
- [`luhn/proofs/Lib.antt`](luhn/proofs/Lib.antt): four lemmas, for `appended_is_right`.
- [`luhn_say/proofs/Lib.antt`](luhn_say/proofs/Lib.antt): how "what was written" comes from `io::write_all`.
  `coil new --program FOLDER` makes a small program with this proof.
