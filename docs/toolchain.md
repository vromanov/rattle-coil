# Building `coil` and its toolchain from source

Most people don't need this: a [release](https://github.com/vromanov/rattle-coil/releases) is a zip that holds both.

`coil` is written in Rattle and builds itself, so the first `coil.exe` of a computer is a copy of another one's, as
with any compiler that builds itself.

| Tool | Command | Needs |
|---|---|---|
| The toolchain folder | `coil lay tests/toolchain.txt PORT PROGRAMS`, then `coil prepare FOLDER` | a checkout of the port, `rattle.exe` and `antt.dll` |
| `coil.exe` | `coil exe coil out/coil.exe` | a toolchain that `coil prepare` has proved |
| `antt.dll` | `coil dll FORK FOLDER` | a checkout of the fork, Rust `nightly-2026-08-15`, a toolchain whose `rattle.exe` is the seed |
| `rattle.exe` | `coil rattle FORK FOLDER` | the same, `FOLDER` of `coil dll`, a C compiler and Python 3 |

`rattle.exe` and `antt.dll` come from [rattle-windows](https://github.com/vromanov/rattle-windows). No command
puts a path of your computer into what it makes, so two builds from two folders give the same bytes.

The first `rattle.exe` of a computer is a copy of another one's too: it builds its successor.

## The port's checkout

`PORT` is the upstream port, [qubitpage/rattle-windows](https://github.com/qubitpage/rattle-windows), at commit
`31a6c67d5a6d033e9030105f54adb5ca9afe2735`. Windows needs these settings for it, in this order:

```
git clone --no-checkout -c core.autocrlf=false -c core.symlinks=true -c core.longpaths=true -c core.protectNTFS=false https://github.com/qubitpage/rattle-windows port
git -C port sparse-checkout set --no-cone "/*" "!/antt/mathlib/" "!pushout_iso*.antt"
git -C port checkout 31a6c67d5a6d033e9030105f54adb5ca9afe2735
```

| Setting | Why |
|---|---|
| `core.autocrlf=false` | one file holds the hashes of others with their own line ends |
| `core.symlinks=true` | 1,168 of its files are links. It needs Windows' developer mode |
| `core.protectNTFS=false` | the source file `con.rs` has a name that older Windows reserved |
| no `antt/mathlib`, no `pushout_iso*.antt` | no tool reads them, and Windows can't store a name with `*` |

## The toolchain folder

```
coil lay tests/toolchain.txt PORT PROGRAMS
```

`PROGRAMS` is the folder that holds `rattle.exe` and `antt.dll`. The new folder lies below `toolchains` in Coil's home,
and `lay` prints it. A folder can be named as a last word instead: it must not exist. The folder gets:

| Part | From the checkout |
|---|---|
| the logic | the folders below `rattle/` that `tests/toolchain.txt` names |
| the standard library | `rattle/library/{core,os,access,global,alloc,heap,std}` |
| the call table | the port's model of x86. Each file's hash is checked |
| `kit/windows` | `rattle/library/windows/src` |

Then run `coil prepare FOLDER`. It proves the standard library, tries that `extremes` can give its programs 1 MB of
stack, and takes the toolchain into use: see [commands.md](commands.md#the-toolchain). A folder that you named
yourself is taken by `COIL_TOOLCHAIN` only.

On a computer with 32 processors it takes about 4 minutes and up to 23 GB of memory. It needs about 12 GB of free
memory: with little more than that it proves one part at a time, in about 7 minutes.

## The crates of Rattle itself

Many crates of Rattle's own repository name a `logic`: libraries that their proofs take beside the ones that each crate has.
A toolchain for them is laid from that checkout, with two more kinds of line in the list:

| Line | What it says |
|---|---|
| `more NAME=external/rattle+/FOLDER` | a library of the logic that only a crate takes whose `logic` names it. After the `logic` lines, each behind those that it imports |
| `typed_later --then-typing` | the word that a newer compiler wants of a library's theorem, since a later step types its statics |

`coil` refuses a checkout whose standard library or logic isn't the toolchain's. For the few crates whose sources a rule
writes, run `generate_sources` of Rattle's `bootstrap/steps.sh` first: `coil` reads them from `build`.

## The C compiler

`coil rattle` builds the port's layer for Linux's system calls, which is C and assembly. It takes GCC 13.2.0 and
binutils 2.41 of [WinLibs](https://github.com/brechtsanders/winlibs_mingw/releases):

| | |
|---|---|
| file | `winlibs-x86_64-posix-seh-gcc-13.2.0-mingw-w64msvcrt-11.0.1-r4.zip`, 222 MB |
| SHA-256 | `32959c4557378df2766bb0909126ec920df4688c444fd7f8bd0ad3b3ad97d776` |
| where it goes | unpack it so that `mingw64/bin/gcc.exe` exists in Coil's home, or name its `mingw64` folder in `COIL_MINGW` |

Nothing goes on `PATH`. Another version of GCC gives other bytes. The port's scripts beside its C need `python` on `PATH`.

## `antt.dll` and `rattle.exe`

A release of [rattle-windows](https://github.com/vromanov/rattle-windows) has both. It is a fork of the port, and its
README says how to check it out on Windows. To build the two, `FORK` is such a checkout, and `FOLDER` gets both
programs:

```
coil dll FORK FOLDER
coil rattle FORK FOLDER
```

| In `FOLDER` | What it is |
|---|---|
| `antt.dll` | AnTT and its facade, as Cargo builds them. About 25 minutes and 10 GB of memory |
| `rattle.exe` | the compiler for Windows |
| `rattle.exe.map` | a line for each function of `rattle.exe`: its address in the image, its size and its name |

`coil rattle` takes about 17 GB of memory. On a drive with clusters of 4 KB about 4 GB are written by the two
commands together. Larger clusters cost much more, since most files are small: with 1 MiB it is about 145 GB.
Both commands look at the free room before they begin. Both programs carry their C runtime, and each command refuses
its program if it imports a DLL that a clean Windows 11 may lack.

Cargo doesn't download here: run `cargo fetch` once in `FOLDER/dll-tree` if a crate is missing.
`CARGO_BUILD_JOBS` limits how many crates it builds at once. The port's compiler runs in `coil`'s container only.
`coil rattle` also builds AnTT's command line, to print one generated file, and runs it outside the container: inside,
AnTT can't find the project file of a single module.

`coil dll` has the seed write the list of wrappers that the compiler asks the DLL for. `coil rattle` makes the layer
for Linux's system calls from the fork's C, and builds `rattle.exe` in two stages: the seed builds a compiler, and
that one builds `rattle.exe`. It refuses:

- a layer whose tests fail: it builds the port's `asm/test/harness.c` over the bytes that it just made, and runs its
  cases and its fuzz. The cases type into a console of their own, which isn't shown;
- a list of wrappers in `antt.dll` that isn't what the new compiler asks for.

## `coil.exe`

In this repository's folder:

```
coil exe coil out/coil.exe
```

`out/coil.exe` can't be written while it runs: name another file then.
