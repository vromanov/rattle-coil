#!/bin/sh
# Tests when `lazy`, `needless` and `find` give a kept answer, and when they must not. `answers.py` does this for `build`
# and `bugs`. Run it after a change of coil/src/search.rt or answers.rt: sh tests/kept_searches.sh COIL FOLDER. COIL is
# the coil.exe to test, FOLDER is made for the test and removed. It needs a minute or two, and a toolchain that
# `coil prepare` has proved.
set -u
[ $# = 2 ] && [ -x "$1" ] && [ ! -e "$2" ] || { echo "error: name the coil.exe, and a folder that doesn't exist yet" >&2; exit 2; }
coil=$1
root=$2
mkdir "$root" && trap 'rm -rf "$root"' EXIT
"$coil" new "$root/first" >"$root/out" 2>&1 || { cat "$root/out"; exit 2; }
# Answers are kept by the text, not by the place: a text of this run alone, so that an earlier run answers nothing.
mine="// run $$ at $(date +%s)"
echo "$mine" >>"$root/first/src/lib.rt"
# A crate beside that nothing depends on: `needless` reads its proofs all the same.
cp -r "$root/first" "$root/other"
failed=0
# want ANSWER WHAT COMMAND...: whether the answer is a kept one.
want() {
  wanted=$1 what=$2
  shift 2
  "$coil" "$@" >"$root/out" 2>&1
  status=$?
  got=$(tail -1 "$root/out" | grep -q '^Known since' && echo Known || echo checked)
  if [ "$got" = "$wanted" ]; then echo "ok    $what: $got"; else
    echo "WRONG $what: $got, not $wanted, status $status"
    grep -v '^coil: ' "$root/out" | tail -3
    failed=1
  fi
}

want checked "lazy, asked for the first time" lazy "$root/first"
want Known "the same question" lazy "$root/first"
want checked "--again" lazy "$root/first" --again
want checked "another question: --full" lazy "$root/first" --full
echo >>"$root/first/src/lib.rt"
want checked "lazy after one byte of the code" lazy "$root/first"

want checked "needless, asked for the first time" needless "$root/first"
want Known "the same question" needless "$root/first"
want checked "another question: --lemmas" needless "$root/first" --lemmas
echo >>"$root/other/proofs/Lib.antt"
want checked "needless after one byte of a proof beside" needless "$root/first"
want Known "lazy, which doesn't read the crates beside" lazy "$root/first"

# Two goals that a ready set of the library closes: `find` names it. It takes `steps` beside it.
mkdir "$root/goals" && cp -r "$(dirname "$0")/ready_set" "$root/goals/bisect" && cp -r "$root/steps" "$root/goals/"
echo "$mine" >>"$root/goals/bisect/src/main.rt"
want checked "find, asked for the first time" find "$root/goals/bisect"
grep -q 'closed by `at_bound`' "$root/out" || { echo "WRONG find: no line says that at_bound closes a goal"; failed=1; }
want Known "the same question" find "$root/goals/bisect"

[ $failed = 0 ] && echo "kept answers of lazy, needless and find: all as wanted"
exit $failed
