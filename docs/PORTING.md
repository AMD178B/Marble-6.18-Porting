# 从 6.6.165 到 6.18.39

## 测试边界

| 项目 | 范围 |
|---|---|
| 硬件 | marble / SM7475，taro 平台。设备树覆盖 M16T 36_02_0a 与 36_0d_0b，695 × 1545。记录未独立确认测试机的面板修订 |
| 最近实机对照 | HyperOS OS4.0.8.0.XPCCNXM，槽 A，6.6.165-4k-marble-r1 |
| 实验分支 | Android 17 ACK 6.18.39，ARM64 4 KiB，Rootless，YARP 4.0.0 |
| 最近一次实机 | V3.24，OTG 未通过，已回到 6.6。原记录中七分区回读一致，解锁、触控正常 |
| 最新离线 | V3.25，仅诊断候选。fastbootd_ready=false。尚未进行本版实机测试 |

## 依赖顺序和关键变化

| 阶段 | 现象与处理 | 仍需验证 |
|---|---|---|
| A、B | 从 4 KiB ACK 配置起步，保留 ACK 调度器。先准备 SCM/QTEE、SMMU、DMA-BUF、ICE，再按符号依赖构建 MMRM、SecureMSM、Synx 和 fence | 编译通过后还要验证实际探测与固件返回值 |
| C、D | 适配 DRM/SDE、面板、Xiaomi 触控和 Goodix。处理双击唤醒、MIHW 选择和显示控制 | 亮屏、触控与 Android 合成器分别验收 |
| E1、E2 | 依次移植 KGSL、FastRPC、音频、相机、视频、QCA6490、蓝牙、IPA、RMNET 和 NFC。处理 GSI 缺少回调及映射失败 | 模块签名及 CRC 无法证明射频、音视频链路工作 |
| V3.15 | UFS ICE 间接参数使用注册过的共享内存，ES1/ES5 两次实机记录均为 a0=0 r=0。随后音频子设备触发 of_iommu_get_resv_regions 空指针 | 完整 Android FBE 解锁仍待实测 |
| V3.16–17 | SPF 总线显式声明地址和长度 cells 均为 1，OF 翻译失败时退出。CDC-ACM 诊断驱动补全字符串表，修正交还控制器时的 composite unbind 异常。随后出现 Recovery 用户态 signal 11 | 需区分内核异常和 Recovery 服务重启 |
| V3.18–19 | 修正 DSI bridge 引用和 DRM FOP_UNSIGNED_OFFSET。增加 Waipio modem PAS、Ukee 服务域、RPMh v3、电池和温控适配，使用 lz4hc,12。YARP 触控可用，但 USB 传输不稳定 | PAS 匹配未证明基带上线。一次 47,154 字节日志拉取成功并非稳定性证明 |
| V3.20–21 | 修正 End Transfer 状态、TRB 归还条件、满环保留及断开同步。追踪请求几何信息和完成状态。V3.20 第 11 轮 ADB 断开，V3.21-D 重试亦失败。一次 Android 尝试未能正常进入系统 | eventfd_read 是等待点，仅靠线程栈无法认定丢中断 |
| V3.22 R1–R3 | 纠正固件挂载及标签，处理 ADSP 请求时序。R2 一笔 24 字节 IN 等约 23 秒，断开才返回 -108。R3 见 ADSP running、port0 和电源节点 | 电源节点存在仍需单验下游 USB 设备 |
| V3.23 | 电脑侧曾 configured high-speed。接盘后 host/source、xHCI up，看到两个根集线器，下游设备和存储均为零。接回电脑时曾停在 default high-speed | 区分角色切换、总线枚举和存储驱动 |
| V3.24 | 传递 repeater 及 PHY 初始化错误，记录端口状态和角色。接盘后终端停顿并自动重启 | 缺少重启前调用栈，不能确定是软件阻塞、panic 或硬件复位 |
| V3.25 | 增加 USB2 端口复位历史、首次错误和 EP0 描述符完成记录。诊断摘要先打印缓存，移除 regulator 遍历，电压读取单独触发 | 待实机验证 |

## 复现窗口与证据

同一 U 盘与转接头在 6.6 下正常可读，USB 存储驱动创建 SCSI host。V3.24 的初始化记录如下。

| 项目 | 6.6 对照 | 6.18 实机 V3.24 |
|---|---|---|
| 接盘 | 看到下游 USB 设备及块设备 | host/source、xHCI up、Hub 2、USB 0、MSC 0 |
| USB 电源遥测 | online=0，5.195 V | online=0，5.194 V |
| USB2 PORTSC | 无同瞬间原始值 | 0x000006e1，PP=1 CCS=1 CSC=0 PED=0 PR=0 PRC=0 PLS=7 SPD=1 OC=0 |
| USB3 PORTSC | 无同瞬间原始值 | 0x0a0002b0，PP=1 CCS=0 PED=0 PR=1 PLS=5 |

软件读到的电压相近，无法排除负载瞬态或连接器侧压降。USB2 已检测连接但未使能，SPD 不能作为稳定协商的结论。CSC 和 PRC 可被软件清除，单帧无法确定是否复位过。USB3 的 PR 也不能代替 USB2 复位历史。故障发生在得到存储块设备之前。

电脑侧另有插盘前的描述符验证失败记录。Recovery 显示 mtp,adb、UDC 已绑定、ffs.mtp 和 ffs.adb 存在，MTP 端点已打开。这些证据不能证明控制传输已完成。分析时先核对 EP0 setup 和完成长度，再检查配置、端点及批量请求。

重启后的诊断屏出现 gzvm、ieee802154、rfkill 返回 -8。它们不在当次 YARP 的 154 项清单，冻结的 6.6 模块和 6.18 的 this_module 分别为 1536 与 1664 字节。跨版本加载是合理怀疑，尚无证据确定文件来源或首次重启原因。第二次启动的心跳不能解释第一次卡死。

## 请求定位方法

按同一端点、方向、请求编号和角色代次关联以下观测。同步操作、错误退出以及禁用 eventfd 的请求未必经过全部阶段。

```text
FFS_SUBMIT → DWC3_QUEUE → DWC3_KICK → DWC3_EVENT → DWC3_RECLAIM
→ DWC3_GIVEBACK → FFS_COMPLETE → KIOCB_COMPLETE → AIO_EVENTFD
```

- 在 KICK 后检查 TRB 所有权、队列深度和端点事件。断线取消与正常完成分开计数。
- 在 GIVEBACK 后核对 FunctionFS 拷贝、ki_complete 和 AIO 通知，记录主机是否实际发起传输。
- 若 Windows 在读取设备描述符时就失败，先分析 EP0。若主机模式没有下游设备，先分析端口电源、复位及 PHY。两类问题不共用同一个完成条件。

## 既有离线构建记录

原 V3.25 工程记录了 255/255 组虚拟双角色传输，42 个函数体与 boot 对应字节一致，vendor_boot 83 项、vendor_dlkm 436 项、25,314 项导入校验，Recovery 154/154 个模块逐字节一致、8,647 项导入校验，五个镜像通过 SHA256_RSA4096 验签。Recovery v4 的内核长度为 0，内核在配套 boot 中。

这些数字属于原本地候选。公开版本移除了非 Rootless 分支和私有输入，未随附上述镜像或完整虚拟机环境。公开源码的复验范围见[构建说明](BUILD.md)。虚拟控制器不涵盖真实 Type-C、电源、板级 PHY、Windows 或 FBE。
