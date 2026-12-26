# The tools, built on Windows

Each tool has one command, needs no WSL, and puts no path of the computer into what it makes. So two
builds from two folders give the same bytes.

| Tool | Command | Needs |
|---|---|---|
| The toolchain folder | `coil lay tests/toolchain.txt PORT PROGRAMS`, then `coil prepare FOLDER` | a checkout of the port, `rattle.exe` and `antt.dll` |
| `coil.exe` | `coil exe coil out/coil.exe` | a toolchain that `coil prepare` has proved, and `crates.paths` for `judge` |

Both commands are `coil`'s own, so the first `coil.exe` of a computer is a copy of another one's, as with any compiler
that builds itself.

## The port's checkout

`PORT` is [rattle-windows](https://github.com/qubitpage/rattle-windows) at commit
`31a6c67d5a6d033e9030105f54adb5ca9afe2735`. Windows needs these settings for it, in this order:

```
git clone --no-checkout -c core.autocrlf=false -c core.symlinks=true -c core.longpaths=true -c core.protectNTFS=false https://github.com/qubitpage/rattle-windows port
git -C port sparse-checkout set --no-cone "/*" "!/antt/mathlib/" "!pushout_iso*.antt"
git -C port checkout 31a6c67d5a6d033e9030105f54adb5ca9afe2735
```

| Setting | Why |
|---|---|
| `core.autocrlf=false` | `model.lock` holds the hashes of files with their own line ends |
| `core.symlinks=true` | 1,168 of its files are links. It needs Windows' developer mode |
| `core.protectNTFS=false` | the source file `con.rs` has a name that older Windows reserved |
| no `antt/mathlib`, no `pushout_iso*.antt` | no tool reads them, and Windows can't store a name with `*` |

## The toolchain folder

```
coil lay tests/toolchain.txt port programs
```

`programs` holds `rattle.exe` and `antt.dll`. The folder is `toolchains/<digest>` of Coil's home, and `lay` prints it.
A folder can be named as a last word instead. It must not exist. It gets:

| Part | From the checkout |
|---|---|
| the logic | the folders below `rattle/` that `toolchain.txt` names |
| the standard library | `rattle/library/{core,os,access,global,alloc,heap,std}` |
| the call table | `x86-model`, by `rattle/logic/linux/table/model.lock`. Each file's hash is checked. `table/` renames it, proved |
| `kit/windows` | `rattle/library/windows/src` |

Then run `coil prepare FOLDER`. It proves the standard library, in about 9 minutes and 14 GB of memory, and takes the
toolchain into use: see [commands.md](commands.md#a-new-toolchain).

## `coil.exe`

In this repository's folder:

```
coil exe coil out/coil.exe
```

`judge` chooses the lines of an answer and says where a crate is. It is the Rattle skill's own crate, so that both give
the same answer. It isn't in this repository yet: write the file `crates.paths` here, with the relative path to the
folder that holds it, such as `../../skills/rattle/tool`.
`out/coil.exe` can't be written while it runs: name another file then.
