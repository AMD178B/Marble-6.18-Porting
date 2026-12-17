#!/bin/bash
set -eo pipefail
cd "$(dirname "$0")"
work=$PWD
source <(sed -n '5,8p' configure.sh)
export PATH="$PATH:$HOME/.rustup/toolchains/1.98.1-x86_64-unknown-linux-gnu/bin"
o=$work/out/rootless
l=$work/logs/batch-e2
u=$o/batch-e2
mkdir -p "$l" "$u"
(cd modules && sha256sum -c "$work/config/batch-e2.uapi.sha256") > "$l/uapi-e2.log"
(cd common && sha256sum -c "$work/config/batch-e2.common.sha256") >> "$l/uapi-e2.log"
python3 - <<'PY'
from pathlib import Path
import re
base = Path('common/drivers/pci/pcie')
def layout(name):
    return re.findall(r'^#define AER_MAX_TYPEOF_[^\n]+|^struct aer_info \{.*?^};',
                      (base/name).read_text(), re.M | re.S)
core = layout('aer.c')
assert len(core) == 3 and core == layout('aer-info.h'), 'PCI AER counter layout changed'
PY
MARBLE_E2_REFRESH=1 bash batch-e1.sh
for idx in 14 15 9 {16..26}; do
    python3 batch-e2-args.py "$idx" > "$l/m$idx.args"
    mapfile -t opts < "$l/m$idx.args"
    log="$l/m$idx-final-$(date +%s).log"
    rc=0
    make -C "$work/common" ARCH=arm64 LLVM=1 O="$o" -j14 -Otarget \
        "${opts[@]}" modules > "$log" 2>&1 || rc=$?
    echo "$log exit=$rc" | tee -a "$l/results"
    if ((rc)); then tail -40 "$log"; exit "$rc"; fi
    if grep -Ei 'warning:|error:|unmet direct dependencies|undefined!' "$log"; then exit 1; fi
done
python3 verify-batch-b.py --e2 2>&1 | tee "$l/verify.log"
sha256sum -c "$l/SHA256SUMS" > "$l/sha256-check.log"
