# The promises that all code keeps

## Contents

- How to use this list
- 1 Pure
- 2 Right
- 3 Fast
- 4 Small
- 5 Convenient for the person
- 6 Safe at the edge
- What stays outside every promise

## How to use this list

`check promises CRATE` shows which function lacks a promise. A gap is closed by a clause, or by a line that says why not:
`/// Steps: ...` or `/// Memory: ...`. A clause is proved. A line is only read.
So `promises` shows a bound of steps or of depth that only a line says as `unproved` and counts it: prove it with `ensures fast` or
`ensures depth` on a counter, or report it as not proved.

The last column says who refuses code that breaks the rule. "Tried" means that a deliberate bug was refused here.

| Who | Means |
|---|---|
| Rattle, tried | a proof fails. Examples are in `../diskmap/rattle/patterns` |
| Rattle | it can be stated and proved, and nobody has tried it here |
| audit | `check promises` |
| test, measure | no proof covers it |

## 1 Pure

A pure function reads its arguments and returns a result. It changes nothing, and the same arguments always give the same result.

| Rule | How to write it | Who |
|---|---|---|
| Everything that decides is pure | arguments by value or `&`, and `limited_to no_effects` | Rattle, tried |
| A program is `update(state, event) -> state` and `view(state) -> picture` | IO only passes events in and draws pictures | Rattle, tried |
| No hidden state | no `static`, `Cell`, `Atomic`, `Mutex` or `Rc` in the pure part | **audit only** |
| Time, chance, settings and files are arguments | the edge reads them and passes them in | Rattle, tried with the clock |
| A function that changes something says all that stays | `ensures { values.new ≡ set values.old index value }` | Rattle, tried |

**The hole:** Rattle accepts a function that changes a global counter or a `Cell`, even with `no_effects`. So run the audit.
The audit reads one crate's text. It misses a type from another crate that hides a `Cell`.

**The price**, for one change, measured here:

| How | Rust | Rattle |
|---|---|---|
| small state: in place, or old one in and new one out | 1.5 or 4.6 ns | 1.1 or 1.0 ns |
| list of 65,536: in place | 0.9 ns | 1.1 ns |
| list of 65,536: `Vec` taken by value and returned | 1.7 ns | 0.9 ns |
| list of 65,536: copied | 2401 ns | 1926 ns |

**Pure must cost nothing.** A pure form that is slower or takes more memory than the change in place is refused, not discussed.

- Take a large value by value, change it and return it. The caller can't use the old one again, so nothing is shared.
- `no_effects` makes this a proof: it accepts the passed `Vec`, and it refuses `values.clone()`. See `with_item`.
- It misses a large array by value, such as `[u32; 65536]`, which is copied on the stack. Pass that as `&mut`.
- A function in the hot path can take `&mut`, if its contract gives the whole new value.

## 2 Right

| Rule | How to write it | Who |
|---|---|---|
| The answer is described completely | an equation, or both directions. A lazy body such as `return 0` must break a clause also when its own proofs are taken out | Rattle, tried |
| A refusal has a reason | `result ≡ None` only if the input is malformed or there is no room, and the contract says which | Rattle, tried |
| It ends, and never panics | `#![total]` | Rattle, tried |
| A wrong state can't be built | private fields and a `ghost` invariant | Rattle, tried |
| An error changes nothing | `result ≡ Err e → self.new ≡ self.old` | Rattle, tried |
| Undo gives back exactly what was there | `undo (change x) ≡ x` | Rattle, tried |
| What is saved loads the same | `load (save x) ≡ x` | Rattle, tried |
| Doing it twice is doing it once, where a user can click twice | `f (f x) ≡ f x` | Rattle, tried |

## 3 Fast

A proof bounds the steps. A measurement gives the seconds. Code needs both, because each misses what the other sees.

| Rule | How to write it | Who |
|---|---|---|
| Each loop and recursion has a bound on its steps | count them: `ensures fast { 2 ^ result.looks ≤ 2 * n + 1 }` | Rattle, tried |
| The bound is the best known for the job | the table below | review |
| Work follows what changed, not what exists | steps `≤ c * length changed`, and no change means no steps | Rattle |
| The thread of the window never waits | `no_effects` on all that a frame calls. It bans IO, locks and threads | Rattle, tried with IO and a thread |
| Nothing is computed twice | keep the result in the state | review |
| A frame fits its time: 16.6 ms at 60 Hz, 6.9 ms at 144 Hz | a benchmark with a stored result, median of several runs | measure |

| Job | Bound |
|---|---|
| find in a sorted list | `log2 n` |
| find by key | constant on average with a hash table, `log2 n` in a tree |
| find by handle | constant |
| sort | `n log2 n` |
| read or sum all | `n`, once |
| the same after one change | `log2 n` or constant, not `n` |

"Fastest possible" can't be promised. A proof shows that this code takes at most so many steps, not that no other code takes fewer.
A bound in steps also hides the cost of one step: memory that is far apart, small allocations, branches. Measure those.

## 4 Small

| Rule | How to write it | Who |
|---|---|---|
| A function takes no memory | `limited_to no_effects` | Rattle, tried |
| If it must, it says for what | `/// Memory: a sum for each size.` and `length result ≡ ...` | audit, Rattle |
| Frames and other hot paths reuse the caller's buffers | arguments `&mut [T]`, with `no_effects` | Rattle |
| Every list, cache, queue and log has a limit | a `ghost` field: `bounded: { length items ≤ 64 }` | Rattle, tried |
| What was taken is given back | a type without `Drop` can't be forgotten | Rattle, tried |
| Large input is read in pieces | the buffer has a fixed size | Rattle |
| No recursion over data. What waits stands in an array of fixed size | `waiting[top] = ...`: Rattle refuses it until `top < 64` is proved | Rattle, tried |
| A recursion that has to stay has a proved depth | `ensures depth { ... }`. Nothing proves that the stack is enough | audit, Rattle for the depth |

**It happened here.** The layout was proved: no gap, no overlap, it ends. Then 9,999 empty files and one of 1 byte crashed it with
"overflowed its stack". The group weighed 1, `1 / 2` is 0, so each cut split off one file and the recursion got 10,000 deep.
No promise spoke about the depth, so no proof failed. The same walk as a loop with an array of 64 places is refused at once:
`goal in_bounds-waiting : top < 64`. So write it as a loop, and the compiler asks the question that a person forgets.

## 5 Convenient for the person

| Rule | How to write it | Who |
|---|---|---|
| Each action answers within 100 ms, or shows progress | longer work runs outside the window's thread | measure |
| Long work can be stopped, and stopping changes nothing | the same promise as for an error | Rattle |
| Input is never lost | after an error `state.new.text ≡ state.old.text` | Rattle |
| An error says what happened, what is unchanged and what to do next | each error variant has the three texts | test |
| The keyboard reaches everything | Tab visits each active element exactly once | Rattle |
| Focus is always on something visible | an invariant of the state | Rattle |
| The same state gives the same picture | `view` is pure | Rattle, tried |
| Nothing is cut without a sign | text that doesn't fit ends with "…" and shows in full on demand | Rattle for the width |
| The system's settings count | dark theme, scale, language, less motion | test |
| Whatever deletes asks first, or can be undone | the action takes a value that only a "yes" makes | Rattle |

## 6 Safe at the edge

| Rule | How to write it | Who |
|---|---|---|
| Outside data is checked once, where it enters | `parse(bytes) -> Result<Valid, Error>`, and the core takes only `Valid` | Rattle |
| Input has a size limit | check before reading it into memory | Rattle |
| The system is called as its documents ask | a trait with contracts, or `extern` functions whose contracts the verdict lists as axioms | Rattle, tried with a trait |
| A program can do only what it is for | `limited_to` with the system calls that it needs | Rattle |
| A file is replaced whole or not at all | write a new one, then rename it | test |
| A secret never reaches a log or a picture | a type of its own with no way to text | Rattle |
| Locks are taken in one order | `Mutex<T, Leveled>` | Rattle |

## What stays outside every promise

- `main` and other `#[unconfined]` code. Keep it so thin that reading it is enough, and test it.
- The meaning of the promise. A person reads it, and `bugs` breaks it.
- The operating system, the driver and foreign libraries: their contracts are assumptions.
- Seconds, caches and the size of the stack.
