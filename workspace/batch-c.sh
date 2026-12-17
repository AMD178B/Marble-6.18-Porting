#!/bin/bash
set -eo pipefail
cd "$(dirname "$0")"
work=$PWD
source <(sed -n '5,8p' configure.sh)
export PATH="$PATH:$HOME/.rustup/toolchains/1.98.1-x86_64-unknown-linux-gnu/bin"
k=$work/common
m=$work/modules/qcom/opensource
o=$work/out/rootless
l=$work/logs/batch-c
refresh=refresh-for-c
if [[ "$1" == refresh-for-d ]]; then
    l=$work/logs/batch-d
    refresh=refresh-for-d
elif [[ "$1" == refresh-for-e1 ]]; then
    l=$work/logs/batch-e1
    refresh=refresh-for-e1
fi
if [[ "$MARBLE_E2_REFRESH" == 1 ]]; then l=$PWD/logs/batch-e2; fi
p=$o/batch-b
c=$o/batch-c
mkdir -p "$l" "$c"
build() {
    local rc=0 log="$l/$1-final-$(date +%s).log"
    shift
    make -C "$k" ARCH=arm64 LLVM=1 O="$o" -j12 -Otarget "$@" > "$log" 2>&1 || rc=$?
    echo "$log exit=$rc" | tee -a "$l/results"
    if ((rc)); then tail -50 "$log"; return "$rc"; fi
    if grep -Ei 'warning:|error:|unmet direct dependencies|^WARNING:|undefined!' "$log"; then return 1; fi
}

build config marble_rootless_defconfig
grep -qx CONFIG_ARM64_4K_PAGES=y "$o/.config"
if grep -q "^CONFIG_KSU=" "$o/.config"; then exit 1; fi
build image Image vmlinux
mapfile -t targets < <(cat config/batch-{b,c}.targets)
if [[ "$refresh" == refresh-for-d || "$refresh" == refresh-for-e1 ]]; then
    mapfile -t touch_targets < config/batch-d.targets
    targets+=("${touch_targets[@]}")
fi
if [[ "$refresh" == refresh-for-e1 ]]; then
    mapfile -t e1_targets < config/batch-e1.targets
    targets+=("${e1_targets[@]}")
fi
if [[ "$MARBLE_E2_REFRESH" == 1 ]]; then
    mapfile -t e2_targets < config/batch-e2.targets
    targets+=("${e2_targets[@]}")
fi
build providers "${targets[@]}"
# Rebuild the Batch B external modules with the current kernel release.
bash batch-b.sh "$refresh"
build ext M="$m/mm-drivers/msm_ext_display" MO="$c/ext" KERNEL_SRC="$k" \
    MSM_EXT_DISPLAY_ROOT="$m/mm-drivers" CONFIG_MSM_EXT_DISPLAY=m \
    KBUILD_EXTRA_SYMBOLS="$p/Module.symvers" modules
build display M="$m/display-drivers" MO="$c/display" KERNEL_SRC="$k" \
    DISPLAY_ROOT="$m/display-drivers" CONFIG_DRM_MSM=m MARBLE_LEGACY_ALS=y \
    KBUILD_EXTRA_SYMBOLS="$p/Module.symvers $c/ext/Module.symvers" modules
cc -std=c11 -Wall -Wextra -Werror -I"$m/display-drivers/msm" batch-c-host.c -o "$c/batch-c-host"
"$c/batch-c-host" | tee "$l/host-tests.log"
if [[ "$refresh" == refresh-for-d || "$refresh" == refresh-for-e1 ]]; then
    cat "$p/Module.symvers" "$c"/{ext,display}/Module.symvers > "$c/Module.symvers"
    exit 0
fi
python3 verify-batch-b.py --display 2>&1 | tee "$l/verify.log"
sha256sum -c "$l/SHA256SUMS" > "$l/sha256-check.log"
