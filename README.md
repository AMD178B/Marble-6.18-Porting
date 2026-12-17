# Marble · Android 17 / Linux 6.18 移植

Redmi Note 12 Turbo / POCO F5（`marble`，SM7475）。这里维护 Android Common Kernel、Qualcomm 外部模块、设备树和 YARP Recovery 的源码差异，以及从早期启动到 USB 双角色调试的实测记录。

**当前为 Rootless Diag V3.25，实验性源码，尚未通过实机 Gate 1。** 6.6.165 是可工作的对照。6.18 已在 YARP 看到显示、触控、ADSP 和 Type-C 角色切换。外接盘枚举、电脑端稳定传输和 Android 正常启动仍未通过验收。请勿把这份源码当作可刷包。

[移植记录与现场证据](docs/PORTING.md) · [还原源码与离线测试](docs/BUILD.md) · [分仓变更索引](docs/CHANGES.md) · [协作方式](CONTRIBUTING.md)

| 目录 | 内容 | 建议从这里开始 |
|---|---|---|
| [common](common) | ACK 6.18.39，4 KiB 页，504 个按哈希引入的 6.6 源文件，51 组补丁 | [USB](common/patches/usb.patch)、[UFS](common/patches/ufs.patch)、[PAS](common/patches/remoteproc.patch) |
| [modules](modules/patches) | 19 组外部模块补丁 | [显示](modules/patches/display-drivers.patch)、[触控](modules/patches/touch-drivers.patch)、[IPA](modules/patches/dataipa.patch) |
| [devicetrees](devicetrees/patches/marble.patch) | Ukee / Cape 板级描述与 overlay | 音频总线、显示、内存保留区 |
| [yarp](yarp/patches/marble.patch) | taro 设备配置、固件装载、FunctionFS、154 项加载顺序和校验工具 | Recovery 运行时及依赖 |
| [workspace](workspace) | Kconfig 快照、分批编译配方、用户态兼容源码 | [配置](workspace/diag-v3.25.config) |
| [tests](tests) | 单屏诊断脚本、模拟文件树、USB 控制器函数测试 | [主机回归](tests/test-v325.py) |

## 快速开始

在 Linux 上使用 Git 和 Python 3.10+，预留多个源码树的空间。输出目录必须不存在。还原过程会从 [sources.json](sources.json) 指定的五个公开上游取源码，不执行上游构建脚本。可选离线缓存见[构建说明](docs/BUILD.md)。

```sh
git clone https://github.com/AMD178B/Marble-6.18-Porting.git
cd Marble-6.18-Porting
sha256sum -c SHA256SUMS
python3 prepare.py ../marble-src
python3 tests/test-u.py
```

## 当前最需要的协作

1. **USB Host**　解释 USB2 端口已检测连接但未使能的过程。优先对齐端口复位、端口变化事件和 PHY 返回码。
2. **USB Device**　对齐 Windows 首次设备描述符请求、DWC3 EP0 完成和 FunctionFS 批量请求。三者分开记录。
3. **Recovery 与 Android**　验证 ADSP 固件就绪顺序，核查模块 ABI，避免混用不同内核的模块。正常启动、基带通话、相机、DRM 等仍需独立实测。

## 来源和发布范围

这是独立的源码补丁仓库。锁定版本、上游链接及预期 Git 树均公开。保留第三方源码的版权、署名和原有许可，具体条款见对应上游及每个文件的 SPDX 或许可头。新增的 `prepare.py` 按 [MIT](LICENSE.prepare) 提供，该许可仅适用于这个脚本。

仅维护 Rootless 路径。这里不托管 ROM、分区备份、刷机工具、预编译模块、签名材料、设备原始日志、照片或原始本地 Git 历史。上游源码可能自带预编译文件，不能将它们视为已适配的 6.18 输入。
