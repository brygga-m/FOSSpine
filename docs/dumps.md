# Dumps and firmware

[Back to the index](README.md)

## Original v6.0.000 device captures

| Workspace path | Source and contents |
| --- | --- |
| `dumps/v6-device/ILX507 v6.0.000 Firmware - eMMC Dump - Part 1/` | Installed v6.0.000 eMMC user-area image, `ilx507_emmc_full.bin`, and its SHA-256 record. The image is 7.28 GiB. |
| `dumps/v6-device/ILX507 v6.0.000 Firmware - Runtime Snapshot/` | Capture manifest, archives, and runtime diagnostics. `extras/boot0.img` and `extras/boot1.img` are the separate 8 MiB eMMC boot areas. `extras/etc.tar.gz` and `extras/varlocal.tar.gz` contain configuration and application data. `runtime_snapshot/` contains kernel, filesystem, and network diagnostics. |
| `dumps/v6-device/pulled_pcm/` | Eight `.PCM` files copied from the head unit. Sample rate, channel layout, and filename suffix meanings are unverified. |

The user-area image was streamed from a running system. The checksum verifies the saved copy, and filesystem contents may have changed during capture. The runtime snapshot’s `extras/rpmb.img` is empty. Restoration has not been verified.

## v6.0.000 device extracts

The files below match the corresponding ranges in `ilx507_emmc_full.bin` byte-for-byte. The `p2` and `p4` in the filenames are zero-based indices.

| Workspace path | Source in the saved image |
| --- | --- |
| `dumps/v6-device/extracts/rootfs_p2_system.img` | GPT partition 3, `system`. Mounted as `/` at capture. |
| `dumps/v6-device/extracts/rootfs_p4_system1.img` | GPT partition 5, `system1`. Secondary Linux system slot. |
| `dumps/v6-device/extracts/a7s_root.img` | GPT partition 7, `a7s_root`. Installed A7 media filesystem with 1,380 CPIO entries. |

## v5.0.001 update extracts

These files came from the older USB update at `firmware/Alpine v5.0.001 Firmware/Update/A.23.D0.05.00.01.00.pak`.

| Path under `dumps/v5-update/` | Source and coverage |
| --- | --- |
| `package-entries/a7kernel.pak`, `boot.pak`, `kernel.pak`, `mcu.pak` | Saved entries from the update archive, before component decoding. |
| `package-entries/versions.dat`, `rootfs.dat` | Version and root filesystem manifests from the update archive. |
| `decoded/a7rootfs_dec.cpio` | Decoded A7 root filesystem component. Contains a complete CPIO archive with 1,379 entries. |
| `a7-rootfs-files/` | 59 selected startup scripts, programs, and libraries. All 59 match the v5 A7 archive, including nine that differ from the installed v6 archive. |
| `decoded/mcu_decrypted.bin` | Decoded v5 MCU component with an SNOR_ROM marker and R5 task names. Its match to the active v6 MCU firmware is unverified. |
| `decoded/a7kernel_dec.bin`, `boot_dec.bin`, `kernel_dec.bin` | Decoded component outputs with recognizable wrappers. Complete kernel and boot payloads remain unverified. |
| `decoded/boot-4.14.137-r0.img` | 446,104-byte fragment from the kernel wrapper. |
| `inventory/inventory.json`, `versions.dat.txt`, `rootfs.dat.txt` | Offline package inventory and text copies of both manifests. |

The project has no verified complete v5 main filesystem extract. The [BusyBox binaries](tools.md#busybox-and-rpmb-files) are ARM executables from the v5 A7 filesystem and are kept with those extracts.

## Files of unverified origin

`dumps/unverified/` contains `a7rootfs.pak`, `updatemgr`, and `updatemgr_candidate`. Their source and version are unconfirmed.

## Verify a local copy

Run from the workspace root in PowerShell.

```powershell
$dump = 'dumps/v6-device/ILX507 v6.0.000 Firmware - eMMC Dump - Part 1'
$image = Join-Path $dump 'ilx507_emmc_full.bin'
$record = Join-Path $dump 'sha256_emmc_full_desktop.txt'
$expected = ((Get-Content -LiteralPath $record -TotalCount 1).Trim() -split '\s+')[0]
$actual = (Get-FileHash -LiteralPath $image -Algorithm SHA256).Hash
if ($actual -ne $expected) { throw 'Image checksum mismatch' }
'Image checksum matches'
```
