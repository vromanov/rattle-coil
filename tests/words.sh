#!/bin/bash
# Are the words of `coil plan` Bazel's? Run in Git Bash on Windows, after `build.sh` made out/coil.exe:
#   tests/words.sh FOLDER
# FOLDER is a work folder outside the repository. It takes about 3 minutes, almost all of it in `bazel aquery`, which
# runs on a copy of the lab and builds nothing. The exit code is 0 if every step is the same as Bazel's and every
# proving action of Bazel without a step is one that no step of `check build` reads.
set -euo pipefail
export MSYS_NO_PATHCONV=1
HERE=$(cd "$(dirname "$0")" && pwd)
mkdir -p "$1"
WORK=$(cygpath -m "$(cd "$1" && pwd)")
in_wsl() { printf '/mnt/%s' "$(cygpath -u "$1" | cut -c2-)"; }
wsl.exe -d Ubuntu-24.04 -u root -- bash "$(in_wsl "$HERE/aquery.sh")" "$(in_wsl "$WORK/actions.json")"
wsl.exe -d Ubuntu-24.04 -u user -- bash "$(in_wsl "$HERE/make_root.sh")" "$(in_wsl "$WORK/root")"
(cd "$WORK/root" && "$HERE/../out/coil.exe" plan "$(cygpath -m "$HERE/toolchain.txt")" bazel-out/k8-fastbuild/bin/ 12 \
  crates/* >"$WORK/plan.txt")
py -I "$(cygpath -m "$HERE/compare.py")" "$WORK/actions.json" "$WORK/plan.txt"
