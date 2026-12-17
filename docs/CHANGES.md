# 分仓变更索引

这里按各自仓库的提交顺序摘录技术标题，便于搜索代码和定位移植阶段。三个列表独立排序。原工程还含当时未单独提交的诊断改动，实际代码以本仓库的补丁为准。部分历史标题记录了早期变体和旧 Recovery，公开配方仅支持 Rootless。

## ACK 与平台驱动

1. Phase 1: integrate Marble 4K defconfigs, platform selections and HyperOS sources
2. Batch A: bring up 4K ACK Image, Waipio platform, Cape UFS, ICE and Nova
3. Batch B: port Waipio SCM, QTEE, DMA-BUF and SMMU infrastructure
4. Waipio: restore wrappedkey_v0 ICE with legacy ES calls and TME transport
5. Waipio: provide SDE display services and DRM helpers on ACK 6.18
6. Marble: restore touch UAPI and register thermal_message with thermal core
7. marble: bring up Waipio GPU, DSP and multimedia providers for E1
8. marble: restore E1 camera power and flash providers
9. marble: restore Waipio PCIe/MHI, SLIMbus and IPA USB GSI providers for E2
10. arm64: marble: port remaining Waipio drivers and keep ACK scheduler
11. spmi: pmic-arb: honor Waipio split bus IDs and shared register windows
12. soc: qcom: llcc: restore the ten Ukee slices and device match
13. regulator: fixed: restore separate QTI driver and consumer hooks
14. firmware: psci: retry a returned Ukee panic reset via SYSTEM_RESET
15. iommu/arm-smmu: Find Waipio providers during registration
16. scsi: ufs: qcom: Initialize the PHY before the first clock vote
17. phy: qcom: Preserve the regulator init symbol version
18. coresight: Skip initial MMIO self-claim clearing on Ukee
19. firmware: qcom: use registered QTEE arguments for Ukee sends
20. mailbox: msm: restore the Ukee AOP edge via AOSS
21. firmware: qcom: use the Ukee QTEE bridge for indirect ICE arguments
22. soc: qcom: carry Marble DDR sampling and accepted touch gestures
23. iommu/of: Stop parsing a reservation on DMA translation failure
24. dt-bindings: arm: qcom: document the Ukee root compatible
25. soc: qcom: pd_mapper: describe the Ukee protection domains
26. dt-bindings: soc: qcom: describe the RPMh v3 sleep counters
27. soc: qcom: stats: read the Ukee RPMh v3 sleep records
28. dt-bindings: remoteproc: describe the Waipio modem on Ukee
29. firmware: qcom: scm: allow a per-peripheral PAS metadata DMA pool
30. remoteproc: qcom: q6v5: resolve the DDR vote before acquiring QMP
31. remoteproc: qcom: pas: bring up the Waipio modem on Ukee
32. remoteproc: qcom: pas: balance proxy votes on failed starts
33. power: supply: qti: restore Waipio charge state and health reporting
34. power: supply: qti: keep microamps out of Waipio thermal votes
35. power: supply: qti: combine Waipio cooling and user charge levels
36. usb: dwc3: gadget: reconcile failed End Transfer with resource state
37. usb: dwc3: gadget: start non-stream transfers with real buffers
38. usb: dwc3: gadget: preserve prepared TRBs across a full ring
39. usb: dwc3: gadget: check bulk TRB ownership before retiring it
40. usb: dwc3: gadget: arm the setup wait before unlocking on disconnect
41. usb: trace Marble FunctionFS requests through native AIO delivery
42. usb: dwc3: record segment geometry and terminal USB status on Marble
43. usb: dwc3: freeze each Marble history window at open
44. usb: gadget: check opt-in synthetic Marble pages on the CPU side
45. usb: gadget: allow bounded linear buffers per FunctionFS mount
46. usb: dwc3: sample Marble bulk state on demand and before stop
47. usb: repeater: propagate eUSB2 revision and tuning I/O errors
48. usb: phy: preserve eUSB2 repeater setup failures
49. usb: dwc3: check legacy PHY initialization before generic PHYs
50. usb: xhci: expose a passive Marble root port snapshot
51. usb: dwc3: trace role changes and control requests on Marble
52. usb: dwc3: avoid replaying port change bits on early power off
53. usb: trace Marble host setup and root port reset outcomes
54. usb: dwc3: retain Marble descriptor completion evidence

## 外部驱动、设备树和工作区

1. Phase 1: record Marble device trees, Group E modules and workspace inputs
2. Batch A: enforce rootless and Nova platform configuration checks
3. Batch B: build MMRM, SecureMSM Group E, Synx and fences and verify ELF CRCs
4. Batch B: order ICE and deferred-free providers and validate both module lists
5. Batch C: port Marble DRM/SDE and MI display to ACK 6.18
6. Batch D: build Marble Goodix and QTS with Xiaomi touch and thermal providers
7. marble: port KGSL, FastRPC, audio, CamX and VIDC to ACK 6.18 (E1)
8. marble: port QCA6490, Bluetooth, IPA, RMNET and NXP NFC to ACK 6.18 (E2)
9. marble: build and verify 4K OS3 dual-variant images on the ACK scheduler
10. marble: rebuild r31 Skyward and vendor_boot for the 6.18 Rootless module ABI
11. arm64: dts: qcom: make Cape GIC child address and size cells explicit
12. ipa: fail AP context bank setup if a required mapping fails
13. ipa: stop the channel 20 workaround on ring allocation failure
14. dataipa: gsi: handle global errors without an owner callback
15. input: goodix: report accepted double taps as KEY_WAKEUP
16. display: msm: restore Marble primary panel controls for SDM
17. arm64: dts: qcom: match Marble M16T 36_02_0a panel dimensions
18. arm64: dts: qcom: Describe the Marble SPF audio bus cells
19. drm/msm: Manage the DSI bridge and balance encoder lookups
20. drm/msm: Advertise unsigned offsets for DRM opens
21. phase3: pack rootless vendor_dlkm for the 6.6 LZ4 reader
22. input: goodix: skip ISP when firmware and configuration match
23. input: goodix: do not force an update on probe read errors
24. input: goodix: confirm automatic ISP decisions before reset
25. input: goodix: retain ISP errors across the final reset
26. Input: goodix: propagate reset failures before programming
27. Input: goodix: check the ISP control register writes

## YARP Recovery

1. marble: port taro recovery to the signed rootless 6.18.39 4K module set
2. marble: refresh the complete recovery set from rootless diag-v2
3. marble: pair YARP recovery with rootless V3.15 and gate USB on the ramdisk modules
4. marble: Pair YARP with V3.16 kernel, SPF overlay and signed modules
5. marble: sync YARP with the V3.17 USB handover fix
6. marble: Sync the V3.18 YARP kernel and trace USB configuration
7. marble: Pair YARP with V3.19 and load the ADSP battery path
8. marble: Refresh V3.19 for the Waipio charger ABI
9. marble: Pair YARP with the V3.20 USB diagnostic kernel
10. marble: Pair YARP with the V3.21 USB diagnostic kernel
11. marble: wait for live FunctionFS endpoints before binding YARP
12. marble: bring up ADSP firmware before relying on Type-C roles
13. marble: pair YARP with the V3.22 USB test kernel
14. marble: label the read-only modem mount for firmware loading
15. marble: keep bounded USB snapshots in recovery RAM
16. marble: verify the modem mount before requesting ADSP
17. marble: associate modem firmware inodes with their own mount
18. marble: sync recovery inputs with rootless diag v3.23
19. marble: sync V3.24 USB diagnostics and signed recovery modules
20. marble: sync V3.25 USB diagnostics and signed recovery modules
