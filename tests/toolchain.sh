#!/bin/bash
# Lays out the toolchain that `coil` needs on Windows, out of the lab (read only) and the probe's two programs: the
# logic's sources, the standard library, rattle.exe and antt.dll, and the file that names them. Run as user in WSL:
#   toolchain.sh OUT_FOLDER
# It stops if two files differ only in case, since a Windows folder would merge them.
set -euo pipefail
out=$(readlink -m "$1")
here=$(cd "$(dirname "$0")" && pwd)
lab=~/lab/lab
probe=${PROBE:-tmp/antt-windows}
rattle=$out/external/rattle+
table=$(ls -dt "$lab"/bazel-root/*/external/rattle++call_table+call_table | head -1)

[ ! -e "$out" ] || { echo "$out exists: delete it first"; exit 1; }
twice=$(cd "$lab/src/rattle" && find -L antt logic library -type f | tr 'A-Z' 'a-z' | sort | uniq -d)
[ -z "$twice" ] || { echo "names that differ only in case: $twice"; exit 1; }

mkdir -p "$rattle/library" "$out/external/rattle++call_table+call_table"
cp -rL "$table/src" "$out/external/rattle++call_table+call_table/"
# The logic's folders are those that the toolchain's lines name.
sed -n 's/^\(logic\|linux\) [A-Za-z]*=external\/rattle+\/\(.*\)$/\2/p' "$here/toolchain.txt" | sort -u | while read -r folder; do
    mkdir -p "$rattle/$folder"
    cp -rL "$lab/src/rattle/$folder/." "$rattle/$folder/"
done
for library in core os access global alloc heap std; do
    mkdir -p "$rattle/library/$library"
    for part in BUILD.bazel src specs lemmas proofs; do
        from=$lab/src/rattle/library/$library/$part
        [ ! -e "$from" ] || cp -rL "$from" "$rattle/library/$library/"
    done
done
cp "$probe/bin/rattle.exe" "$rattle/"
cp "$probe/bin/antt.dll" "$rattle/"
# The port's `windows` crate, for `coil exe`. It lies outside `external`, so it changes the key of no proof.
kit=${RATTLE_KIT:-~/lab/port-main/kit}
mkdir -p "$out/kit/windows"
cp -r "$kit/windows/src" "$out/kit/windows/"
printf '%s\n' 'load("@rattle//bazel:rules.bzl", "rattle_library")' \
  'rattle_library(name = "windows", deps = ["@rattle//library/std"])' >"$out/kit/windows/BUILD.bazel"
sed 's/^rattle .*/rattle external\/rattle+\/rattle.exe/' "$here/toolchain.txt" >"$out/toolchain.txt"
du -sh "$out"
find "$out" -type f | wc -l
echo "now, in Windows: run coil prepare with COIL_TOOLCHAIN set to this folder, so that no first check waits for what all projects share"
