# A first program, from an empty folder

`lines FILE...` prints how many lines each file has. The part that counts is a library with a proved promise. The
part that reads files and prints is a small program around it. You need `coil`, see
[Get started](../README.md#get-started).

The new words are in the [glossary](glossary.md).

## 1. A library that passes

```
> coil new lines
lines/BUILD.bazel
lines/bugs.toml
lines/proofs/Invariants.antt
lines/proofs/Lib.antt
lines/specs/Lib.antt
lines/src/lib.rt
lines/.gitattributes
steps/BUILD.bazel
steps/bugs.toml
steps/proofs/Invariants.antt
steps/proofs/Lib.antt
steps/src/lib.rt
steps/.gitattributes
```

It makes two crates, each in its folder: `lines`, an example to replace, with its `BUILD.bazel`, `specs/` and
`bugs.toml`, and `steps`, which counts the rounds of loops. Each gets a `.gitattributes` too: `coil` reads LF line
ends only, and git on Windows often writes CR LF.

Two larger examples: [examples/luhn](../examples/luhn) is a proved library and a proved program,
[examples/longest](../examples/longest) a program that reads a file, around a proved library.

## 2. The promise first

Say what the answer is, as plainly as it goes, with no thought of speed. Write `lines/specs/Lib.antt`:

```
from RattleGenerated.Prelude use List, [], cond, eqb, ℕ, ◌+◌, ◌∷◌

-- The number of bytes that are a line end, 10.
abbrev pub line_ends : List ℕ → ℕ
line_ends [] = 0
line_ends (byte ∷ rest) = cond (eqb byte 10) 1 0 + line_ends rest
```

## 3. The code

Replace `lines/src/lib.rt`:

```rust
#![targets("x86_64-linux")]
#![total]

//! Counts the lines of a text.

use steps::Steps;

/// The number of line ends in `text`, and the steps that the count took.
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

The clauses say: the whole answer, at most one step for each byte, and no memory, file or printing. `#![total]` adds
that the function ends and never panics.

The first line stays `x86_64-linux`, though the program is for Windows: a proof is about the Linux build whatever
the line says, see [from a proof to an .exe](proof-and-exe.md).

## 4. What is true in each round

A proof of a loop needs its **invariant**: what is true before each round. Here, what is counted and what is left
make the whole. Write `lines/proofs/Invariants.antt`:

```
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where

from Prim.Native.Nat use ◌+◌, ◌≤◌
from Rattle.lines.crate.given use count-given
from Rattle.lines.specs use line_ends
from native.List use length
from std.Path use ◌≡◌

-- True before each round: what is counted and what is left make the whole.
abbrev pub count {𝓁} : count-given {𝓁, _}
count = record {
  loop-byte = λ now.
    (now.found + line_ends now.byte-iterator ≡ line_ends now.text.now)
      × (now.steps + length now.byte-iterator ≡ length now.text.now)
      × (now.found ≤ now.steps);
}
```

`now.byte-iterator` is the list that `for &byte in text` has left. The last line says that the count can't overflow.

`lines/proofs/Lib.antt` chooses the **rule set**, the lemmas that are tried on every goal:

```
from RattleGenerated.Prelude use ThisTarget
mod proofs ⦃this_target : ThisTarget⦄ where

pub from Rattle.core.specs.Lemmas.Auto use auto as default_tactic
```

## 5. Try, then build

```
> coil trial lines
lines passes its trial. Only a build checks the rest, and gives a verdict.
```

A **trial** takes seconds and shows the open goals. No proof was written by hand: all goals closed by themselves.

```
> coil build lines
verdict: the whole crate is proved
```

Only now is the promise proved.

If a goal stays open, `coil` names it. Count carriage returns (13) instead of line ends (10), and `trial` says:

```
error: `count` has goals that its tactic doesn't prove
 --> crates/lines/src/lib.rt:9:1
    goal loop-byte-preserved, line 16 : ...
```

`loop-byte-preserved` means that one round of the loop doesn't keep the invariant. [proofs.md](../skill/references/proofs.md)
says how to find which part, and what to do then.

## 6. Is the promise strong enough?

A proof shows that the code meets the promise. It doesn't show that the promise says enough. Replace
`lines/bugs.toml` with wrong versions of the code:

```toml
[[bug]]
name = "none"
meaning = "the answer is always 0"
old = "(found, steps)\n}"
new = "(0, steps)\n}"

[[bug]]
name = "wrong_byte"
meaning = "carriage returns are counted, not line ends"
old = "if byte == 10 {"
new = "if byte == 13 {"

[[bug]]
name = "slow"
meaning = "two steps for one byte"
old = "        steps.one();\n"
new = "        steps.one();\n        steps.one();\n"

[[bug]]
name = "copies"
meaning = "the right answer, after a copy of the whole text"
old = "    let mut found = 0;"
new = "    let _copy = text.to_vec();\n    let mut found = 0;"
```

```
> coil bugs lines
none        refused: the proof doesn't fit                the answer is always 0
    the promise states `result.0` (ensures right): a change of it is forbidden
wrong_byte  only loop-byte-preserved                      carriage returns are counted, not line ends
    the promise states `result.0` (ensures right): a change of it is forbidden
slow        only loop-byte-preserved                      two steps for one byte
    the promise states `result.0` (ensures right): a change of it is forbidden
copies      refused: to_vec-_copy-allowed                 the right answer, after a copy of the whole text
4 of 4 bugs are refused: 1 by a promise or a mark, 3 only by an invariant or the proof
an invariant and a proof are no promise. Read whether one forbids: none, wrong_byte, slow
for 3 of them a line says what the promise states: if the bug changes that, the promise forbids it
```

Read the last lines. Three bugs were stopped by the invariant before any clause of the function was asked. Here the
clauses do forbid them: `right` allows one answer only, and `fast` one step for each byte.

Two more questions to ask:

```
> coil lazy lines
count  (0, Steps::none())  refused: returns-clause-right
0 holes in 1 function, 0 weren't tried. Of 1 lazy answers 1 are refused and 0 not tried

> coil promises lines
src/lib.rt            answer    ends      steps     memory    changes
  count               yes       yes       bounded   none      nothing: pure
every function says what it has to
```

`lazy` puts an answer that does no work into the body, and asks whether the promise lets it pass. `promises` lists
what each function says.

## 7. The program

Write `lines_exe/src/main.rt`:

```rust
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

`#![dialect(Rust)]` marks code with no proof, which checks each index and sum while it runs. Name the program and
its libraries in `lines_exe/WINDOWS.bazel`:

```
rattle_binary(
    name = "lines_exe",
    deps = ["//crates/lines", "//crates/steps", "@rattle//library/std"],
)
```

`//crates/lines` is the crate `lines` beside this one. The file is `WINDOWS.bazel`, not `BUILD.bazel`, because the
program has no proofs: `coil all` and `build` take a folder with a `BUILD.bazel` for a crate to prove.

```
> coil exe lines_exe lines.exe
note: this build checks no proof, so no theorem covers it
lines.exe: built in 0.99 s
> .\lines.exe three.txt missing.txt
3 three.txt
missing.txt: No such file or directory (os error 2)
```

No proof covers `main` or the `.exe`: test them as any program. See
[from a proof to an .exe](proof-and-exe.md).

A proof bounds steps, not seconds, stack or memory. Those are measured:

```
> coil new --extremes lines_extremes
> coil extremes lines_extremes
```

The first command makes a program with the worst inputs, to fill in, and the library `probe` beside it, which
measures. [examples/longest](../examples/longest) has a filled one.
