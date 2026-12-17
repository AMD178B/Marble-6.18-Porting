#!/bin/bash
set -eo pipefail
cd "$(dirname "$0")"
m=$PWD/modules/qcom/opensource
l=$PWD/logs/batch-b
case "$1" in
 refresh-for-c) l=$PWD/logs/batch-c ;;
 refresh-for-d) l=$PWD/logs/batch-d ;;
 refresh-for-e1) l=$PWD/logs/batch-e1 ;;
esac
if [[ "$MARBLE_E2_REFRESH" == 1 ]]; then l=$PWD/logs/batch-e2; fi
o=$PWD/out/rootless
k=$PWD/common

work=$PWD
source <(sed -n '5,8p' configure.sh)
export PATH="$PATH:$HOME/.rustup/toolchains/1.98.1-x86_64-unknown-linux-gnu/bin"

p=$o/batch-b
mkdir -p "$p" "$l"
base=(make -C "$k" O="$o" ARCH=arm64 LLVM=1 -j12)
case "$1" in
 all|refresh-for-c|refresh-for-d|refresh-for-e1|mmrm|secure|synx|fence) ;;
 *) echo "usage: bash batch-b.sh all|refresh-for-c|refresh-for-d|refresh-for-e1|mmrm|secure|synx|fence" >&2; exit 2 ;;
esac
grep -qx CONFIG_ARM64_4K_PAGES=y "$o/.config"
if [[ "$1" == all ]]; then
 mapfile -t targets < config/batch-b.targets
 for step in image-final full-final; do
  if [[ "$step" == image-final ]]; then goals=(Image vmlinux); else goals=("${targets[@]}"); fi
  log="$l/$step-$(date +%s).log"
  rc=0
  "${base[@]}" "${goals[@]}" >"$log" 2>&1 || rc=$?
  echo "$log exit=$rc" |tee -a "$l/results"
  if ((rc)); then tail -40 "$log"; exit "$rc"; fi
 done
fi
# Kbuild reads the in-tree Module.symvers automatically.
test -s "$o/Module.symvers"
extra=""
for part in mmrm secure synx fence; do
 case "$part" in
 mmrm) src=$m/mmrm-driver; opts=("MMRM_ROOT=$src");;
 secure) src=$m/securemsm-kernel; opts=("SSG_MODULE_ROOT=$src" CONFIG_DISABLE_TEST_MODULES=y CONFIG_CRYPTO_DEV_QCRYPTO=n CONFIG_HW_RANDOM_MSM_LEGACY=n MARBLE_NATIVE_QSEECOM_LISTENER=y "KCFLAGS=-DSMCINVOKE_TRACE_INCLUDE_PATH=$src/smcinvoke/compat");;
 synx) src=$m/synx-kernel-v1; opts=("SYNX_ROOT=$src" CONFIG_MSM_GLOBAL_SYNX=y "KCFLAGS=-DCONFIG_MSM_GLOBAL_SYNX=1 -DTARGET_SYNX_ENABLE=1");;
 fence) src=$m/mm-drivers/sync_fence; opts=("SYNC_FENCE_ROOT=$m/mm-drivers/" CONFIG_QCOM_SPEC_SYNC=m);;
 esac
 if [[ "$1" == "$part" || "$1" == all || "$1" == refresh-for-[cd] || "$1" == refresh-for-e1 ]]; then
  log="$l/$part-$(date +%s).log"
  rc=0
  "${base[@]}" M="$src" MO="$p/$part" KERNEL_SRC="$k" "KBUILD_EXTRA_SYMBOLS=$extra" "${opts[@]}" modules >"$log" 2>&1 || rc=$?
  echo "$log exit=$rc" |tee -a "$l/results"
  grep -Ei 'error:|warning:|not found|No rule|undefined|fatal|failed' "$log"|sed "s|$work/||g" |head -22 || true
  if ((rc)); then exit "$rc"; fi
  tail -4 "$log"
 fi
 test -s "$p/$part/Module.symvers"
 extra="$extra $p/$part/Module.symvers"
 if [[ "$1" == "$part" ]]; then exit 0; fi
done

if [[ "$1" == refresh-for-[cd] || "$1" == refresh-for-e1 ]]; then
 cat "$p"/{mmrm,secure,synx,fence}/Module.symvers > "$p/Module.symvers"
 exit 0
fi
python3 verify-batch-b.py 2>&1 |tee "$l/verify.log"
