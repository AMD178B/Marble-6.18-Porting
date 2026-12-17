#!/bin/bash
set -eo pipefail
cd "$(dirname "$0")"
work=$PWD
source <(sed -n '5,8p' configure.sh)
export PATH="$PATH:$HOME/.rustup/toolchains/1.98.1-x86_64-unknown-linux-gnu/bin"
k=$work/common
o=$work/out/rootless
l=$work/logs/batch-d
q=$o/batch-d
z=$work/modules/qcom/opensource/touch-drivers
mkdir -p "$l" "$q"
# In-tree modules use the combined kernel modpost pass. Rebuild all providers
# with this release and pass only external CRCs to the out-of-tree clients.
refresh=refresh-for-d
if [[ "$1" == refresh-for-e1 ]]; then
    l=$work/logs/batch-e1
    mkdir -p "$l"
    refresh=refresh-for-e1
fi
if [[ "$MARBLE_E2_REFRESH" == 1 ]]; then l=$PWD/logs/batch-e2; fi
bash batch-c.sh "$refresh"
log="$l/goodix-final-$(date +%s).log"
rc=0
make -C "$k" O="$o" ARCH=arm64 LLVM=1 -j12 -Otarget \
    M="$z" MO="$q/touch" KERNEL_SRC="$k" TOUCH_ROOT="$z" \
    CONFIG_MSM_TOUCH=m CONFIG_QTS_ENABLE=y CONFIG_TOUCHSCREEN_GOODIX_BRL=y \
    KCFLAGS="-I$k/drivers/input/touchscreen/xiaomi" \
    KBUILD_EXTRA_SYMBOLS="$o/batch-c/Module.symvers" modules > "$log" 2>&1 || rc=$?
echo "$log exit=$rc" | tee -a "$l/results"
if ((rc)); then tail -50 "$log"; exit "$rc"; fi
if grep -Ei 'warning:|error:|undefined!' "$log"; then exit 1; fi
cc -std=c11 -Wall -Wextra -Werror -DSHIM_TEST -Dreadlink=test_readlink \
    -Dioctl=shim_ioctl -c userspace/touch_ioctl_shim.c -o "$q/touch-shim-test.o"
cc -std=c11 -Wall -Wextra -Werror -I"$o/usr/include" batch-d-host.c \
    "$q/touch-shim-test.o" -o "$q/batch-d-host"
"$q/batch-d-host" | tee "$l/touch-shim.log"
if [[ "$refresh" == refresh-for-e1 ]]; then
    cat "$o/batch-c/Module.symvers" "$q/touch/Module.symvers" > "$q/Module.symvers"
    exit 0
fi
python3 verify-batch-b.py --touch 2>&1 | tee "$l/verify.log"
sha256sum -c "$l/SHA256SUMS" > "$l/sha256-check.log"
