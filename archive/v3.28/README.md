# Marble Linux 6.18 · V3.28 source delta

Source patches only. No firmware, keys, build outputs, device logs or private Git history. This is an incremental archive, not a standalone build or a tested release.

Apply in numeric order with git am in the indicated V3.27 worktree. common starts at b88c0985d, outer at a1173de2. Unrelated maintainer contact context has been trimmed. The ROM experiment and YARP binary synchronization are excluded.

- 01-outer-vbmeta.patch — arm64: dts: qcom: restore the Ukee recovery AVB dependency
- 02-common-fpdt.patch — dt-bindings: input: document Marble fingerprint contact events
- 03-common-fp.patch — Input: expose the Marble side fingerprint contact event
- 04-common-qrtr-clean.patch — net: qrtr: release name service state after draining its worker
- 05-common-qrtr-limit.patch — net: qrtr: restore the Waipio lookup budget
- 06-outer-cdsp.patch — soc: qcom: serialize CDSP power references and publish controls last
- 07-outer-adsp.patch — audio: qcom: serialize ADSP loader commands and drain work
- 08-common-slpi.patch — soc: qcom: initialize SLPI work before publishing loader controls
- 09-common-barkdt.patch — dt-bindings: input: describe PMK8350 power warning interrupts
- 10-common-bark.patch — Input: pm8941-pwrkey - record PMK8350 long-press warnings
- 11-common-minet.patch — net: add the Marble OS4 Minet and MiWiLL providers
- 12-common-millet.patch — android: support the Marble OS4 Millet freezer protocol
- 13-common-profile.patch — arm64: configs: restore the Marble OS4 userspace interfaces
- 14-outer-chosen.patch — arm64: dts: qcom: separate Marble diagnostic boot arguments
- 15-common-dcvs.patch — soc: qcom: publish DCVS paths only after successful initialization
- 16-common-acm.patch — usb: gadget: require explicit opt-in for Marble ACM boot logs
- 17-outer-sde.patch — drm/msm: take a splash reference only after a successful map
