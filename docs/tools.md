# Tools

[Back to the index](README.md)

## Receive a new dump

Run on the computer saving the capture, from the workspace root with Python 3.8 or later.

```powershell
python tools/capture/recv_dump.py "dumps/v6-device/new-capture.bin" --bind "<receiver-ip>" --port 4444
```

Use the receiver computer’s local IPv4 address for `<receiver-ip>`. Omit `--bind` for a sender on the same computer. Once the receiver reports that it is listening, send the raw byte stream to that address and port over a trusted network. The receiver saves one connection and finishes when the sender closes it.

Add `--expected-bytes <count>` when the source size is known. The receiver refuses to overwrite an existing file. An interrupted or failed transfer can leave an incomplete file at the output path. Use a fresh filename to retry.

After reception, [check the saved image](#check-a-saved-image) if it is a raw eMMC image with GPT. Verify it against the source checksum when one is available.

## Inspect the v5 update package

`tools/offline/inspect_update.py` inventories the Alpine v5.0.001 package and compares the expanded files with the original archive. It uses the Python 3.8+ standard library and writes `inventory.json`, `versions.dat.txt`, and `rootfs.dat.txt`.

The input directory must contain the original `Update.zip` alongside its matching expanded `Update/` folder. The local firmware folder currently contains the expanded files. To regenerate the inventory, use a directory containing both inputs and a separate output directory.

```powershell
python tools/offline/inspect_update.py "<firmware-directory>" "<output-directory>"
```

The saved inventory is in `dumps/v5-update/inventory/`. The output includes local file paths. Package consistency checks cover matching files and archive structure. Vendor signature verification is outside the script’s scope.

## Check a saved image

Run from the workspace root with Python 3.8 or later.

```powershell
python tools/offline/check_image.py --ilx507-layout "dumps/v6-device/ILX507 v6.0.000 Firmware - eMMC Dump - Part 1/ilx507_emmc_full.bin"
```

The checker opens a raw image with 512-byte sectors in read-only mode. It validates both GPT copies and lists partition bounds and ext filesystem signatures. The optional `--ilx507-layout` flag also compares partition sizes and known mount starts with the recorded capture.

Use the [checksum procedure](dumps.md#verify-a-local-copy) to verify the whole image against the saved SHA-256. An ext signature alone gives no assurance about filesystem integrity.

## List local volumes on Windows

From PowerShell at the workspace root, run:

```powershell
.\tools\offline\list_storage.ps1
```

The list includes drive letters, filesystem types, and free space for mounted fixed and removable volumes. Use it to identify a USB volume before selecting a path.

## BusyBox and RPMB files

| Files | Where they belong |
| --- | --- |
| v5 BusyBox binaries | `dumps/v5-update/a7-rootfs-files/bin__busybox.nosuid` and `bin__busybox.suid` are ARM firmware extracts. Keep them with their source artifacts. |
| Original capture bundles | `research/experiments/carbyshell/` and `research/experiments/usb payload/` hold the historical device-side executables and scripts. The host-side receiver is in `tools/capture/`. |
| RPMB prototypes | `research/experiments/rpmb_research/` holds the archived prototype scripts, MMC source, disassembly, and toolchain. The project has no verified RPMB capture. |

`research/experiments/busybox_from_fw` is a zero-byte placeholder.
