# Alpine iLX-507 firmware notes

This guide covers the installed v6.0.000 storage capture and the Alpine v5.0.001 USB update package. They are separate sources.

- [Dumps and firmware](dumps.md) explains what each file contains, the limits of the backup, and how to verify the image.
- [Tools](tools.md) covers receiving a dump, checking an image, and inspecting the update package. It also lists the [BusyBox extracts and archived RPMB prototypes](tools.md#busybox-and-rpmb-files).

Paths are relative to the local workspace root. The public docs can be read without the files listed below.

| Folder | Contents |
| --- | --- |
| `dumps/` | Grouped by source. `v6-device/` holds the original captures and their extracts. `v5-update/` holds the older package extracts. |
| `firmware/` | Vendor update bundle and boot-screen example. |
| `tools/` | Dump receiver, offline image and package inspection, and Windows volume inventory. |

Eventually raw captures will be removed, due to privacy concerns. Captures may contain paired-device records, user data, and audio.

## Full Dumps
Full files can be found below, GitHub has a file size limitation so most raw dumps will be contained there.

https://drive.google.com/drive/folders/1IBzUGBNBxVnWqe0PyQWBqhfmmFYX8c7u?usp=sharing
