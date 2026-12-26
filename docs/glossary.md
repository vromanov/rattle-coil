# Words

| Word | What it means |
|---|---|
| **Rattle** | A [Rust-like language](https://github.com/anthropics/rattle) in which a function states promises and a compiler proves them |
| **crate** | A library or a program: a folder with `src/`, and `specs/` and `proofs/` where it has them |
| **promise**, **contract** | The clauses above a function's body. `requires` says what the caller has to know, `ensures` what is true afterwards |
| **goal** | One statement that has to be proved. A promise, an index or a sum gives goals |
| **trial** | A quick look at the open goals of one crate. It rests on earlier runs, and is no proof |
| **verdict** | The answer of a full build for a program: `the whole crate is proved`, or `proved, if these hold` with a list |
| **proved** | A full build checked the promise for every input. It says nothing that the promise doesn't say |
| **planted bug** | A wrong version of the code, written in `bugs.toml`, that the promises have to refuse |
| **invariant** | What is true before each round of a loop. The proof of a loop rests on it |
| **lemma** | A proved statement that other proofs can use |
| **rule set** | The lemmas that are tried on every goal of a crate, named `default_tactic` |
| **tactic** | A way to look for a proof |
| `total` | `#![total]`: the functions of the file end and never panic |
| `partial` | `#[partial]`: this function is left out of `total` |
| `unconfined` | `#[unconfined]`: this function may read files, print, start programs or end the process. Without the mark a proved function does none of that |
| `no_effects` | A clause: the function changes nothing outside of its arguments, takes no memory, and does no input or output |
| **dialect** | `#![dialect(Rust)]`: code without proofs, which checks each index and sum while it runs |
| **axiom** | A promise of foreign code that a proof takes for granted, such as one of a function of Windows. A verdict prints them |
| **AnTT** | The logic and its checker, on which Rattle's proofs rest |
| **toolchain** | The folder that `coil` works with: the compiler, the logic, the standard library and its proofs |
| **kit** | The part of the toolchain for Windows: the library `windows`, with Windows' own functions |
| **port** | [rattle-windows](https://github.com/vromanov/rattle-windows), the changes that let Rattle make Windows programs |
