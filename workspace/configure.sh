#!/bin/bash
set -euo pipefail
work=$(cd "$(dirname "$0")" && pwd)
cd "$work"
export PATH="$work/tools/usr/bin:$PATH"
export LD_LIBRARY_PATH="$work/tools/usr/lib/rust-1.93/lib"
export LIBCLANG_PATH=/usr/lib/llvm-21/lib/libclang-21.so.1
export RUST_LIB_SRC="$work/tools/usr/src/rustc-1.93.1/library"
