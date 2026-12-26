#!/bin/bash
# Builds out/coil.exe with the unofficial Windows port of Rattle, as rattle/build.sh of the disk map does.
# Run it as root in WSL:
#   wsl -d Ubuntu-24.04 -u root -- bash tmp/rattle-win/build.sh
# The port's compiler runs with no network, no Windows drives and no home folder. It sees a copy of the sources and can
# write only to its output folder. The libraries with promises are proved by `scripts/check`, not here.
set -euo pipefail
KIT=${RATTLE_KIT:-~/lab/port-main/kit}
PROJECT=$(cd "$(dirname "$0")" && pwd)
OUT=${OUT:-$PROJECT/out}
WORK=$(mktemp -d /var/tmp/coil-build.XXXXXX)
trap 'rm -rf "$WORK"' EXIT
mkdir "$WORK/job" "$WORK/out"
cp -r "$PROJECT"/{plan,keep,link,table,coil} "$WORK/job/"
# The judge of `check`, which chooses the lines of an answer: the same one, so that the answer is the same.
cp -r "${JUDGE:-~/.claude/skills/rattle/tool/judge}" "$WORK/job/judge"

# for_target FILE: names the target in a crate's root. Only the copy gets it.
for_target() { sed -i -e '1i #![targets("x86_64-windows")]' -e '/^#!\[targets/d' "$1"; }
for_target "$WORK/job/plan/src/lib.rt"
for_target "$WORK/job/keep/src/lib.rt"
for_target "$WORK/job/link/src/lib.rt"
for_target "$WORK/job/table/src/lib.rt"
for_target "$WORK/job/judge/src/lib.rt"
for_target "$WORK/job/coil/src/main.rt"

cat >"$WORK/job/run.sh" <<'EOF'
set -e
libraries=()
for crate in core os access global alloc heap std; do libraries+=("$crate=/kit/lib/$crate.rti"); done
/kit/rattle build --unproved -O3 --target x86_64-windows --crate-name coil --output /out/coil.exe \
  --library-crates core,os,access,global,alloc,heap,std,plan,keep,link,table,judge,windows "${libraries[@]}" \
  plan=/job/plan/src/lib.rt,core,std keep=/job/keep/src/lib.rt,core,std link=/job/link/src/lib.rt,core,std,plan table=/job/table/src/lib.rt,core,std judge=/job/judge/src/lib.rt,core,std \
  windows=/kit/windows/src/lib.rt,core,std coil=/job/coil/src/main.rt,core,std,plan,keep,link,table,judge,windows
EOF
chmod -R a+rX "$WORK"
find "$WORK/out" -type d -exec chmod 777 {} +
systemd-run --wait --pipe --collect --quiet \
  -p User=nobody -p Group=nogroup -p NoNewPrivileges=yes -p CapabilityBoundingSet= \
  -p PrivateNetwork=yes -p RestrictAddressFamilies=AF_UNIX -p PrivateTmp=yes -p PrivateDevices=yes \
  -p ProtectSystem=strict -p ProtectHome=tmpfs -p "InaccessiblePaths=/mnt /run/WSL" \
  -p ProtectKernelTunables=yes -p ProtectKernelModules=yes -p ProtectControlGroups=yes \
  -p MemoryMax=3G -p MemorySwapMax=0 -p TasksMax=128 -p RuntimeMaxSec=300 -p CPUAffinity=0-7 \
  -p "BindReadOnlyPaths=$KIT:/kit $WORK/job:/job" -p "BindPaths=$WORK/out:/out" /bin/bash /job/run.sh
mkdir -p "$OUT"
cp -r "$WORK/out/." "$OUT/"
