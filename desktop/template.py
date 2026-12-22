"""Build-time only: expand the NSO read-only segment in an isolated PFS0."""
import hashlib
from pathlib import Path
import struct
import sys
import lz4.block


def expand(data):
    magic, count, names, _ = struct.unpack_from('<4sIII', data)
    if magic != b'PFS0' or count != 2:
        raise ValueError('Unexpected module layout')
    base = 16 + 24 * count + names
    result = bytearray(data[:base])
    for i in range(count):
        entry = 16 + 24 * i
        offset, size, index = struct.unpack_from('<QQI', data, entry)
        name = data[16 + count*24 + index:base].split(b'\0')[0]
        body = data[base+offset:base+offset+size]
        if name == b'main':
            if body[:4] != b'NSO0' or not body[12] & 2:
                raise ValueError('Expected compressed NSO')
            start, _, length = struct.unpack_from('<III', body, 0x20)
            stored, = struct.unpack_from('<I', body, 0x64)
            raw = lz4.block.decompress(body[start:start+stored], uncompressed_size=length)
            if hashlib.sha256(raw).digest() != body[0xc0:0xe0] or raw.count(bytes(range(64))) != 1:
                raise ValueError('Missing unpaired slot or invalid digest')
            # Keep the data segment and any alignment padding intact.
            delta = (length - stored + 15) // 16 * 16
            body = bytearray(body[:start]+raw+bytes(stored+delta-length)+body[start+stored:])
            body[12] &= ~2
            struct.pack_into('<I', body, 0x64, length)
            struct.pack_into('<I', body, 0x30, struct.unpack_from('<I', body, 0x30)[0]+delta)
        elif name != b'main.npdm':
            raise ValueError('Unexpected PFS entry')
        struct.pack_into('<QQ', result, entry, len(result)-base, len(body))
        result.extend(body)
    return result


if __name__ == '__main__':
    from pairing import personalize
    template = expand(Path(sys.argv[1]).read_bytes())
    personalize(template, bytes([177])*64)
    Path('build/desktop/module.template').write_bytes(template)
