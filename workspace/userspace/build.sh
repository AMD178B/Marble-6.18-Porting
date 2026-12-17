#!/bin/sh
# SPDX-License-Identifier: MIT
set -eu

usage() {
    cat >&2 <<'EOF'
Usage:
  build.sh touch OUT_DIR
  build.sh backlight OUT_DIR PATH/libhidltransport.so PATH/libsdmutils.so
  build.sh rpc-heap OUT_DIR PATH/libc.so PATH/libdmabufheap.so

Use CC to select an Android-capable Clang (default: clang).
EOF
    exit 2
}

[ "$#" -ge 2 ] || usage
component=$1
output_dir=$2
shift 2
case "$component:$#" in
    touch:0|backlight:2|rpc-heap:2) ;;
    *) usage ;;
esac

# Resolve caller-owned inputs before changing directory.
if [ "$#" -eq 2 ]; then
    [ -f "$1" ] && [ -f "$2" ] || usage
    first=$(realpath -e -- "$1")
    second=$(realpath -e -- "$2")
fi

mkdir -p -- "$output_dir"
output_dir=$(realpath -e -- "$output_dir")
source_dir=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
cd "$source_dir"

build() {
    "${CC:-clang}" --target=aarch64-linux-android35 -fuse-ld=lld \
        -shared -fPIC -nostdlib -O2 -Wall -Wextra -Werror \
        -Wl,-z,relro,-z,now,-z,noexecstack "$@"
}

case "$component" in
    touch)
        build -Wl,-soname,libmarble_touch_compat.so \
            -Wl,--version-script=touch-shim.map -Wl,-z,max-page-size=16384 \
            touch_ioctl_shim.c -o "$output_dir/libmarble_touch_compat.so"
        ;;
    backlight)
        build -flto -fsanitize=cfi-icall -fsanitize-cfi-cross-dso \
            -fsanitize-trap=cfi-icall -fvisibility=default -mbranch-protection=standard \
            -Wl,-soname,libmb_blfix.so -Wl,--build-id=sha1 -Wl,-z,nodelete \
            -Wl,--pack-dyn-relocs=none -Wl,--no-as-needed \
            "$first" "$second" backlight_compat.c -o "$output_dir/libmb_blfix.so"
        ;;
    rpc-heap)
        build -Wl,-soname,libmrpc_heap.so -Wl,--version-script=bridge.map \
            -Wl,-z,max-page-size=16384 -Wl,--no-as-needed "$first" "$second" \
            -Wl,--no-undefined -o "$output_dir/libmrpc_heap.so" rpc_heap_bridge.c
        ;;
esac
