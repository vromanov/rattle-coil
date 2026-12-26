# An exe made from what was proved

An experiment for step "One compiler" in [todo.md](todo.md). Steps 1 to 3 were tried on 2026-12-24. The disk map was not tried.

## Goal

Now the official compiler proves the libraries, and the port's compiler makes the exe from the same sources with `build --unproved`.
Nothing ties the one to the other. The wanted chain has one file in the middle:

```sh
rattle verdict ... --mir --output app.mir                                                  # proves, then writes the MIR that it proved
rattle compile --crate-name app --target x86_64-windows --output app.exe app.mir           # makes the exe from that file alone
```

MIR is the compiler's middle form of a program. The contracts are proved about it.

## Which compiler does which step

Try this first: **the official compiler proves, and our kit compiles.** Then no proof of the standard library has to be made again,
and the judge stays the compiler that has a theorem itself. In the port, `rattle` has none.

| Fact | Where |
|---|---|
| The official compiler knows `--mir` | `compiler/cli/src/arguments.rt:314` in the official sources |
| Our kit knows `verdict`, `--mir` and `compile` | the help text in `kit/rattle`, and `arguments.rt:341` and `:772` in the port's sources |
| Both use the same file format | `compiler/cli/src/mir_file.rt` is the same file, and so are the folders `mir`, `types`, `encoding`, `limits` and `proving` of `compiler/` |
| Both have the same logic | the folder `logic/` is the same |
| The standard libraries differ in 10 lines | the port adds `#![targets("x86_64-linux", "x86_64-windows")]` to 10 files, and has the library `windows` |

If the kit refuses the official file, use the kit for both steps. That needs a workspace with the port's compiler, which proves the standard
library again. The old one, `draft/`, was deleted. The port's authors took under 6 minutes on 8 processors for the programs `bank` and `cat`.

| What | Path in WSL `Ubuntu-24.04` |
|---|---|
| Official compiler and its sources | `~/lab/src/rattle`, the compiler is `build/rattle` |
| Workspace of `scripts/check`, with the proved standard library in its cache | `~/lab/official` |
| Our kit, SHA-256 `a955941dc9bc...` | `~/lab/port/kit` |
| The port's sources, never edited | `~/lab/port/sources/v0.3.0` |
| What the port says about proofs | `docs/proof/README.md` there |
| An example of `verdict --mir` by hand | `rattle/tests/prover/slices.sh:74` there. The function `proving_step` has the options |

## Known limits

- `compile` takes a whole program. Its `main` has to be that of the verdict, and the options `--max-...` have to be equal
  (`compiler/cli/rattle/src/verified.rt:22` in the port).
- `--mir` works only without `--image`, so without foreign code. It refuses a program with an `asm fn` (`compiler/cli/rattle/src/proved.rt:87`).
- The Bazel rules have no attribute for `--mir`. The command line of a verdict has to come from Bazel, for example with `bazel aquery`, and is
  then repeated with `--mir` and another `--output`.
- **The disk map as a whole will probably not go this way.** Its `main` calls the library `windows`, which is for `x86_64-windows` only and has no proof.
  Its calls, such as `win32_call`, occur only in that library and in the port's runtime. The logic doesn't know them.

## Steps

1. **A small program.** `rattle/search` is a proved `rattle_binary` with no calls to Windows. Get its MIR from the official compiler, and make a
   Windows exe and a Linux program from it with the kit. Both have to print what the usual build prints.
2. **A library of the engine.** Write a small proved `rattle_binary` that calls `rattle/layout` and prints the rectangles. Compare its answers with those of the
   usual build on all small inputs.
3. **A deliberate bug.** Plant one in the library. The verdict has to refuse it, and no MIR file may appear.
4. **The disk map.** First let the compiler say why it refuses. If it does, try the smaller claim: write the MIR of each proved library with the step
   `mir` for Linux and for Windows, and compare the two. If they are equal, the exe starts from the functions that were proved. This idea is
   new, and nobody has checked that the files can be compared byte by byte.
5. Write the result into [engine.md](engine.md), "What the proof says about the Windows program", also if it is a no. If it works, `coil exe` gets
   the new way, the six pictures are compared again with `out/compare.exe`, and the time with `out/bench.exe`.

Stop after step 1 if both ways fail there, and write down the message of the compiler.

## What one can say if it works

"Proved down to the MIR. The code generator for Windows, the linker, the runtime and Windows are tested, not proved."
Never "the exe is proved".

## Rules

- Run the kit only in the sandbox, as `rattle/build.sh` does with `systemd-run`. The official compiler runs as in `scripts/check`.
- WSL has 15 GB of memory. The tool lets three checks run at a time, and one `build`. Don't go around its locks.
- From Git Bash write a script file and run it with `MSYS_NO_PATHCONV=1 wsl ... bash FILE`. In `bash -c "..."` a `$VAR` gets lost.
- Never run `wsl --shutdown`, and never change `.wslconfig`.

## Result on 2026-12-24

- `rattle/search` passed `check build`. The official `verdict --mir` wrote MIR, and the port `compile` made Windows and Linux programs.
- On input `5 1 3 5`, both programs printed `2 looks at 3 items` and `5 is at index 2`. The usual Bazel build printed the same two lines.
- A temporary layout probe passed `check build`. Its MIR made both targets, and all 64 triples of sizes from 0 to 3 gave equal output.
- A deliberate wrong `bool` identity was refused by `check build`. No `bug.mir` appeared.
- The disk map was not tried. Its Windows-only calls still need a separate experiment.

## Repeat on 2026-12-25

- The official verdict wrote 9,539,478 bytes of MIR for `rattle/search`.
- The port compiled Windows and Linux programs from that file.
- On input `5 1 3 5`, both programs printed `2 looks at 3 items` and `5 is at index 2`.
- The usual Bazel build printed the same two lines.

## The code in the exe compared with the proved code, 2026-12-25

The port's sources at commit `31a6c67` compile a file of MIR with the proved backend, and `rattle/tests/windows/proof/same_code.py` there compares an `.exe` with the
executable of the verdict. We built that compiler: `~/lab/port-main/kit/rattle`, SHA-256 `550dc896c16cc957f2f2428df7c1c63fa94c3e31884f729bcfbae066297ec05a`, 56 minutes, stages 4 and 5 equal.

| Tried with `rattle/whole` | Result |
|---|---|
| The official `verdict --mir` | 9,909,926 bytes of MIR. All intermediate files have to be on the disk: `bazel build --remote_download_outputs=all` first |
| `compile --target x86_64-linux` | byte for byte the executable of the official verdict |
| `compile --target x86_64-windows` | an `.exe` of 274,432 bytes. It ends with 43 with no arguments and with 46 with three, as `main` promises |
| `same_code.py` | 695 functions are the same, and 19 are the same and call the system layer. None is different. The system layer, 310 routines, is another |
| One changed bit in each of 40 copies of the `.exe` | 35 were refused. The other 5 lay in `_table_N`, routines of the system layer. The script lists these as "another" and still ends with 0 |

- So one can say: "The functions of this program in the `.exe` have the machine code that was proved." The linker, the loading, the system layer and Windows stay without a proof.
- An exit status of 0 is not enough. Compare also the list of the system layer with that of a good `.exe`.
- Since the same day one compiler does both steps, the lab `~/lab/lab`. Its verdict of `rattle/whole` is byte for byte the executable of the official compiler.
- The script needs `capstone`, `pefile` and `pyelftools`: `uv run --no-project --with capstone --with pefile --with pyelftools python -I same_code.py PROVED EXE`.
- The disk map itself can't go this way: `compile` refuses a program that calls foreign code.
- After the engine's loop was merged, `check exe` of the skill `rattle` made the same chain in one command: 720 functions are the same, 19 more are the same
  and call the system layer, none is different, and 310 routines of the system layer are not compared. The `.exe` ended with 43, and with 46 for three arguments.
