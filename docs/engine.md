# What "proved" is worth

## The contracts against the known traps

The contracts and `specs/` of all libraries were read on 2026-12-25 against "Contracts that mislead" and "Known holes" in Rattle's `docs/THREAT_MODEL_DETAILS.md`. No pattern binds a constant or a literal, no `requires` names `.new` or contradicts itself, no clause is cut by `--`, and no file of `specs/` runs a tactic.

| Place | Trap | Harmful here | Why |
|---|---|---|---|
| `Standing` and `Full` in `map` | says less than it reads | yes, repaired | `Full` says now how each tile came into the list |
| `Does (Moved ..)` in `map` | says less than it reads | yes, repaired | the size and the DPI stay |
| `Clicked`, `Keyed`, `Erased` in `app` | says less than it reads | yes, repaired | `ClickNames` and `TypeNames` say which target is named |
| `add`, `grow`, `remove` in `tree`, `add` in `scene`, `draw` in `window` | says less than it reads | yes, repaired | see the promises above |
| `Folders::tell` in `scan` | `ensures { ⊤ }` | no | it only tells, and what it is told is in its `requires` |
| `Draws` in `map` | an existential over `Picture` ignores its invariant | no | the clauses fix the commands and the texts of both pictures that it names |
| `total_if` of `scan` | a quantifier reuses the parameter's name `tree` | no | every tree is meant |
| `field`, `types.DOT` | a constant is whatever the code defines | no | the promise is that only the length shows, which holds for any dot |
| `-` and `/` in clauses | `-` stops at 0, a division by 0 gives 0 | no | a `requires`, a condition or an invariant keeps each one in range, or the code saturates too |

`no_effects` also bans panics, system calls and threads. It can't bound the stack, so the depth of the tree gets its own limit.

## What the proof says about the Windows program

One compiler proves and makes the exe, built here from the port's sources. Its verdicts are about `x86_64-linux`, and it can compile the same MIR for Windows. No theorem covers `diskmap-rattle.exe` or its runtime.

For `rattle/whole`, the machine code of each function in the `.exe` is that of the proved Linux program: 714 of 714 functions, tried on 2026-12-25. 19 of them call the system
layer, which is another on Windows and has no proof. [proof-to-exe.md](proof-to-exe.md) says how.

| Question | Answer |
|---|---|
| Can the exe get a verdict of its own? | No. It needs a proved model of Windows, a runtime and a linker, and the port has none of the three |
| What is the best that one can say? | "The functions are the proved ones. The runtime, the linker and Windows are trusted." For `rattle/search` and a layout probe, both compiled targets matched the usual output on the tested inputs. [proof-to-exe.md](proof-to-exe.md) records 64 equal layout triples and a repeated search comparison on 2026-12-25 |
| Would the same proofs hold for Windows? | The official `verdict --mir` and the port `compile` produced Windows and Linux programs from the same MIR. This is not a verdict for the Windows runtime. The disk map was not tried |

So the engine keeps everything that decides in the proved libraries. The part that calls Windows stays thin and is tested by comparing pictures.
