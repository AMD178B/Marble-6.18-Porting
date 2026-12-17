#!/bin/bash
set -eo pipefail
cd "$(dirname "$0")"
work=$PWD
source <(sed -n '5,8p' configure.sh)
export PATH="$PATH:$HOME/.rustup/toolchains/1.98.1-x86_64-unknown-linux-gnu/bin"
k=$work/common
m=$work/modules/qcom/opensource
o=$work/out/rootless
l=$work/logs/batch-e1
if [[ "$MARBLE_E2_REFRESH" == 1 ]]; then l=$PWD/logs/batch-e2; fi
u=$o/batch-e1
mkdir -p "$l" "$u"
(cd "$m" && sha256sum -c "$work/config/batch-e1.uapi.sha256") > "$l/uapi-current.log"
bash batch-d.sh refresh-for-e1
extra=$o/batch-d/Module.symvers
module_group() {
    local part=$1 src=$m/$2
    shift 2
    local log="$l/$part-final-$(date +%s).log" rc=0
    make -C "$k" ARCH=arm64 LLVM=1 O="$o" -j12 -Otarget \
        M="$src" MO="$u/$part" KERNEL_SRC="$k" KBUILD_EXTRA_SYMBOLS="$extra" \
        "$@" modules > "$log" 2>&1 || rc=$?
    echo "$log exit=$rc" | tee -a "$l/results"
    if ((rc)); then tail -50 "$log"; return "$rc"; fi
    if grep -Ei 'warning:|error:|unmet direct dependencies|undefined!' "$log"; then return 1; fi
    extra+=" $u/$part/Module.symvers"
}
module_group kgsl graphics-kernel KGSL_PATH="$m/graphics-kernel" CONFIG_QCOM_KGSL=m
module_group dsp dsp-kernel DSP_ROOT="$m/dsp-kernel"
module_group audio audio-kernel AUDIO_ROOT="$m/audio-kernel" MODNAME=audio_dlkm TARGET_PRODUCT=marble
module_group camera camera-kernel CAMERA_KERNEL_ROOT="$m/camera-kernel" KERNEL_ROOT="$k" CONFIG_MSM_GLOBAL_SYNX=y
module_group video video-driver VIDEO_ROOT="$m/video-driver"
if [[ "$MARBLE_E2_REFRESH" == 1 ]]; then
    cat "$o/batch-d/Module.symvers" "$u"/{kgsl,dsp,audio,camera,video}/Module.symvers > "$u/Module.symvers"
    exit 0
fi
python3 verify-batch-b.py --e1 2>&1 | tee "$l/verify.log"
sha256sum -c "$l/SHA256SUMS" > "$l/sha256-check.log"
