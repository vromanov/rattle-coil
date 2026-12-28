# From a proof to an .exe, and what stays unproved

Two commands read the same sources:

```
coil build CRATE          # proves. Its verdict is about the Linux build of the code, whatever `targets` says
coil exe CRATE FILE.exe   # compiles a Windows program. It proves nothing
```

So `coil build` comes first, and `coil exe` says each time: `this build checks no proof, so no theorem covers it`.
A proved program without foreign code has a second way, [`--proved`](#how-close-the-exe-is-to-what-was-proved).

## What the proof covers

The compiler turns the source into a middle form, MIR, and the promises are proved about that form. A verdict is
about `x86_64-linux`. A crate says that with `#![targets("x86_64-linux")]`, and the same source compiles for
Windows.

## The `targets` line doesn't choose what is proved

| A crate says | `coil build` |
|---|---|
| `#![targets("x86_64-linux")]` | proves the Linux MIR |
| `#![targets("x86_64-windows")]`, a library | takes it, and proves the **Linux** MIR |
| `#![targets("x86_64-linux", "x86_64-windows")]` | takes it, and proves the Linux MIR only |
| nothing | proves the Linux MIR |
| `#![targets("x86_64-windows")]`, a program | refuses: `this crate doesn't support x86_64-linux` |

This was tried with each of these lines. A `.rs` module of the crate holds a constant that the two builds see
differently:

```rust
#[cfg(target_os = "windows")]
pub const FOUND: u8 = 1;
#[cfg(not(target_os = "windows"))]
pub const FOUND: u8 = 2;
```

A function returns it. For each library above, `ensures { result ≡ 1 }` was refused with `where result = 2`, and
`ensures { result ≡ 2 }` gave `verdict: the whole crate is proved`. A Windows program of the crate that says
`x86_64-windows` then printed 1: the `.exe` broke a proved promise.

So:

- A crate that you prove says `x86_64-linux`, also in a program for Windows. `x86_64-windows` alone proves nothing
  about Windows, and reads as if it did.
- What `#[cfg(target_os = "windows")]` selects isn't proved. Keep it out of what a promise speaks of. A `.rt` file
  refuses such a `cfg`: only a `.rs` file can have one.

`coil` says both beside the verdict, a line for each place, in `trial`, `build` and `all`:

```
note: crates/lines/src/lib.rt:1: `targets` names x86_64-windows alone, but the verdict is about the Linux build
note: crates/lines/src/target.rs:2: a `cfg` picks code by the target here, and what Windows gets isn't proved
```

With such a `cfg` the verdict isn't `the whole crate is proved`, but
`verdict: proved for Linux, but not what a `cfg` gives Windows`. The crates below count too.

## The standard library is the same on both

No file of the standard library has a `cfg`. It reaches the system by calls of Linux, declared with
`#[system_call = "openat"]` and the like, and in a Windows program the port's layer answers them. So no function of
the library has other code for Windows. What differs is all that is below those calls: files, threads, locks, the
clock, the program's arguments, and the memory that a list gets. The layer is tested, not proved.

## What it doesn't cover

| Part | Why |
|---|---|
| anything that no promise says | a proof covers every input, and only what the promise says |
| `main` and code with `#![dialect(Rust)]` | it has no promises to prove |
| the code generator for Windows | no theorem is about it |
| the linker, the loading of the program, Rattle's layer between the program and Windows | tested, not proved |
| Windows | its functions are declared with contracts that a proof takes as given. One false contract makes such a proof worthless |
| the stack and the seconds | a promise can bound the steps, never the time or the depth |

So say "proved" about a function of a library with its promise, never about an `.exe`.

## The compiler is a third party's port

Rattle builds Linux programs. The Windows programs come from a port,
[rattle-windows](https://github.com/vromanov/rattle-windows). Its authors changed how code is made. The logic, the
checker and the prover are Rattle's own, unchanged. Nobody here has reviewed all of the port's sources, so `coil`
runs the compiler and the prover in a Windows sandbox without network, see [the design](design/answers-and-sandbox.md).

## How close the .exe is to what was proved

```
> coil exe bisect bisect.exe --proved
bisect.exe: 176 functions have the proved code, 93 of them call the system layer
bisect.exe: 139 functions more run in Windows alone, 82 KB of code that nothing proves: its entry and system layer (--layer names them)
```

It runs `build`, whose verdict writes out the MIR that it proved, and compiles that file for Linux and for Windows.
What the verdict decides is the same as without that file: the prover is asked first, and isn't told which is written.
The compiler writes beside each program a map: where each item lies, and which places in it name another item. The
library `same` compares the two, and FILE is written only if all of this holds:

- Windows has each item of the program under its name, with the same kind and size.
- The bytes are equal outside the places that name other items, and each such place reaches the item of the same name.
- Each pointer in the data has its entry in the program's list of pointers, and each entry outside the system layer is
  such a pointer.
- Each byte of the Linux code that isn't padding belongs to an item of the map.

`same` is proved: `coil build crates/same`. What it doesn't cover:

| Not covered | Why |
|---|---|
| the reading of the maps and of the two files | proved to give an answer or a reason, not to read them right |
| the map | it comes from the compiler. A field that it leaves out shows as a different byte, a field that it invents over a number can hide a difference |
| the system layer, the linker, the loading, Windows | tested, not proved |

So say "the functions of this .exe have the proved code", never "the .exe is proved". It takes no program that calls
foreign code, such as a window.

A verdict for an `.exe` itself would need a proved model of Windows, its loader and a linker. There is none.
