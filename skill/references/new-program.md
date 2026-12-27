# Writing a new program

The whole way, on a program that was really made this way: `lines FILE...` prints how many lines each file has.
Its library has no proof by hand. Every time below was measured on one desktop computer.

## Contents

- Two parts
- The promise first
- The code and the invariant
- Let Rattle prove
- When a goal stays open
- Try to break it
- The verdict and the program
- Rules that save the most time

## Two parts

| Part | Holds | Proved |
|---|---|---|
| a library, `lines` | all that decides: counting, sorting, layout, what a click does | yes |
| a program, `lines_exe` | `main`: reads, calls the library, prints. As thin as it can be | no, it is in `#![dialect(Rust)]`, and is tested |

`coil new lines` makes a library that passes, with an example to replace, and `steps` beside it. In Coil's repository,
`examples/luhn` is a proved library with a proved program, and `examples/longest` shows a `struct` and an `enum` of the
crate in `specs/`.
One library has one task and at most about 1,000 lines: a build proves the whole of an edited library again.
Look first whether the work is done already. `coil look WORD` searches Rattle's own library. More proved libraries are in
[rattle-base](https://github.com/vromanov/rattle-base) (steps, words, buffer, tree, search, measure, patterns) and
[rattle-gui](https://github.com/vromanov/rattle-gui). With a clone of one beside your project, `rg -n 'pub fn|abbrev pub' ../rattle-base/crates`
lists what it has. A library in another folder is found if `crates.paths` names that folder.

## The promise first

Write into `specs/Lib.antt` what the answer is, as plainly as it goes, with no thought of speed:

```antt
from RattleGenerated.Prelude use List, [], cond, eqb, ℕ, ◌+◌, ◌∷◌

-- The number of bytes that are a line end, 10.
abbrev pub line_ends : List ℕ → ℕ
line_ends [] = 0
line_ends (byte ∷ rest) = cond (eqb byte 10) 1 0 + line_ends rest
```

A clause and `specs/` can use the crate's own types: see
[your types in specs](practices.md#your-types-in-specs).

The first line of the library is `#![targets("x86_64-linux")]`, also for a program for Windows. A proof is about the
Linux build whatever that line says, so `x86_64-windows` there would only read as more than was proved.

Then the function's head. Its clauses say: the whole answer, the most steps, and no memory. `#![total]` at the top adds that it ends and never panics.
Ask: what could a lazy program return and still keep this?

## The code and the invariant

```rattle
#![targets("x86_64-linux")]
#![total]

use steps::Steps;

pub fn count(text: &[u8]) -> (usize, Steps)
    ensures right { result.0 ≡ specs.line_ends text.now }
    ensures fast { result.1 ≤ length text.now }
    spec { λ run. limited_to (λ _ _. no_effects) this-clauses run }
{
    let mut steps = Steps::none();
    let mut found = 0;
    for &byte in text {
        steps.one();
        if byte == 10 {
            found += 1;
        }
    }
    (found, steps)
}
```

A loop keeps only what its invariant says, in `proofs/Invariants.antt`. The form that Rattle proves best is "what is done and what is left make the whole".
`now.byte-iterator` is the list of what `for &byte in text` has left:

```antt
abbrev pub count {𝓁} : count-given {𝓁, _}
count = record {
  loop-byte = λ now.
    (now.found + line_ends now.byte-iterator ≡ line_ends now.text.now)
      × (now.steps + length now.byte-iterator ≡ length now.text.now)
      × (now.found ≤ now.steps);
}
```

## Let Rattle prove

`coil trial lines` (1.7 s) tries every goal first. Write no proof before it has said what is open. Here it proved all but one:

```
goal overflow_add-found, line 20 : (loop-byte.found + 1) < (address_space target)
```

The goal is true, but nothing in the invariant said why. The line `now.found ≤ now.steps` closed it, and no proof was written.

## When a goal stays open

An open goal `loop-byte-preserved` doesn't say which part of the invariant fails. Take parts out of the invariant and run `trial` again: the last part that you took is the one.
`trial lines --full` prints what is known at the goal. `open`, `record`, `yes`, `no` and `some` are words of AnTT, so give no variable these names.

Take the first that works. Each step is dearer than the one before.

1. **Is it true?** If not, the code or the promise is wrong. Goals find bugs. `fails at NAME = VALUE` below a goal says that it is false there.
2. **A stronger invariant**, or a promise of the function that is called. This closes most goals.
3. **`prove! { FACT };` in the body** for a fact that two goals need, see [proofs.md](proofs.md#the-steps). It is proved once, and Rattle uses it for all goals behind it.
4. **`coil find lines`**: is there a lemma that closes the goal? It prints the line to write. About a function of your own `specs/` nobody has a lemma yet: go to 5.
5. **A lemma of your own** about plain lists and numbers, by cases and a call of itself, in `proofs/Lib.antt` above the rule set. Look first whether
   the library has it: `find` sees only open goals, not the small facts that your lemma needs. `coil look take` lists
   `take-take`, for example. In the set, Rattle uses your lemma from then on:

   ```antt
   pub grows : (current : ℕ) (text : List ℕ) → current ≤ largest (line_lengths current text)
   grows current [] = grind (largest, line_lengths)
   grows current (byte ∷ rest) = grind (largest, line_lengths, grows (current + 1) rest)

   pub ruleset default_tactic = (auto, grows)
   ```

   If other libraries need it, it goes into `specs/Lemmas.antt`.
6. **An answer by hand** for this one goal. It is the last resort: Rattle never tries such a goal again.

`coil needless lines --lemmas` (3 s) says which answers and lemmas Rattle doesn't need any more.

## Try to break it

| Command | What it asks | Here |
|---|---|---|
| `coil promises lines` | does each function say its answer, its end, its steps and its memory? | 0.4 s |
| `coil lazy lines` | does a lazy answer such as `(0, Steps::none())` pass? | 7 s |
| `coil bugs lines` | are the bugs in `bugs.toml` refused? Write a wrong answer, a slow one, one that copies, and a mistake that you could really make | 4 bugs, 4 s |

A bug that passes is a gap in the promise, not in the proof.

## The verdict and the program

`coil build lines` (14 s, 0.1 s if nothing changed) gives the verdict. Only then say "proved". `coil all .` does build and bugs of every library.

To prove what a program prints, start from `coil new --program FOLDER`: a `rattle_binary` whose `main` promises its
whole output, with its proof. `coil exe FOLDER FILE.exe --proved` then writes the program with the proved code.

`main` in `lines_exe/src/main.rt`, with `lines_exe/WINDOWS.bazel` that names it and its libraries. A program without
proofs stands in `WINDOWS.bazel`, so that `coil all` doesn't take its folder for a crate to prove. It takes the lines
of a `BUILD.bazel`, with or without `load(...)`:

```rattle
#![dialect(Rust)]
#![targets("x86_64-windows")]

use std::process::ExitCode;

fn main() -> ExitCode {
    let mut code = ExitCode::SUCCESS;
    for name in std::env::args().skip(1) {
        match std::fs::read(&name) {
            Ok(text) => {
                let (found, steps) = lines::count(&text);
                steps.forget();
                println!("{found} {name}");
            }
            Err(error) => {
                eprintln!("{name}: {error}");
                code = ExitCode::FAILURE;
            }
        }
    }
    code
}
```

```
rattle_binary(
    name = "lines_exe",
    deps = ["//crates/lines", "@rattle//library/std"],
)
```

`coil exe lines_exe lines.exe` makes the Windows program in 1 s (188 KB). It counted a file of 100 MB in 62 ms, as many lines as `wc -l`.
Test `main` as any program: a missing file, an empty one, a large one. No theorem covers it. For the worst inputs,
`coil new --extremes lines_extremes` makes a program to fill in, and `coil extremes lines_extremes` runs it.

## Rules that save the most time

- **Settle the design before the proofs.** Run and time the code first. A new design throws the proofs away.
- **Small functions with a promise each.** A caller sees only the promise. A hard loop's body in a function of its own needs no lemma about the loop.
- **`for x in list` before an index.** Its goals close by themselves. An index needs lemmas about `take` and `drop`.
- **What the proof needs often, the code can return.** A sum that the loop has anyway is cheaper than a lemma.
- **Commit after each function that is proved**, with its `specs/`, `proofs/` and `bugs.toml`.
