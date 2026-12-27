# Answering open goals

`coil docs rattle` has the syntax, the block of imports and the naming of goals. `docs errors` explains messages.
This page has only what cost time in practice.

## Contents

- Files
- The steps
- Tactics
- Traps
- A loop that builds or adds up
- A buffer of the caller, `out: &mut [T]`
- State that only the proof sees
- A type with a parameter and an invariant

## Files

| File | Holds |
|---|---|
| `specs/Lib.antt` | the notions that contracts use |
| `proofs/Invariants.antt` | for each function: `loop-x`, `loop-x-measure`, and `f-size` of a recursion |
| `proofs/Lib.antt` | the default tactic, and one answer for each goal that it leaves |
| `proofs/NAME.antt` | lemmas about lists and numbers only, with `pub mod NAME` in `Lib.antt` |

Always have this line in `proofs/Lib.antt`, or a rule set with your lemmas, see [the steps](#the-steps):

```antt
pub from Rattle.core.specs.Lemmas.Auto use auto as default_tactic
```

A lemma file is imported as `Rattle.CRATE.crate.proofs.NAME`, and `specs` as `Rattle.CRATE.specs`.
A contract in another crate names them with `ghost { from Rattle.scene.specs use Active };` and
`ghost { from Rattle.scene.types use Node as Item };`. A type needs another name there if the code has a `use` for it too.

## The steps

**Rattle goes first.** A goal with a proof by hand is one that Rattle never tries. So write none before `trial` prints the goal as open.
Then go from cheap to dear, and stop at the first that works: one line of `omega (facts)` or `grind (default_tactic, facts)`, a lemma that exists
(`look`, or in `specs/Lemmas.antt` of a crate beside this one), a new lemma.
**Give Rattle your lemmas.** It uses only what stands in `default_tactic`. Put each lemma that you prove there, above the answers, and run `trial`
again before you answer a goal by hand:

```antt
from Rattle.core.specs.Lemmas.Auto use auto

pub ruleset default_tactic = (auto, append-nil, append_assoc, digits.reads_on, digits.smaller)
```

Measured in `words` of rattle-base: of 16 goals answered by hand, Rattle alone closes 4, and with the crate's 8 lemmas 11. `build` proves it so too, and the
proofs shrink from 363 lines to 213.
**Begin with the authors' own sets.** `docs rattle`, "Answering goals", has a table: which set for which code. `with_elements` and `with_lists` (`Rattle.core.specs.Lemmas.Auto`)
for slices, lists and `==`, `at_bound` (`Rattle.core.specs.Lemmas.Unsafe.Elements`) for an index inside of a slice, `with_powers` for `1 << k`, `digit_laws` and `bit_laws` (`native.Bits`),
`with_iterators`, `with_maps`, `lanes` for SIMD, `signed`. It is easy to overlook them and to name `at_bound` by hand. With the first three in the
set, 19 of 72 hand proofs in six libraries became needless, in `tree` 11 of 14, in `button` and `list` none. What they cost a trial isn't measured yet, so measure it.
**Before the proofs, the design.** `docs large` is one page: settle the promise, run and time the code before you prove it, write the plain version first, put the mathematics into
lemmas that cite no goal, and keep guesses out of the proof by a check of their result. It calls proofs redone after a change of design the largest avoidable cost.
**A goal that closes by itself can still be dear.** `coil trial CRATE --cost` names the 10 declarations that take most
checking steps. A dear one gets cheaper by a proof that names what `grind` has to search for.
In `map` of the disk map the `zooms` clause of `Browser::point` takes 3.6 million steps: `grind` has to find which branch
returns a zoom, and that the map promises it fits. Ten lines say both and take 8 thousand:
`λ zoom moves. elim known.match-area.branch [ inl way ↦ known.update-area.ensures.fits zoom (..) | inr way ↦ absurd (..) ]`.
Write such a proof only where the steps matter. It costs two things: `coil needless` calls it needless, and `coil bugs`
says `the proof doesn't fit` where it named the clause before.
**What you prove by hand has to serve the next goal.** The answer to a goal, `f-returns`, fits this one place, and Rattle can't use it elsewhere. So take
its general part out as a lemma about your notions, put that into the rule set, and look whether the goal and its neighbours now close by themselves.
Keep in the rule set only lemmas without which a goal comes back.
A new lemma can also break a goal that was closed, as `append_assoc` did in `draw_header` of the disk map: after each one run the whole trial.
**Which lemmas belong in the set.** Those that close a goal, whoever wrote them: your own, the authors' and those of `List` or `Bits`. Never add all ready
sets that fit the code at once: one lemma can lead a proof away from another, and then nothing closes. `coil find` proposes a lemma for an open goal, and
nothing else proposes one. Tried on `scan` of the disk map: with the crate's own lemmas alone no hand proof went, and with those that `find` names 11 of 34 went.
A lemma can be needed though no finished proof names it, since it also steers the search. In `judge` of rattle-coil 5 goals stay open without `swap_permutes`,
and none of the found proofs names it. So only a trial without a lemma tells whether it can go.
**State once in the body what two goals need.** `prove! { cluster ≡ specs.cluster_bytes bytes.now };` adds the goal `prove`, and every goal behind it has the fact
`known.prove`, also those that Rattle proves itself. A second one is `known.prove-2`. It never runs, and it is no part of the promise. Tried on `boot_sector` of `ntfs`:
four answers each derived the same two facts. With two `prove!` they are derived once, the proofs went from 37 lines to 22, and one of the answers wasn't needed any more.
The claim is AnTT text, so a variable called `record` or `open` can't stand in it. Look for it when two answers of one function begin with the same `let`.
**A crate hands its lemmas on in one set.** `pub ruleset shared = (in_front, below)` at the end of `specs/Lemmas.antt`, where `below` is the set of the crate
under it (`from Rattle.steps.specs.Lemmas use shared as below`). The next one writes `from Rattle.buffer.specs.Lemmas use shared` and
`default_tactic = (auto, shared, ...)`. Tried over two crates. Only lemmas about the crate's own words belong there: 100 lemmas `a ≤ b → ... ≤ b` that nobody
needed made a goal fail that was proved before, since a search stops after 1,000 lemmas that fit. A lemma that many goals fit is named where it is needed.
**A lemma can serve other crates too.** `proofs` can't be imported by them, `specs` can. Put the lemma into `specs/Lemmas.antt` (`mod Lemmas where`, and
`pub mod Lemmas` at the top of `specs/Lib.antt`). The other crate writes `from Rattle.CRATE.specs.Lemmas use NAME` above its rule set. Tried: with a
lemma of `buffer` the crate `words` is proved, and without it two goals stay open.
After a change of a promise, an invariant or a lemma, a goal can close without its old proof. **Run `coil needless CRATE --lemmas`** before you
commit a library: it takes out all hand proofs of goals on a copy, and names those whose goal doesn't come back and the lemmas that nothing uses.
Of the rule set it leaves out the lemmas that no proof names: if the trial passes without them, they can go. If it doesn't, and they are at most 4, each is also
tried alone. A lemma that a proof names is never tried. `--write FOLDER` puts the slim files there. It takes no lemma out of a file, and `build` gives the verdict.
It takes 2 trials, and with `--lemmas` at most 6 more.
A theorem that is a promise in itself, such as `readable` in `draw` (each text has a contrast of 4.5), is called unused too: keep it, and say above it what it promises.
**Then your own small lemmas.** A lemma that says what one more step of a loop does (`has_snoc`, `read_at`, `take_all`) closes the same goal in many functions once it stands in the set.
In `plan` of rattle-coil 28 names in the set left 43 of 98 proofs by hand and 1,382 of 1,988 lines, and the trial got no slower.

A rule set has a price, since each goal tries its lemmas. Two libraries, tried: in `words` 8 lemmas took 150 of 363 lines away,
and 12 of 15 bugs were refused by a promise, before 3. In `layout` 4 lemmas took 86 lines away, no more bugs were refused by a promise, and a trial took
9.0 s, before 2.8 s. So the rule set is right for `words` and wrong for `layout`.

1. Read the goal's name: `place-returns`, `tile-loop-size-preserved`. It says which function and which step.
2. If the goal can be false, change the code, the invariant or the contract. `omega` prints numbers for which it fails.
3. If the invariant is too weak, add a conjunct at its end. The numbers `.0`, `.1` of the others stay.
4. Otherwise write a lemma about plain lists and numbers, and call it with facts from `known`.

```antt
pub place-returns-then-high-eq1 {𝓁} : place-returns-then-high-eq1-goal {𝓁}
place-returns-then-high-eq1 known =
  alone (at known.args.sums.now) known.args.area known.args.low known.args.high _ _
    (omega (known.if-high-eq1.is, known.requires)) known.push.ensures.value
```

Here `known.args` has the arguments, and `known.STEP.ensures.value` is what a call promised.
`known.if-....is` is a condition, and `known.LOOP.invariant` holds the invariant.

## Tactics

| Tactic | For |
|---|---|
| `omega (fact, fact)` | linear arithmetic, with facts from outside. A power with a literal exponent is a number |
| `grind` | equalities, `some x ≡ some y`, products of variables |
| `grind auto` | also unfolds the library's notions. Import `auto`. With facts: `grind (auto, fact, fact)` |
| `grind (lemma x y)`, `grind (lemma)` | a lemma as a fact. With its arguments it is that one equation. Without, `grind` looks for them among the goal's terms: if it finds no proof, give them |
| `absurd omega`, `absurd (grind only found)` | a case that cannot happen |
| `subst P equation fact`, `ap f equation` | moving a fact along an equation |

## Traps

| Message or effect | Cause and answer |
|---|---|
| `omega`: "the goal is not yet determined" | Put the fact into a typed `let`: `let last : a ≡ b = omega x in` |
| "this pattern's constructor `no` is no constructor of `ℕ`" | `no`, `yes`, `some`, `none` and other constructors can't name a variable, and `record` and `open` are keywords. With `open` the message is "neither a signature nor a definition" |
| "`unfolding` takes only names" | It stands on a line of its own, between a definition's signature and its first equation, with no `where` |
| the facts of a goal that has an answer aren't printed | Take a field that doesn't exist, `known.zzz`: the error lists all fields |
| one goal for a condition with `\|\|` | The branches are joined into one. Split on the fact with `grind`, or write two `if` in the code |
| "`auto` is not in scope" in `Lib.antt` | There it is called `default_tactic`: `grind default_tactic` |
| a helper such as `left` "does not unfold here" | Define it as `abbrev left : ...` |
| "this tuple pattern has 3 components, but ... has 4" | `×` is flat. Name every part |
| "can't infer `_`" | An argument that nothing uses. Drop it from the lemma |
| "`+` is not in scope" | Operators are imported by name: `◌+◌`, `◌<◌`, `◌^◌` from `Prim.Native.Nat` |
| "record ... has no field `len-high`" | The code changed, and the answer names an old step. This says nothing about the code |
| "`refl` is bound twice" or a wrong type after `refl` | Do not match on `refl`. Take the equation and use `subst` |
| "text of several lines must start below its `{`" | Put a long clause on its own lines between the braces |
| `0 + n` and `n` differ | Add `ap f omega ∙` before the fact |
| "`yes` is a constructor", "`no` is a constructor" | Name the variable otherwise |
| `with` in a lemma | There is none. Match in a `where` function, or `elim value [ | inl a ↦ .. | inr b ↦ .. ]` |
| "`lemma` is not in scope inside its own `where` block" | Make the recursive call outside, and pass its result in |
| "`x` is not in scope", and `x` is defined lower in the same `where` block | A definition in a `where` block must stand before its use |
| "`Levels` is already a name of this module" | A lemma file can't have the name of an imported notion |
| `elim f x [` | Parentheses: `elim (f x) [` |
| `take (i + 1) (x ∷ xs)` doesn't compute | State the lemma with `suc i`. `with_suc x xs i = refl` passes, the same with `i + 1` doesn't |
| `eqb (suc i) 0` doesn't compute | `ap (λ yes. cond yes ..) ((eqb-eq-false_iff i 0).1 proof)` |
| "has `std.List.length` (found)" after `use length-append` | `look` lists it twice. The prelude's `length` takes the one of `native.List` |
| "`bit_and` is not in scope", a numeral has no type | From `Prim.Native.Nat`. Add `{A = ℕ}` |
| products do not cancel | State `a * c + b * c ≡ (a + b) * c` as a lemma, proved by `grind` |
| "each part is inside of the page" stays open once a function places many parts | Place them in a function of their own that promises it for its whole list: `specs.EachInside page result.0`. In the gallery of the disk map six parts passed in one function, and a seventh did not |
| no fact in `known` has a name after `let Some((a, b)) = f() else` | Bind one name, `let Some(x) = f() else`. Then it is `known.f-x.ensures.value` |
| the goal is about a joined list | One lemma says that an item is in the front or in the back. Use it for both |

Three more, from code with threads:

| Goal or message | Answer |
|---|---|
| a lock limit in a closure that `thread::join` runs | A child thread has a limit that is lower by one. The contract says `cuts + 2 < this-call.lock_limit` |
| a recursive function and its closures need a size | Give the function `2 * cuts` and each closure `2 * it.less + 1` |
| a caller of a trait's method can't say that it ends | The trait states no `total_if`. The caller does: `(call : _) (disk : _) (path : _) → F-Folders.list-total_if call disk path` |

Three places where a fact hides:

- After `let area = self.items.sort..` or another call that got `&mut self.items`, what each item is below stands in
  `known.ranges-returned-items.items-facts.1`, not in the `range-...` of the step before.
- What a function promises that was passed as a key, such as `sort_unstable_by_key(place_of)`, is `made.lower.1`.
- The names of facts: write `known.zzz`, and the error lists them.

An answer names steps after variables, so a renamed variable breaks it. Rename first, prove later.
A change in a condition renames steps too: without its `&&`, `after-if-...` becomes `if-...`.

## A loop that builds or adds up

State the invariant from the end, and not from the start: "whatever the items that are left lead to, all items lead to it from the start".

```antt
loop-i = λ now. (end : Progress) → Counts (drop now.i now.nodes) now.now end → Counts now.nodes now.before end;
```

A step is then one fact about the first item of the rest, and nobody needs a lemma about a list with an item at its end.
After the loop the rest is empty, so `end` is the result. `count` and `heard` in `crates/scan` of the disk map are short examples.

## A buffer of the caller, `out: &mut [T]`

The contract says two things: what the first `n` items are, and that the rest stays as it was.

```antt
abbrev pub Kept : {A : Type 0} → ℕ → List A → List A → Type 0
Kept n old new = (length new ≡ length old) × (drop n new ≡ drop n old)
```

| Goal | Lemma |
|---|---|
| after `out[i] = x`, the first `i + 1` items are the first `i` and `x` | `take_written` in `Rattle.core.specs.Lemmas.Unsafe.Elements` |
| after `out[i] = x` with `i < n`, the rest is as before | `drop-set_of_lt` in `native.List` |
| an item of a part `out[..n]` | `at_take`, beside `take_written` |
| the rest after `m` items, when the rest after `n ≤ m` is known | `drop-drop` in `native.List` |

In a loop, the invariant has both statements with the counter in place of `n`. After the loop, `known.end-out` is the new value.

## State that only the proof sees

`std::algebra::Half` is a number that takes no room: `Half::pair()` gives two that agree, and `advance` or `update` changes both.
A function with a line `ghost change: { ℕ → ℕ };` takes an argument that only the proof gives, in `Invariants.antt`:
`impl-Steps-add = record { update-ghosts = λ now. record { change = λ count. count + now.more }; }`. Keep such a field in a `ManuallyDrop`, or the goal
`drop-..-allowed` stays open under `no_effects`. Its number is then `mine.value`. `Element` takes an algebra of your own.

A generic function that uses `Steps` needs a binder in its invariant and in each lemma of its goals, or the names don't fit. It comes from the library's
contracts: `from Rattle.steps.contracts use Steps-read-Hidden`, and then
`list {𝓁} : ⦃the-Steps-read : Steps-read-Hidden {𝓁}⦄ → (generics : _) → list-given {𝓁, _} generics`. `crates/listing` of the disk map has both.

## A type with a parameter and an invariant

`struct Queue<T>` with a `ghost` field asks for `Queue-is_parametric` in `proofs/Invariants.antt`: the invariant must not look at
the values of `T`. Copy the form from `coil examples is_parametric`.
