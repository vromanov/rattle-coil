# Writing Rattle code and promises

## Contents

- Which promise for which wish
- What no promise can give
- How to state a promise
- How to shape the code
- Count steps
- Speed and memory

## Which promise for which wish

| Wish | Promise | Works on |
|---|---|---|
| The answer is right | `ensures { ... result ... }` in terms of the input | every call |
| The caller must do something first | `requires { ... }` | the caller proves it, nothing checks it at run time |
| It always ends and never panics | `#[total]`, or `#![total]` for the crate | loops need a measure, recursion needs a size |
| A value is always valid | a `ghost` field in the struct (an invariant) | every value of the type |
| Steps come in order, once | a type without `Drop` that the next step takes by value | the compiler refuses a forgotten or repeated step |
| It takes few steps | count them [in the proof alone](#count-steps), and bound the number | `ensures fast { 2 ^ result.1 ≤ 2 * length items.now + 1 }` |
| It takes no new memory | `spec { λ run. limited_to (λ _ _. no_effects) this-clauses run }` | the function and all it calls |

The `spec` line has one `_` for the call and one for each parameter. It is refused beside the function's own `#[total]`,
so put `#![total]` at the top of the crate. `no_effects` bans panics, system calls, threads, new pages and the heap's abort.

## What no promise can give

- Seconds. "Nothing bounds how long the executable takes", say the documents. Measure.
- Constant time, and anything else about caches and side channels.
- Enough stack. A deep recursion can still overflow it, so bound the depth yourself.
- Anything about what the promise leaves out.

## How to state a promise

- **Describe the result by the input, not by the code.** "The rectangles cover the window" survives a rewrite.
- **Promise the order and the size too.** "No overlap, no gap" accepted a layout with its halves swapped.
  An inductive `data` in `specs/` that says how the whole is made from its parts closed that hole.
- **Promise what makes the result good, not only valid.** The search for a cut had to promise "first item past the half".
- **Beware of an empty promise.** `requires { false }`, or `length sizes ≡ 0 → ...` by mistake, proves anything.
  Call the function from a proved caller, and break it with `bugs`. `ensures { ⊤ }` says nothing.
- **Write an equation, or both directions.** `result ≡ specs.f input` has no hole. `result ≡ true → ...` alone accepts a function that
  always says `false`. A refusal needs a clause too: it happens only if the input is malformed, or there is no room.
- **Try a lazy body without its proofs**: `coil lazy CRATE` does it for each function, and says `HOLE` where one is proved. If it doesn't try a function, look for a lemma in `proofs/` with the function's name and rename that.
- **A name in a pattern binds a variable.** `Some LIMIT`, `Some 1u8`, `Some -1` and `Some 'a'` match any `Some`. Write
  `result ≡ Some types.LIMIT`. The authors list all such traps: `show rattle/docs/THREAT_MODEL_DETAILS.md:110-203`.
- **Give each clause a name**: `ensures inside { ... }`. The open goal then says which one fails.
- **A constant in the promise is not checked by it.** A wrong colour stood in the code and, copied, in the promise, so the proof passed.
  Write a constant in the form of its source, `0x1e1a18` and not `1972760`, and compare the two lists with a script.
- **Say where a rule stops.** `share` is exact below `2 ^ 96` and rounds above, and its clause says so.
- **Put every notion with a name into `specs/Lib.antt`**, with one line of English above it. The promise must read as a sentence.
- **A text in a spec is the list of its bytes**: `[ 114, 105, 103, 104, 116 ]`, with `-- "right"` above it.
  `py -I -c "print(list(b'right'))"` prints the numbers. `"right"` is no list: it is a `String`, which names a system call.

- **Choose the form that makes Rattle ask.** It checks an index, an overflow and an end, and says nothing about the stack.
  A loop with a fixed array of what waits turns the depth into an index, so forgetting it is an error.
  For the layout this was also 6 to 24% faster than the recursion: go into the first half, let the second one wait.
- **Let the machine look for the worst input, on the real code.** Run every list of up to 8 items with values from 0 to 3, count
  steps and depth, and print the worst for each length. If it grows like `n` where you expect `log2 n`, something is wrong.
  This found the layout's deep recursion in 18 ms, with no guess about zeros. It misses what needs large values or many items.
  For those only the proved bound helps. A model in Python is for the time before there is code: it can differ from the code.
- **Promise what each event does, not only what stays valid.** "Only an active element is pressed" let Enter do nothing at all.
  One notion in `specs/` with a line for each event closed it: `Does Press old new pressed = (pressed ≡ old.focus) × (new ≡ old)`.

## Run the real code on many inputs

For a program, `coil exe` or `coil run` is enough. For a library, make a program without proofs beside it: a
`WINDOWS.bazel` that names the library, and `src/main.rt` with `#![dialect(Rust)]`, which reads one input a line from
standard input and prints one answer a line. A script makes the inputs, asks the program once, and compares each answer
with a model written from the problem, not from the code. In Coil's repository, `examples/luhn` has both, `luhn_try`
and `test_luhn.py`: 627,838 answers in 5 s.

## Your types in specs

A `struct` or an `enum` of the crate is in `specs/` under its name, from `Rattle.CRATE.types`. Each variant is a
name of its own, so name the variants apart from the prelude's `None` and `Some`.

```rattle
#[derive(Clone, Copy, Drop)]
pub struct Line { pub number: usize, pub len: usize }

#[derive(Clone, Copy, Drop)]
pub enum Top { NoLine, OneLine(Line) }
```

```antt
from Rattle.lines.types use Line, Top, NoLine, OneLine

-- A record is built field by field, and a field is read with the type's name.
abbrev pub line : ℕ → ℕ → Line
line number len = record { number = number; len = len; }

abbrev pub longer : Line → Line → Bool
longer one other = ltb (Line.len other) (Line.len one)

abbrev pub listed : Top → List ℕ
listed NoLine = []
listed (OneLine first) = [ Line.number first ]
```

A clause then reads `specs.listed result ≡ ...`.

## How to shape the code

- **Give the body of a hard loop its own small function with a contract.** The default tactic then proved the step and most of the loop.
  For the pass over a window's elements about 90 lines of lemmas went away, and three loops share the step.
- **Pure inside, IO at the edge.** Pass a large value in and return it changed. Copying it is about 1,750 times slower.
- **Let a list be its own queue.** What has to be visited stands in the list already: move a mark through it, and let new items go to its
  end. That replaced a queue of folders and a recursion over nested tiles, and it takes no memory. Bound the loop by levels, or by the
  length before each round, so that it has a measure.
- **Let a function return what the caller would have to subtract.** `largest` gives the sum of the small items, so nothing goes below 0.
- **Share work between threads without a lock.** `thread::join(a, b)` gives back what both closures return, and each closure has a contract.
  Cut a list in halves, join the answers in order, and the result is that of a single thread. Never cut a single item: a round with one
  folder started 7 threads, and a chain of 1,000 folders took 863 ms in place of 1.6 ms.
- **Leave out `Drop` when a value must not be forgotten.** A type without it has to be used up, or the code doesn't compile. This is the cheapest
  promise there is: no clause and no proof. It works for a next step, for a count that the caller has to add, and for what Windows lends: a handle that is not given back, an early `return` and `mem::forget` then don't compile,
  also in a crate with `#![dialect(Rust)]`. The compiler checks this, so it needs no proof.
- **`limited_to` can name the calls of Linux only**, such as `call_on "write" 2`. The Windows port has one call for all functions.
- **Say "nothing changed" about the whole value.** A part that asks for no new picture promises `self.new ≡ self.old`, not only that it looks the same.
  Then a program made of parts can promise the same about itself.
- **Give a method of an `impl Trait` its own `spec ... no_effects`.** It may stand there though the trait has none. Without it a `view` that allocates passes.
- **Prove how the program uses the system.** A trait with contracts, as `Folders` in `crates/scan` of the [disk map](https://github.com/vromanov/diskmap): the proof then holds for
  every answer of the disk. Or declare the system's function in an `unsafe extern "C"` block with a contract, as `crates/listing` of the disk map
  does. The verdict takes it as an axiom and prints it. One false axiom makes the whole verdict worthless,
  so test each one on the real system: a probe made 195,207 calls. Claim only what the vendor's documents promise.
  A raw pointer without a starred clause is taken as "touches nothing there": take a `&mut`.
- **Forbid a made-up answer of the system with a sealed relation.** A function that passes a call on could return `None` and never ask: its contract
  had nothing to say "Windows gave this". Define `pub Opened : (name : List ℕ) → (handle : ℕ) → Type 0` as `⊤` in a module of its own, neither `abbrev` nor
  `unfoldable`. The axiom ensures it, and the function's contract asks for it. Only the call can give one: `tt` and `unfolding` were both refused.
  An answer that can come twice also names the state before and after the call, so that asking again and dropping the first answer is refused.
- **Take what the computer has as an input.** Processors, memory and drives come from the system as a number, and one proved function of that number decides. Its promise says that
  the answer lies within what is there. A constant "the first eight processors" worked on the developer's computer, and no program started on one with four.
- **Take `as u32` of a `BOOL`, `int` or `DWORD` that Windows returns.** The upper half of the register can hold anything.
- **Give a parser real input besides its proof.** A function that refuses everything ends and never panics. A reader of NTFS passed a small image and
  refused a real disk, whose table was in 118 pieces. Make inputs with each rare shape: in pieces, spread over records, empty, cut off.
- **Keep `main` thin.** `#[unconfined]` code can do IO and can promise nothing. Two of two bugs in `main` went unnoticed.
- **Write plain loops with an index or `for`.** In the layout (5 functions) the default tactic left only 4 goals open.
- **Index and arithmetic have no run-time check in a `.rt` file.** Each one is a goal instead.
  A `.rs` file is in the Rust dialect: it checks at run time and panics.
- **A panic ends the program, and nothing catches it.** `std::panic::catch_unwind` compiles and never gives an `Err`: a division by zero in it
  ended the run with SIGILL. Prove that no panic happens, or run the risky part as a process of its own, and read how it ended.
- **Compute in a wider type.** `length as u128 * part` needs a bound on `part`, or a shift for huge values.
- **If a bound depends on an open problem, check at run time.** Example: nobody can prove that `3 * n + 1` stays small.
- **Give a handle a generation.** An index into a pool proves nothing about a removed item.
- **Prefer `match` and `let else` to `unwrap`.** In total code `unwrap` is a goal.

## Count steps

A contract speaks of the result, not of the time. So a function with a loop returns how many rounds it made, as a `Steps` that exists only in the proof.
The library is `steps`. A crate has it as a crate beside its own, and depends on `//crates/steps`. `coil new` puts it
there as `../steps`, unless a folder of that name exists. [rattle-base](https://github.com/vromanov/rattle-base)
has the same library in `crates/steps`: for a crate that exists, copy that folder beside it. `crates/bisect` there uses it.

```rattle
let mut steps = Steps::none();
for &item in items {
    steps.one();                      // the first statement of each loop
    let (found, more) = count(items, item);
    steps.add(more);                  // forgotten, this doesn't compile
}
(answer, steps)
```

- **Begin each loop with `steps.one()`.** No proof forces it: under `ensures fast { result.1 ≤ .. }` a loop that never counts is proved
  too. `coil promises` does: in a function that hands `Steps` on, a loop that doesn't start with it is `MISSING`. Where the number is
  exact, write `≡`. It refuses the forgotten round.
- **Put the count into the loop's invariant.** For `while i < ..`: `now.steps ≡ now.i`. For `for &item in items`:
  `now.steps + length now.item-iterator ≡ length now.items.now`. For halving: `(now.high - now.low) * 2 ^ now.steps ≤ length now.items.now`.
  `known.none-steps.ensures.value` says that it starts at 0, and `ap (λ steps. 2 ^ steps) known.none-steps.ensures.value` that the power starts at 1.
- **A bound that is worse than you thought is a finding.** The parser of a listing had `length ^ 2`, since the names of a broken chain can overlap.
  Don't write the large bound: refuse the overlap, and the bound is the length.
- **Give the smallest bound that is true.** The loop's measure gives one for nothing, and it can be useless: a search had `high - low`, which is a million
  rounds for a million items, and a scan had `2 ^ 32`. A slow search with the right answer passes until `fast` says log2.
- **A function without a loop can be slow too.** If it calls one that has a loop, it passes the steps on: until then `promises` shows a gap.
- **Each function that returns `Steps` bounds them.** With no `ensures fast` the number can be anything, also in a function that only hands
  them on. `promises` shows a gap for it.
- **It is free.** `lower_bound` had the same 20 instructions with the count and without. A function with a call in its loop got 16 bytes more of stack.
- **A call of `std` or of Windows counts as nothing.** `Vec::push` can copy the whole list. Say so, and measure.

## Speed and memory

Measured against the same program in Rust with `-O3` and AVX2 on one desktop computer:

| Work | Rust | Rattle |
|---|---|---|
| hashing, sorting, tables, matrices | same | same |
| many small allocations (trees) | 636 ms, with mimalloc 93 ms | 145 ms |
| locks | 347 ms | 105 ms |
| arithmetic with run-time checks | 335 to 389 ms | not needed after a proof: about 205 ms |
| memory of the disk map | 34 MB | 68 MB |

- **Run the worst inputs for real, with `coil extremes CRATE`.** Proofs say nothing about the stack or the seconds.
  `coil new --extremes FOLDER` makes such a program, and the library `probe` beside it. Without arguments the program
  prints one line for each case, with how its time and its memory may grow: `tile:zeros nlog 0`. Time is `1`, `log`,
  `n` or `nlog`, memory is `0`, `1` or `n`. With `CASE N` it builds that input and gives the work to `probe::measure`.
  - One case alone: `coil run CRATE CASE N` prints the middle time in ns, the KB that it took at most, and the KB that it kept.
  - A Windows program built by `coil` has 63 MiB of stack: its `.exe` header says 64 MiB, and 1 MiB of it holds the arguments.
    `extremes` tries each case with 1 MB, in a copy with another header, and says so. With 63 MiB a recursion of 100,000
    levels with 256-byte frames passes, and it fails only later, on larger data or on a thread, which has 2 MiB. Each case is a
    process of its own.
  - The tool judges the growth from 10,000 to 1,000,000 items, not the seconds. So a slow computer changes nothing.
  - `takes KB` is the most memory that the work took at once, without its input. `keeps KB` is what the last two of five rounds left behind: a leak,
    or a list with no limit. Three planted bugs were caught: a hidden copy, a list that grows each round, memory that grows like n * n.
  - Less than 1 MB is noise, and a block that was freed before and is used again doesn't show. `no_effects` has neither weakness,
    so prove it where you can, and measure what has to take memory: `add`, `insert`, `grow`.
  - Shapes for a list: all equal, all zeros, zeros and then a 1, a 1 and then zeros, a 1 in the middle, doubling, all the largest.
    For a tree: flat, each inside the last, only the last one usable, all hidden.
  - Work that starts threads needs 25 rounds. The allocator's reserve for them grows for about 12 rounds, and after 5 it looks like a leak.
  - Its first run on five proved libraries found two shapes that made a search 1,000 times slower. Nobody had thought of the second one.
- **Bound the steps in the contract, and measure the seconds.** Both checks are needed.
  The slow search gives the same answer as the fast one, and only the clause `fast` refuses it.
- **To show that something costs nothing, compare the machine code.** Put both forms into one program with `#[inline(never)]`, build it with `-O3`, and
  compare `objdump -d --no-show-raw-insn --no-addresses --disassemble="CRATE::NAME"` of the two. It says more than a timing within the noise.
- **A capacity is not in the contract of `Vec`.** `Vec::with_capacity(n)` promises only an empty list, so a function that makes room for a number that a
  file or a pipe claims passes `build`. Fill a list only with what has arrived, and run a claimed length of `u32::MAX` through `extremes`.
- **Keep the element of a long list small.** A second number for each node grew it from 32 to 40 bytes, and the peak of a scan from 111 to 142 MB, because
  a growing list holds the old and the new blocks at once. A list of its own beside the nodes gave 111 MB again.
  Fill the second list after the first, not in turns: it gets the blocks that the first one left, 3 MB less here.
  In a Windows program a list that grew from nothing beside large ones left 9 MB of holes in the heap. Room for 1 MB or more at once removed them.
- **Measure memory in 7 or more runs, in turns with the old program.** One run of the disk map swings by 10 MB, more than most changes.
- **Let the caller own the buffers.** A function that takes `&mut [T]` and has `no_effects` cannot allocate.
  Allocate at the start, and reuse.
- **Keep foreign calls out of a library that others prove with.** A program counts a library whole, so one function that calls Windows makes each program
  above it fail with "foreign or which its crate's theorem leaves out", also if it never calls that function. Put the call into a crate of its own, or write `sliced = True`
  into the library's rule. With it the program is `proved, if these hold`, with the foreign functions in the list. `measure` in rattle-base does so.
- **Time a crate** with a second crate, a `rattle_binary` with `proved = False, o3 = True, whole_program = True`, and `coil run`.
  Pass inputs and answers through `std::hint::black_box`, and take the median of several runs.
- **Compare fairly**: the same algorithm, the same instruction set, equal answers, the median of several runs, both programs in turns.
  Look at the spread before you believe a median. Two equal programs differed by 17% while something else kept the machine busy.
- Rust's `cargo` reads `.cargo/config.toml` from the current folder. Run it as `env -C PROJECT cargo ...`.
