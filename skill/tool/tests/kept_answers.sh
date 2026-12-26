#!/bin/sh
# Tests when `check` gives a kept answer, and when it must not, and where it finds the crates below, also by `crates.paths`.
# Run it after each change of scripts/check or of tool/check/src/crates.rt: sh tool/tests/kept_answers.sh FOLDER
# FOLDER is made for the test and removed. It needs a minute or two: one build of a new crate, and 22 questions behind it.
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
# The crate in $1/app and the library below it in $1/base, which the app's `crates.paths` names.
apart() {
  mkdir -p "$root/$1/app" "$root/$1/base" && cp -r "$root/first/fresh" "$root/$1/app/" && cp -r "$root/first/steps" "$root/$1/base/" &&
    printf '# libraries\n\n../base\n' >"$root/$1/app/crates.paths"
}
# says PATTERN WHAT CRATE: the refusal of the question has the pattern.
says() {
  got=$(sh "$ask" build "$3" 2>&1)
  if printf '%s' "$got" | grep -q -e "$1"; then echo "ok    $2: said"; else echo "WRONG $2: $(printf '%s' "$got" | tail -1)"; failed=1; fi
}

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
apart apart; want Known "the crate below lies in another folder, the same text" build "$root/apart/app/fresh"
apart changed; echo >>"$root/changed/base/steps/src/lib.rt"; want UNKNOWN "a byte changed there" build "$root/changed/app/fresh"

# A chain over three folders, whose lists also lead back: `top` in c takes `fresh` from a, that takes `steps` from b,
# and that takes `other` from a again.
apart ring
mkdir -p "$root/ring/c" "$root/ring/app/other" && cp -r "$root/first/fresh" "$root/ring/c/top"
sed -i 's/name = "fresh"/name = "top"/; s#//crates/steps#//crates/fresh#' "$root/ring/c/top/BUILD.bazel"
printf 'rattle_library(\n    name = "other",\n)\n' >"$root/ring/app/other/BUILD.bazel"
sed -i 's#deps = \[#deps = [\n        "//crates/other",#' "$root/ring/base/steps/BUILD.bazel"
printf '../app\n' >"$root/ring/c/crates.paths"
printf '../app\n../c\n' >"$root/ring/base/crates.paths"
want UNKNOWN "a crate found elsewhere looks from there, and folders that list each other end" build "$root/ring/c/top"

apart two; mkdir "$root/two/also" && cp -r "$root/first/steps" "$root/two/also/"; echo ../also >>"$root/two/app/crates.paths"
says "stands in two places: .*two/base/steps and .*two/also/steps" "a crate in two listed folders" "$root/two/app/fresh"
apart beside; cp -r "$root/first/steps" "$root/beside/app/"
says "stands in two places: .*beside/app/steps and .*beside/base/steps" "a crate beside and in a listed folder" "$root/beside/app/fresh"
apart twice; echo ../base/../base >>"$root/twice/app/crates.paths"
want Known "one folder that two lines name" build "$root/twice/app/fresh"
apart nowhere; echo ../nowhere >>"$root/nowhere/app/crates.paths"
says "crates.paths line 4: \`../nowhere\` leads to no folder" "a line that leads nowhere" "$root/nowhere/app/fresh"
apart none; rm -r "$root/none/base/steps"
says "there is no crate .*none/app/steps, nor in a folder of its crates.paths" "a crate in no folder" "$root/none/app/fresh"
[ $failed = 0 ] && echo "kept answers: all as wanted"
exit $failed
