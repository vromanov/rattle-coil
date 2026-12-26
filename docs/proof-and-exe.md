# From a proof to an .exe, and what stays unproved

Two commands read the same sources:

```
coil build CRATE          # proves. Its verdict is about the Linux build of the code
coil exe CRATE FILE.exe   # compiles a Windows program. It proves nothing
```

So `coil build` comes first, and `coil exe` says each time: `this build checks no proof, so no theorem covers it`.

## What the proof covers

The compiler turns the source into a middle form, MIR, and the promises are proved about that form. A verdict is
about `x86_64-linux`. A crate says that with `#![targets("x86_64-linux")]`, and the same source compiles for
Windows.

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

This was tried once, with other tools than `coil`, and is no part of `coil` yet. The compiler wrote out the MIR that
it had proved and compiled a Windows program from that file. For one program of the
[disk map](https://github.com/vromanov/diskmap)'s libraries, the machine code of each of its 714 functions in the
`.exe` was that of the proved Linux program. 19 of them call the system layer, which is another on Windows and has
no proof.

`compile` can't do this for a program that calls foreign code, such as a window.

A verdict for an `.exe` itself would need a proved model of Windows, its loader and a linker. There is none.
