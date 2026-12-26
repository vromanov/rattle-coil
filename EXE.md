# `coil exe`: Windows programs without WSL

```
coil exe CRATE FILE.exe          # the program of the crate, such as `coil exe rattle/hands out/hands.exe`
coil exe CRATE:NAME FILE.exe     # another program of the same folder, such as rattle/diskmap:helper_test
```

It makes the program with the port's compiler, `-O3`, with no proof: `coil build` is the proof. It ends with 0 if the
compiler made it, with 1 if the compiler refused, and with 2 if `coil` can't tell.

## What it reads

The names and dependencies of each crate come from its rules. `BUILD.bazel` says them for a library with proofs.
`WINDOWS.bazel` beside it says what only the Windows program needs:

```
rattle_binary(name = "hands", deps = [...], root = "src/main.rt")    # a program without proofs; `root` can be left out
rattle_library(name = "driver", deps = [...])                        # a library without proofs
windows_dlls(names = ["kernel32.dll"])                               # the DLLs that the crate's `extern` blocks name
```

A dependency is `//crates/NAME` (beside the program's crate), `@rattle//library/NAME` or `@kit//windows`. Only DLL names
are written: the compiler reads each DLL's functions from Windows' own file.

## What runs

- The compiler runs in `coil`'s container, in a stage below `coil/exe`. It sees copies of the sources, the standard
  library that `coil prepare` built, and the DLLs. Only the program is written outside `coil`.
- Which crates, in which order, and the compiler's words come from `link/`, which is proved. The order is `plan`'s.
- `-O3` asks Windows for 9 GiB of address space, which counts as committed memory. The container's limit of 14 GB allows it.
- The port's `windows` crate comes from the toolchain's `kit/windows`, or from `COIL_KIT`. `tests/toolchain.sh` lays it
  out. A toolchain that lacks it gets it from the lab's kit:
  `cp -r ~/lab/port-main/kit/windows/src` and a `BUILD.bazel` as `tests/toolchain.sh` writes it.

## The names in a panic's message

A program names its source files as they lie below the project's folder's parent, such as `rattle/hands/src/main.rt`.
