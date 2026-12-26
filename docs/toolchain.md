# Building `coil` and its toolchain from source

Most people don't need this: a release is a zip that holds both. There is no release yet.

`coil` is written in Rattle and builds itself, so the first `coil.exe` of a computer is a copy of another one's, as
with any compiler that builds itself.

| Tool | Command | Needs |
|---|---|---|
| The toolchain folder | `coil lay tests/toolchain.txt PORT PROGRAMS`, then `coil prepare FOLDER` | a checkout of the port, `rattle.exe` and `antt.dll` |
| `coil.exe` | `coil exe coil out/coil.exe` | a toolchain that `coil prepare` has proved |

`rattle.exe` and `antt.dll` come from [rattle-windows](https://github.com/vromanov/rattle-windows). Neither command
puts a path of your computer into what it makes, so two builds from two folders give the same bytes.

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

Then run `coil prepare FOLDER`. It proves the standard library, in about 9 minutes and 14 GB of memory, and takes the
toolchain into use: see [commands.md](commands.md#the-toolchain). A folder that you named yourself is taken by
`COIL_TOOLCHAIN` only.

## `coil.exe`

In this repository's folder:

```
coil exe coil out/coil.exe
```

`out/coil.exe` can't be written while it runs: name another file then.
