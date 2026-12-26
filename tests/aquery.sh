#!/bin/bash
# Writes Bazel's own words for the proving and compiling steps of the diskmap libraries, as the oracle for `plan`.
# Run as root in WSL:  aquery.sh OUT.json
# It works on a copy of the lab under /var/tmp, without the network, and only analyses: nothing is built.
set -euo pipefail
OUT=$1
LAB=~/lab/lab
N=/var/tmp/rattle-win-plan
HERE=$(cd "$(dirname "$0")" && pwd)
DISKMAP=${DISKMAP:-../diskmap/rattle}
PROBE=${PROBE:?set PROBE to the folder of the prover's build}
rm -rf "$N"
mkdir -p "$N/work/main/crates" "$N/bazel-root" "$N/home" "$N/out"
cp "$LAB/bazel" "$N/"
cp -r "$LAB/home/." "$N/home/"
cp -r "$LAB/src" "$N/src"
cp -r "$LAB/bazel-root/cache" "$N/bazel-root/cache"
cp "$LAB/work/main/MODULE.bazel" "$LAB/work/main/.bazelversion" "$LAB/work/main/MODULE.bazel.lock" "$N/work/main/"
for folder in "$DISKMAP"/*/; do
  name=$(basename "$folder")
  [ -f "$folder/bugs.toml" ] || continue
  mkdir -p "$N/work/main/crates/$name"
  for part in BUILD.bazel src specs lemmas proofs; do
    [ ! -e "$folder$part" ] || cp -r "$folder$part" "$N/work/main/crates/$name/"
  done
done
cp -r "$LAB/work/main/crates/template" "$N/work/main/crates/"
cp -r "$PROBE/step4/user" "$N/work/main/crates/user"
cp "$HERE/collect.py" "$N/collect.py"
cat >"$N/go.sh" <<'E'
set -euo pipefail
cd /draft/work/main
b() { local verb=$1; shift; /draft/bazel --output_user_root=/draft/bazel-root --host_jvm_args=-Xmx1000m "$verb" --color=no --curses=no "$@"; }
labels=$(cd crates && for d in */; do
  d=${d%/}
  name=$(sed -n '/rattle_\(library\|binary\)($/,/)/s/^ *name = "\([a-z0-9_]*\)",.*/\1/p' "$d/BUILD.bazel" | head -1)
  printf '//crates/%s:%s ' "$d" "$name"
done)
b aquery "deps(set($labels))" --output=jsonproto >/draft/out/aquery.json 2>/draft/out/aquery.log || { tail -20 /draft/out/aquery.log; exit 1; }
python3 -I /draft/collect.py /draft/out/aquery.json /draft/out/actions.json
/draft/bazel --output_user_root=/draft/bazel-root shutdown >/dev/null 2>&1
E
chown -R user:user "$N"
systemd-run --unit=rattle-win-plan-aquery --wait --pipe --collect --quiet -p User=user -p Group=user -p NoNewPrivileges=yes \
  -p CapabilityBoundingSet= -p PrivateNetwork=yes -p PrivateTmp=yes -p PrivateDevices=yes -p ProtectSystem=strict -p ProtectHome=tmpfs \
  -p TemporaryFileSystem=/mnt:ro -p InaccessiblePaths=/run/WSL -p "BindPaths=$N:/draft" -p Environment=HOME=/draft/home -p Environment=USER=user \
  -p MemoryMax=6G -p MemorySwapMax=4G -p CPUAffinity=12-15 -p Nice=10 -p RuntimeMaxSec=900 /bin/bash /draft/go.sh </dev/null
cp "$N/out/actions.json" "$OUT"
chmod -R u+w "$N"
rm -rf "$N"
