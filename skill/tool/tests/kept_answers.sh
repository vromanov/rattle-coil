#!/bin/sh
# Tests when `check` gives a kept answer, and when it must not. Run it after each change of scripts/check: sh tool/tests/kept_answers.sh FOLDER
# FOLDER is made for the test and removed. It needs a minute: one build of a new crate, and 14 questions behind it.
# The questions go to a copy of scripts/check that says UNKNOWN where the real one would start to work.
set -u
skill=$(cd "$(dirname "$0")/../.." && pwd)
[ $# = 1 ] && [ ! -e "$1" ] || { echo "error: name one folder that doesn't exist yet" >&2; exit 2; }
root=$1
ask=$skill/scripts/ask-$$
mkdir "$root" && trap 'rm -rf "$root" "$ask"' EXIT
sed -e 's#^  \[ ! "$again" \] && \[ -s "$lab/answers/$key" \] || return 0#  [ ! "$again" ] \&\& [ -s "$lab/answers/$key" ] || { echo UNKNOWN; exit 3; }#' \
  -e "s#sh \"\$skill/scripts/check\" \"\$@\" </dev/null#sh \"\$skill/scripts/${ask##*/}\" \"\$@\" </dev/null#" \
  -e 's#sha256sum <"$0"; } >"$notes/question-$2"#sha256sum <"$skill/scripts/check"; } >"$notes/question-$2"#' "$skill/scripts/check" >"$ask"
[ "$(diff "$skill/scripts/check" "$ask" | grep -c '^>')" = 3 ] || { echo "error: scripts/check has changed, so this test has to change with it" >&2; exit 2; }

sh "$skill/scripts/check" new "$root/first/fresh" >/dev/null || exit 2
sh "$skill/scripts/check" build "$root/first/fresh" >"$root/build" 2>&1 || { cat "$root/build"; exit 1; }

failed=0
# want ANSWER WHAT ACTION CRATE...
want() {
  wanted=$1 what=$2
  shift 2
  got=$(sh "$ask" "$@" 2>/dev/null | tail -1 | grep -oE 'UNKNOWN|Known')
  if [ "$got" = "$wanted" ]; then echo "ok    $what: $got"; else echo "WRONG $what: ${got:-nothing}, not $wanted"; failed=1; fi
}
copy() { mkdir "$root/$1" && cp -r "$root/first/steps" "$root/first/fresh" "$root/$1/"; }

want Known "the same question again" build "$root/first/fresh"
copy same; want Known "the same text in another folder" build "$root/same/fresh"
want UNKNOWN "another question: --full" build "$root/same/fresh" --full
want UNKNOWN "--again" build "$root/same/fresh" --again
want UNKNOWN "bugs, which nobody asked" bugs "$root/same/fresh"
copy listed; echo >>"$root/listed/fresh/bugs.toml"; want Known "a build, when only the list of bugs changed" build "$root/listed/fresh"
copy code; echo >>"$root/code/fresh/src/lib.rt"; want UNKNOWN "one byte of its code" build "$root/code/fresh"
copy proof; echo >>"$root/proof/fresh/proofs/Lib.antt"; want UNKNOWN "one byte of its proofs" build "$root/proof/fresh"
copy rule; echo >>"$root/rule/fresh/BUILD.bazel"; want UNKNOWN "one byte of its rule" build "$root/rule/fresh"
copy below; echo >>"$root/below/steps/src/lib.rt"; want UNKNOWN "one byte of the crate below" build "$root/below/fresh"
copy deep; echo >>"$root/deep/steps/proofs/Lib.antt"; want UNKNOWN "one byte of a proof of the crate below" build "$root/deep/fresh"
copy added; : >"$root/added/fresh/src/more.rt"; want UNKNOWN "a new empty file" build "$root/added/fresh"
copy moved; mv "$root/moved/fresh/src/lib.rt" "$root/moved/fresh/src/lib2.rt"; want UNKNOWN "a file with another name" build "$root/moved/fresh"
copy named; mv "$root/named/fresh" "$root/named/fresh2"; want UNKNOWN "a crate with another name" build "$root/named/fresh2"
copy ends; sed -i 's/$/\r/' "$root/ends/fresh/src/lib.rt"; want UNKNOWN "line ends of Windows" build "$root/ends/fresh"
[ $failed = 0 ] && echo "kept answers: all as wanted"
exit $failed
