#!/bin/bash
# Lays out, for the comparison with Bazel, the folders that `coil plan` reads: the diskmap's libraries in crates/, the
# lab's template and the probe's program, and the standard library in external/rattle+/library. Run as user in WSL:
#   make_root.sh ROOT
# It stops if two files of the standard library differ only in case, since a Windows folder would merge them.
set -euo pipefail
ROOT=$1
LAB=~/lab/lab
DISKMAP=${DISKMAP:-../diskmap/rattle}
PROBE=${PROBE:?set PROBE to the folder of the prover's build}
rm -rf "$ROOT"
mkdir -p "$ROOT/crates" "$ROOT/external/rattle+/library"
twice=$(cd "$LAB/src/rattle/library" && find -L . -type f | tr 'A-Z' 'a-z' | sort | uniq -d)
[ -z "$twice" ] || { echo "names that differ only in case: $twice"; exit 1; }
for library in core os access global alloc heap std; do
  mkdir -p "$ROOT/external/rattle+/library/$library"
  for part in BUILD.bazel src specs lemmas proofs; do
    from=$LAB/src/rattle/library/$library/$part
    [ ! -e "$from" ] || cp -rL "$from" "$ROOT/external/rattle+/library/$library/"
  done
done
for folder in "$DISKMAP"/*/; do
  name=$(basename "$folder")
  [ -f "$folder/bugs.toml" ] || continue
  mkdir -p "$ROOT/crates/$name"
  for part in BUILD.bazel src specs lemmas proofs; do
    [ ! -e "$folder$part" ] || cp -r "$folder$part" "$ROOT/crates/$name/"
  done
done
cp -r "$LAB/work/main/crates/template" "$ROOT/crates/"
cp -r "$PROBE/step4/user" "$ROOT/crates/user"
