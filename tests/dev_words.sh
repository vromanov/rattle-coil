#!/bin/bash
# Writes the words of the lab's trial script of a crate, one to a line, as the oracle for `plan`'s trial step. The lab's
# `check trial CRATE_FOLDER` has to have run. Run as user in WSL:  dev_words.sh CRATE_FOLDER OUT.txt
set -euo pipefail
crate=$(readlink -m "$1")
name=$(basename "$crate")
state=~/lab/lab/states/$(printf %s "$crate" | sha256sum | cut -c1-16)
script=$(ls "$state"/kit/runfiles/_main/crates/"$name"/*.dev)
# The line that starts the theorem, with the script's quoting read back by a shell. Nothing of it runs.
line=$(grep -m1 -E '^\./.* theorem ' "$script")
state=STATE
out=$(readlink -m "$2")
# shellcheck disable=SC2086
eval "set -- $(printf '%s' "$line" | sed 's/"\$(nproc)"/NPROC/; s/"\$@"//; s/"\$state\/theorem"/STATE\/theorem/')"
printf '%s\n' "$@" >"$out"
