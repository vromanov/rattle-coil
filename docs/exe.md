# `coil exe`: programs without WSL

```
coil exe CRATE FILE.exe          # the program of the crate, such as `coil exe rattle/hands out/hands.exe`
coil exe CRATE:NAME FILE.exe     # another program of the same folder, such as rattle/diskmap:helper_test
coil exe CRATE FILE --target x86_64-linux   # the program for Linux
coil exe CRATE FILE --plain                 # marked Rust sources as plain Rattle
```

It makes the program with the port's compiler, `-O3`, with no proof: `coil build` is the proof. It ends with 0 if the
compiler made it, with 1 if the compiler refused, and with 2 if `coil` can't tell.

## What it reads

The names and dependencies of each crate come from its rules. `BUILD.bazel` says them for a library with proofs.
`WINDOWS.bazel` beside it says what only the Windows program needs:

```
rattle_binary(name = "hands", deps = [...], root = "src/main.rt")    # a program without proofs; `root` can be left out
rattle_library(name = "driver", deps = [...])                        # a library without proofs; `root` can be left out
windows_dlls(names = ["kernel32.dll"])                               # the DLLs that the crate's `extern` blocks name
```

A dependency is `//crates/NAME` (beside the crate that names it, or through `crates.paths`), `@rattle//library/NAME` or
`@kit//windows`. Only DLL names
are written: the compiler reads each DLL's functions from Windows' own file.

## A program that calls foreign code

A `rattle_binary` with `cc_deps` calls C code instead of Windows: its stand-in. `coil` compiles the `srcs` of those
`cc_library` rules into `NAME.standin.dll`, puts it beside `FILE`, and makes it the program's only DLL, so an `extern`
item that the stand-in lacks stops the build. It needs GCC for Windows: its path is in `COIL_GCC`, or in the first line
of `gcc.txt` in Coil's home, or `gcc.exe` is on `PATH`.

`coil build` of such a program builds it and runs it, and says `verdict: none: built and tried, foreign code` if it ends
with 0. That is no verdict: `coil` has none for foreign code yet. `coil all` counts these apart. A Rattle program ends
without telling its DLLs, so a stand-in's `atexit` never runs: the program has to call the stand-in's last check itself.

## The target

A program is made for Windows unless `--target x86_64-linux` is given. A crate that needs Windows, one of the port's kit
or one that names a DLL, is refused for Linux, and the message names it. That rule is in `link/`, which is proved.

## `--plain`

A `.rs` file is Rattle's Rust dialect, which checks indices and overflow while it runs. A source that Rust reads too can
write what only plain Rattle reads behind the mark `//@rattle ` at a line's start, as `langbench` does:

```
//@rattle #[derive(Drop)]
pub struct Numbers {
```

With `--plain` the copy of each marked `.rs` file of the project has no marks and ends in `.rt`, so it is plain Rattle,
which checks nothing while it runs. No proof covers it here.

## What runs

- The compiler runs in `coil`'s container, in a stage below `coil/exe`. It sees copies of the sources, the standard
  library that `coil prepare` built, and the DLLs. Only the program is written outside `coil`.
- Which crates, in which order, and the compiler's words come from `link/`, which is proved. The order is `plan`'s.
- `-O3` asks Windows for 9 GiB of address space, which counts as committed memory. The container's limit of 14 GB allows it.
- The port's `windows` crate comes from the toolchain's `kit/windows`, which `coil lay` makes, or from `COIL_KIT`.

## The names in a panic's message

A program names its source files as they lie below the repository that holds them, such as `rattle/hands/src/main.rt`,
so each clone makes the same bytes. Without a repository, the name starts with the project's folder.
