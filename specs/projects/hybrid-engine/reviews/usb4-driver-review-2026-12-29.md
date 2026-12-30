# Safety review: strix-halo-usb4-driver (engine-lab USB4 pair mode)

- Date: 2026-12-29
- Requested by: the user ("A review for safety first and if it passes you can do it")
- Target: https://github.com/hyukudan/strix-halo-usb4-driver. The engine pins `4668b95`; main is at `d5de947c` and adds patch 0049.
- Reviewed by reading the code only. Nothing was built, installed or run.

## Verdict

**FAIL for a load-test-unload trial on our boxes.** No malicious code or exploitable bug was found. User decision: "sounds like something for us to experiment with and not a ready to use framework." Not installed. StrixFold stays the two-box DeepSeek route.

| # | Severity | Location | Finding | Confidence |
|---|---|---|---|---|
| 1 | HIGH | BUILD.md; scripts/pair/ds41-pair (line 56; `driver_kernel`) | A 49-patch Thunderbolt-core series against Linux 7.3-rc5. It replaces thunderbolt, thunderbolt_stream and thunderbolt_net, and needs a new -rc kernel, or a core built against 7.0 headers that hasn't been qualified. | 9/10 |
| 2 | HIGH | ds41-pair lines 556–569; BUILD.md | With `iommu=pt`, a DMA-lifetime bug in a young, single-maintainer, experimental DMA core has nothing to contain it. The author warns not to unload while DMA users remain. | 7/10 |
| 3 | MEDIUM | ds41-pair lines 742–751, 919–926, 977, 992; usb4-dkms/dkms.conf | Persistent changes: blacklists thunderbolt_net, a ttm GTT override, a udev rule, systemd units, a GRUB `kho=off` setting, and DKMS autoinstall for every future kernel. | 9/10 |
| 4 | MEDIUM | ds41-pair lines 919–921; gpu_stream.c lines 185–270 | The udev rule opens the `/dev/tbstream*` devices and the GPU DMA-BUF ioctls to the user's whole primary group. | 8/10 |
| 5 | LOW | patches/0049 | The pinned commit lacks the XDomain property chunk-length fix, so a peer could make it loop without progress. | 7/10 |
| 6 | LOW | repo metadata | One maintainer, no signed releases, unverified commits. | 8/10 |

## Points in its favour

- GPL-2.0.
- Ioctl inputs are bounds-checked, and DMA addresses come only from dma_buf.
- No mmap.
- Devices are root-only by default.
- The engine's HTTP server binds 127.0.0.1.

## If we experiment with it later (needs a separate user decision)

1. Build a dedicated 7.3-rc5 kernel with its own localversion and boot it once with `grub-reboot`, keeping 7.0 as the default. Don't use DKMS.
2. Use driver commit `d5de947c` or later (it includes 0049).
3. Put the USB4 controllers' IOMMU groups in translated mode (not `pt`). Set `gpu_direct=0`.
4. Make the devices 0660 with a dedicated group, not the user's primary group. Run the root steps by hand, without `--yes-root`. Skip `kho=off` and `ttm.conf`.
5. Rollback: boot 7.0, remove the modprobe.d, udev and systemd files, and confirm thunderbolt_net comes back.
