#!/bin/sh
# Tests what `needless --lemmas` says of the rule set that a crate has: a lemma goes only if every goal stays closed
# without it, also when several close a goal only together. Run it after a change of the search in coil/src/tool/needless.rt:
# sh tests/needless_lemmas.sh COIL FOLDER. COIL is the coil.exe to test, FOLDER is made for the test and removed. It needs
# a few minutes, and a toolchain that `coil prepare` has proved.
set -u
tests=$(cd "$(dirname "$0")" && pwd)
[ $# = 2 ] && [ -x "$1" ] && [ ! -e "$2" ] || { echo "error: name the coil.exe, and a folder that doesn't exist yet" >&2; exit 2; }
coil=$1
root=$2
mkdir "$root" && trap 'rm -rf "$root"' EXIT
"$coil" new "$root/first" >"$root/out" 2>&1 || { cat "$root/out"; exit 2; }
failed=0
# says WHAT PATTERN: the last report has a line of this pattern.
says() {
  if grep -q -e "$2" "$root/out"; then echo "ok    $1"; else echo "WRONG $1: no line has \`$2\`"; failed=1; fi
}
# ran WHAT CRATE: runs `needless --lemmas` and shows the end of an answer that isn't a report.
ran() {
  "$coil" needless "$2" --lemmas --again >"$root/out" 2>&1
  grep -q "hand proofs of goals" "$root/out" || { echo "WRONG $1: no report"; tail -5 "$root/out"; failed=1; }
}

# `loop-byte-preserved` closes only with all three lemmas of the rule set together.
cp -r "$tests/together" "$root/longest"
ran "three lemmas together" "$root/longest"
says "three lemmas that close a goal only together stay" "lemmas: 3 of 3 close goals, and none of those can be left out"
says "and the rule set names them" "default_tactic = (auto, grows, placed, stays_first)$"

# A lemma that closes nothing, beside them.
sed -i 's/^pub ruleset default_tactic = (auto, grows, placed, stays_first)$/pub spare : (n : ℕ) → n ≤ n + 1\nspare n = omega\n\npub ruleset default_tactic = (auto, grows, spare, placed, stays_first)/' "$root/longest/proofs/Lib.antt"
ran "a spare lemma beside them" "$root/longest"
says "the spare lemma is named as one that the rule set can lose" "can lose, since every goal closes without them: spare$"
says "the three others stay" "default_tactic = (auto, grows, placed, stays_first)$"
says "the final trial has the set that the report names" "checked: with exactly the rule set above"

# A rule set of which no entry is needed: the library `steps` beside a new crate, with a spare lemma.
sed -i 's/^pub from Rattle.core.specs.Lemmas.Auto use auto as default_tactic$/from Rattle.core.specs.Lemmas.Auto use auto\n\npub spare : (n : ℕ) → n ≤ n + 1\nspare n = omega\n\npub ruleset default_tactic = (auto, spare)/' "$root/steps/proofs/Lib.antt"
grep -q "(auto, spare)" "$root/steps/proofs/Lib.antt" || { echo "error: the template's steps has changed, so this test has to change with it" >&2; exit 2; }
grep -q "use .*ℕ" "$root/steps/proofs/Lib.antt" || sed -i '0,/^from /s//from Prim.Native.Nat use ℕ, ◌+◌, ◌≤◌\nfrom /' "$root/steps/proofs/Lib.antt"
ran "a set of which nothing is needed" "$root/steps"
says "it is told that no goal needs one" "lemmas: no goal needs one"
says "and the set is named" "default_tactic = (auto)$"

[ $failed = 0 ] && echo "needless --lemmas: all as wanted"
exit $failed
