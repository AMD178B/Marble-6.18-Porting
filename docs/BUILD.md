# 还原与复验

## 源码组成

[sources.json](../sources.json) 每项依次为公开 Git URL、基准提交，以及应用补丁后的预期 Git tree。donor 仅提供文件，不单独构建。还原器先校验 [SHA256SUMS](../SHA256SUMS)，从 donor 的锁定提交按 [文件清单](../common/donor.tsv) 取出 504 个源文件，再按目录应用补丁并检查每棵树。不要手工把整个 6.6 驱动目录拷入 ACK。

使用大小写敏感、支持符号链接的 Linux 文件系统。路径避免空格，选择独立的空闲位置。在线模式临时取回五个指定版本，含较大的内核与 Recovery 上游。请先检查磁盘空间。输出为源码目录，不继承原仓库分支、提交者或远程配置。

```sh
# 在本公开仓库根目录
python3 prepare.py ../marble-src
```

已经有这五个版本时，可在一个缓存目录下建立 donor.git、common.git、modules.git、devicetrees.git、yarp.git，分别指向对应 bare 仓库或普通克隆的 .git 目录。需要完整对象。还原器只读缓存，在临时索引中应用改动。以下命令与在线模式二选一。

```sh
python3 prepare.py ../marble-src --cache /path/to/cache --verify-only
python3 prepare.py ../marble-src --cache /path/to/cache
```

## 可以单独跑的检查

主机需要 Bash、Python、Clang 及 ASan/UBSan、aarch64-linux-gnu-gcc、ARM64 静态 libc 与 qemu-aarch64。保留 Python 断言。脚本在主机使用模拟的文件树和控制器输入。

```sh
set -eu
src=$(realpath ../marble-src)
python3 tests/test-u.py
C="$src/common" X="$(mktemp -d)" python3 tests/test-v325.py
cd "$src"
(cd modules/qcom/opensource && sha256sum -c ../../../config/batch-e1.uapi.sha256)
(cd modules && sha256sum -c ../config/batch-e2.uapi.sha256)
(cd common && sha256sum -c ../config/batch-e2.common.sha256)
cmp yarp/recovery/root/vendor/lib/modules/modules.load yarp/recovery/root/vendor/lib/modules/modules.load.recovery
```

## 编译参考

本地参考环境使用 Clang/LLVM 21.1.8、Rust 1.93.1、对应 Rust 标准库源码、libclang、bindgen、常规 ARM64 Linux 内核构建依赖。参考环境采用 tools/usr 目录。系统安装工具链的开发者应先在还原工作区调整 configure.sh 第 5–8 行的四个 export，批次配方读取这四行。保持页大小 4096，保留 Kconfig 生成的实际结果。

```sh
# 在还原的 marble-src 目录
set -eo pipefail
work=$PWD
source <(sed -n '5,8p' configure.sh)
o="$PWD/out/rootless/diag-v3.25"
mkdir -p "$o"
cp diag-v3.25.config "$o/.config"
make -C common O="$o" ARCH=arm64 LLVM=1 olddefconfig
grep -x CONFIG_ARM64_4K_PAGES=y "$o/.config"
make -C common O="$o" ARCH=arm64 LLVM=1 -j8 marble/ukee.dtb marble/marble-sm7475-pm8008-diag.dtbo
```

验证设备树后，可用 `MARBLE_OOT=diag-clean python3 build.py rootless` 生成分批配方并尝试编译 Image、内建模块与外部模块。默认并行度最高 14。不要直接运行历史 batch 脚本的独立验证分支。优先检查各批次 Module.symvers 和日志，生产打包、签名、刷写均未集成。用户态兼容组件见 userspace，依赖开发者自行提供的匹配库。

## Recovery

yarp 是上游设备树叠加 24 个配置、脚本与模块清单文件。上游历史预编译目录并未随本仓库重建。不能复用其中的旧 Image、DTBO、hos1 或 miui14 模块。应在独立的 Recovery 构建环境中准备同一构建的 Image、DTBO、154 个匹配模块、依赖表、证书、公钥和验证输入。检查脚本含本地候选的 Image 哈希、release 与布局断言，需要按新构建重新生成并独立核对。不要用跳过断言的方式放行不匹配的模块。

## 本次公开源码复验范围

四棵树均从锁定的本地对象缓存重新还原，72 组补丁全部应用；三份 UAPI/内部接口哈希清单通过。olddefconfig 后已启用配置无变化，ukee.dtb 和 marble-sm7475-pm8008-diag.dtbo 与参考构建逐字节一致。test-u.py、test-v325.py 的主机与 ARM64 用户态测试通过，描述符边界测试每个平台 520 组。未在全新网络环境重拉全部上游，未从公开目录完整重编、签名或实机启动。
