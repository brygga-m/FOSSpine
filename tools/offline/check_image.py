"""Inspect a saved disk image with 512-byte logical sectors."""

import argparse
from pathlib import Path
import stat
import struct
import sys
from typing import NamedTuple
from zlib import crc32


SECTOR_SIZE = 512
GPT_HEADER = struct.Struct("<8sIIIIQQQQ16sQIII")
MAX_TABLE_BYTES = 16 * 1024 * 1024
EXT_MAGIC_OFFSET = 1024 + 56
ILX507_SIZES_KIB = (
    32768, 10240, 1572864, 10240, 1572864, 8192, 24576, 8192,
    24576, 1331200, 20480, 66560, 1048576, 1572864, 330718,
)
ILX507_MOUNT_STARTS = {3: 86050, 10: 6529058, 13: 9365538, 14: 11462690}


class Partition(NamedTuple):
    number: int
    first_lba: int
    last_lba: int
    name: str

    @property
    def sectors(self):
        return self.last_lba - self.first_lba + 1


def read_at(image, offset, length):
    image.seek(offset)
    data = image.read(length)
    if len(data) != length:
        raise ValueError(f"Short read at byte offset {offset}")
    return data


def read_gpt(image, header_lba, other_header_lba):
    header = read_at(image, header_lba * SECTOR_SIZE, SECTOR_SIZE)
    (
        signature, _, header_size, header_crc, _, current_lba, alternate_lba,
        first_usable, last_usable, disk_guid, entries_lba, entry_count,
        entry_size, entries_crc,
    ) = GPT_HEADER.unpack_from(header)
    location = f"GPT header at LBA {header_lba}"

    if signature != b"EFI PART" or not GPT_HEADER.size <= header_size <= SECTOR_SIZE:
        raise ValueError(f"{location}: invalid signature or header size")
    header_with_blank_crc = header[:16] + bytes(4) + header[20:header_size]
    if crc32(header_with_blank_crc) != header_crc:
        raise ValueError(f"{location}: header CRC mismatch")
    if (current_lba, alternate_lba) != (header_lba, other_header_lba):
        raise ValueError(f"{location}: invalid current or alternate header LBA")

    first_header = min(header_lba, other_header_lba)
    last_header = max(header_lba, other_header_lba)
    if not first_header < first_usable <= last_usable < last_header:
        raise ValueError(f"{location}: invalid usable LBA range")

    table_length = entry_count * entry_size
    if entry_size < 128 or entry_size % 128 or not 0 < table_length <= MAX_TABLE_BYTES:
        raise ValueError(f"{location}: invalid or unsupported entry array size")
    table_sectors = (table_length + SECTOR_SIZE - 1) // SECTOR_SIZE
    if header_lba == first_header:
        table_start, table_end = first_header + 1, first_usable
    else:
        table_start, table_end = last_usable + 1, last_header
    if entries_lba < table_start or entries_lba + table_sectors > table_end:
        raise ValueError(f"{location}: entry array extends outside its reserved range")

    entries = read_at(image, entries_lba * SECTOR_SIZE, table_length)
    if crc32(entries) != entries_crc:
        raise ValueError(f"{location}: entry array CRC mismatch")
    return (first_usable, last_usable, disk_guid, entry_count, entry_size), entries


def read_partitions(image, image_size):
    if image_size < 6 * SECTOR_SIZE or image_size % SECTOR_SIZE:
        raise ValueError("Expected a complete image with 512-byte logical sectors")
    last_lba = image_size // SECTOR_SIZE - 1
    primary_info, entries = read_gpt(image, 1, last_lba)
    backup_info, backup_entries = read_gpt(image, last_lba, 1)
    if primary_info != backup_info or entries != backup_entries:
        raise ValueError("Primary and backup GPT disagree")

    first_usable, last_usable, _, entry_count, entry_size = primary_info
    partitions = []
    for index in range(entry_count):
        offset = index * entry_size
        entry = entries[offset:offset + entry_size]
        if entry[:16] == bytes(16):
            continue
        first_lba, last_lba = struct.unpack_from("<QQ", entry, 32)
        number = index + 1
        if not first_usable <= first_lba <= last_lba <= last_usable:
            raise ValueError(f"Partition {number} is outside the usable LBA range")
        name = entry[56:128].decode("utf-16-le", errors="replace").split("\0", 1)[0]
        partitions.append(Partition(number, first_lba, last_lba, name))

    by_start = sorted(partitions, key=lambda partition: partition.first_lba)
    for previous, current in zip(by_start, by_start[1:]):
        if previous.last_lba >= current.first_lba:
            raise ValueError(f"Partitions {previous.number} and {current.number} overlap")
    return partitions


def check_ilx507_layout(partitions):
    expected_sizes = {
        number: kib * 1024 // SECTOR_SIZE
        for number, kib in enumerate(ILX507_SIZES_KIB, 1)
    }
    actual_sizes = {partition.number: partition.sectors for partition in partitions}
    if actual_sizes != expected_sizes:
        raise ValueError("Partition numbers or sizes differ from the recorded iLX-507 layout")
    for partition in partitions:
        expected = ILX507_MOUNT_STARTS.get(partition.number)
        if expected is not None and partition.first_lba != expected:
            raise ValueError(
                f"Partition {partition.number} starts at LBA {partition.first_lba}; "
                f"expected {expected} for the recorded iLX-507 layout"
            )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image", type=Path, help="path to the raw disk image")
    parser.add_argument(
        "--ilx507-layout", action="store_true",
        help="also compare partition sizes and recorded mount starts with the iLX-507 capture",
    )
    args = parser.parse_args()

    try:
        info = args.image.stat()
        if not stat.S_ISREG(info.st_mode):
            raise ValueError("Expected a regular image file")
        with args.image.open("rb") as image:
            partitions = read_partitions(image, info.st_size)
            print("Primary and backup GPT entries match and pass CRC checks.")
            print("Slot       First LBA       Last LBA   Ext magic  Name")
            for partition in partitions:
                has_ext = partition.sectors * SECTOR_SIZE >= EXT_MAGIC_OFFSET + 2 and (
                    read_at(image, partition.first_lba * SECTOR_SIZE + EXT_MAGIC_OFFSET, 2)
                    == b"\x53\xef"
                )
                print(
                    f"{partition.number:>4} {partition.first_lba:>15} "
                    f"{partition.last_lba:>14}   {'yes' if has_ext else 'no':<9} "
                    f"{ascii(partition.name)}"
                )
            if args.ilx507_layout:
                check_ilx507_layout(partitions)
                print("Partition sizes and recorded mount starts match the iLX-507 capture.")
    except (OSError, ValueError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
