"""Read-only Alpine update inspection. Does not execute firmware or create updates.

Usage: python inspect_update.py FIRMWARE_DIRECTORY OUTPUT_DIRECTORY
Uses only the Python standard library. Keeps original files untouched.
The public ZIP password is from NCC Group's RomHack 2024 presentation, slide 38.
"""
import collections
import hashlib
import json
import math
from pathlib import Path
import struct
import sys
import zipfile


def digest(stream):
    h = hashlib.sha256()
    while chunk := stream.read(4 * 1024 * 1024):
        h.update(chunk)
    return h.hexdigest()


def file_digest(path):
    with path.open('rb') as stream:
        return digest(stream)


def entry_info(entry):
    return dict(name=entry.filename, size=entry.file_size,
                stored_size=entry.compress_size, method=entry.compress_type,
                flags=hex(entry.flag_bits), crc32=f'{entry.CRC:08x}',
                header_offset=entry.header_offset, extra_hex=entry.extra.hex())


def inspect(base, out):
    base, out = Path(base).resolve(), Path(out).resolve()
    if base == out or base in out.parents:
        raise ValueError('Output must be outside the original firmware directory')
    pak = base / 'Update' / 'A.23.D0.05.00.01.00.pak'
    sign = base / 'Update' / 'collective_sign_info.dat'
    source_paths = [base / 'Update.zip', pak, sign]
    result = {'analysis_date': '2026-12-14', 'source_directory': str(base),
              'method': 'Static inspection; no firmware executed or device contacted',
              'files': [{'path': str(p), 'bytes': p.stat().st_size,
                         'sha256': file_digest(p)} for p in source_paths]}
    with zipfile.ZipFile(base / 'Update.zip') as archive:
        result['outer_entries'] = [entry_info(i) for i in archive.infolist()]
        with archive.open('Update/' + pak.name) as stream:
            embedded_hash = digest(stream)  # Also completes ZIP CRC verification.
        result['extracted_pak_matches_zip'] = embedded_hash == result['files'][1]['sha256']
        result['extracted_metadata_matches_zip'] = archive.read('Update/' + sign.name) == sign.read_bytes()
    result['public_zip_password'] = '0123456789'
    result['password_source'] = 'NCC Group, RomHack 2024, slide 38'
    manifests, samples = {}, []
    with zipfile.ZipFile(pak) as archive:
        result['inner_entries'] = [entry_info(i) for i in archive.infolist()]
        for entry in archive.infolist():
            if entry.filename in ('versions.dat', 'rootfs.dat'):
                if entry.file_size > 4096:
                    raise ValueError('Unexpected manifest size')
                manifests[entry.filename] = archive.read(entry, pwd=b'0123456789').decode('ascii')
            else:
                with archive.open(entry, pwd=b'0123456789') as stream:
                    sample = stream.read(131072)
                counts = collections.Counter(sample)
                entropy = -sum((n / len(sample)) * math.log2(n / len(sample)) for n in counts.values())
                samples.append(dict(name=entry.filename, sample_bytes=len(sample),
                                    first_64_hex=sample[:64].hex(),
                                    sample_sha256=hashlib.sha256(sample).hexdigest(),
                                    sample_entropy_bits_per_byte=entropy,
                                    note='Prefix sampled only; full entry CRC not checked'))
    result['manifests'] = manifests
    result['payload_prefix_samples'] = samples
    raw = sign.read_bytes()
    magic, count = struct.unpack_from('>II', raw)
    if magic != 0x88ff55aa or count != 4:
        raise ValueError('Unexpected signature metadata layout')
    names = ['header', 'upd_pkg.sig (research identification)',
             'host_info.dat (research identification)', 'pkg_info.sig (research identification)']
    blocks = []
    for n in range(count):
        index, size, offset = struct.unpack_from('>III', raw, 8 + n * 12)
        if offset + size > len(raw):
            raise ValueError('Metadata block exceeds file')
        block = raw[offset:offset + size]
        blocks.append(dict(index=index, bytes=size, offset=offset,
                           label=names[index], sha256=hashlib.sha256(block).hexdigest()))
    result['signing_metadata'] = dict(magic=f'{magic:08x}', blocks=blocks,
        visible_strings=['LICENSE', 'Neusoft-IVI', '0000000000000000'],
        signature_status='Not cryptographically verified; public key unavailable')
    result['limitations'] = [
        'Firmware image contents remain opaque after ZIP decryption.',
        'High entropy supports but does not by itself prove encryption or identify a cipher.',
        'AES and RSA algorithm identifications come from related-platform research.',
        'No installed version, iLX-507 hardware identity, secure boot, rollback or recovery validation.',
        'No proof any published Halo9 vulnerability applies to this physical unit.',
        'ZIP CRC/hash consistency is not vendor authenticity verification.'
    ]
    out.mkdir(parents=True, exist_ok=True)
    (out / 'inventory.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    for name, content in manifests.items():
        (out / (name + '.txt')).write_text(content, encoding='ascii')
    print(json.dumps(dict(output=str(out), extracted_pak_matches_zip=result['extracted_pak_matches_zip'],
                         extracted_metadata_matches_zip=result['extracted_metadata_matches_zip'],
                         inner_entries=len(result['inner_entries']),
                         payload_samples=len(samples), manifests=manifests), indent=2))


if __name__ == '__main__':
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    inspect(sys.argv[1], sys.argv[2])
