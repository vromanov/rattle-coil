#!/bin/sh
# Tests that `extremes` runs a program with 1 MB of stack, while the file that `coil exe` makes keeps the port's stack.
# `coil prepare` tries the first two cases itself for each new toolchain. Run this after a change of
# coil/src/program.rt or of the port: sh tests/extremes_stack.sh COIL FOLDER. COIL is the coil.exe
# to test, FOLDER is made for the test and removed. It needs a toolchain that `coil prepare` has proved.
# Without the limit of the stack, the first case passes: 100,000 levels fit in the 63 MB that a program has as built.
set -u
[ $# = 2 ] && [ -x "$1" ] && [ ! -e "$2" ] || { echo "error: name the coil.exe, and a folder that doesn't exist yet" >&2; exit 2; }
coil=$1
root=$2
mkdir "$root" && trap 'rm -rf "$root"' EXIT

# program NAME LEVELS: a program whose one case recurses that deep, each level with a frame of 256 bytes.
program() {
  mkdir -p "$root/$1/src"
  printf 'load("@rattle//bazel:rules.bzl", "rattle_binary")\n\nrattle_binary(\n    name = "%s",\n    proved = False,\n    o3 = True,\n    deps = ["@rattle//library/std"],\n)\n' "$1" >"$root/$1/BUILD.bazel"
  cat >"$root/$1/src/main.rt" <<END
#![dialect(Rust)]
#![targets("x86_64-linux")]

use std::hint::black_box;

fn down(levels: u64) -> u64 {
    let frame = black_box([levels; 32]);
    if levels == 0 { 0 } else { down(levels - 1).wrapping_add(frame[31]) }
}

fn main() -> u8 {
    let given: Vec<String> = std::env::args().skip(1).collect();
    if given.len() < 2 {
        println!("walk:$1 n 0");
        return 0;
    }
    black_box(down(black_box($2)));
    println!("1 0 0");
    0
}
END
}
program deep 100000
program shallow 100

failed=0
# says WHAT STATUS PATTERN: the last run ended with this status, and a line of its output has the pattern.
says() {
  if [ "$status" = "$2" ] && grep -q -e "$3" "$root/out"; then echo "ok    $1"; else
    echo "WRONG $1: status $status"
    grep -v '^note' "$root/out" | tail -6 | cut -c1-200
    failed=1
  fi
}

"$coil" extremes "$root/deep" >"$root/out" 2>&1
status=$?
says "100,000 levels of a 256-byte frame fail" 1 "items: exit "
says "the output says with how much stack it tried" 1 "runs with 1 MB of stack"

"$coil" extremes "$root/shallow" >"$root/out" 2>&1
status=$?
says "a program that needs little stack passes" 0 "every case ends in time, on its stack and in its memory"

"$coil" exe "$root/deep" "$root/deep.exe" >"$root/out" 2>&1 && "$root/deep.exe" walk:deep 1 >"$root/out" 2>&1
status=$?
says "the file that coil exe makes keeps its stack" 0 "^1 0 0"

[ $failed = 0 ] && echo "the stack of extremes: all as wanted"
exit $failed
