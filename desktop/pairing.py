import hashlib
import os
import struct

SLOT = bytes(range(64))


def personalize(template, key):
    if len(key) != 64 or key == SLOT or template.count(SLOT) != 1:
        raise ValueError('Invalid pairing data or template')
    nso = template.index(b'NSO0')
    start, _, size = struct.unpack_from('<III', template, nso+0x20)
    start += nso
    raw = template[start:start+size]
    digest = nso+0xc0
    if SLOT not in raw or hashlib.sha256(raw).digest() != template[digest:digest+32]:
        raise ValueError('Invalid module template')
    result = bytearray(template)
    segment = raw.replace(SLOT, key)
    result[start:start+size] = segment
    result[digest:digest+32] = hashlib.sha256(segment).digest()
    return bytes(result)


def pair(path):
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    try:
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, 'O_BINARY', 0), 0o600)
    except FileExistsError:
        return path.read_bytes()
    with os.fdopen(fd, 'wb') as file:
        key = os.urandom(64)
        file.write(key)
        file.flush()
        os.fsync(file.fileno())
    return key


def install_sd(root, tid, metadata, template, key_path):
    """Fresh installation only. Never replace a module or follow a card symlink."""
    contents = root/'atmosphere/contents'
    overlay = root/'switch/.overlays/ovlSysmodules.ovl'
    if not contents.is_dir() or not overlay.is_file() or contents.resolve() != root.resolve()/'atmosphere/contents':
        raise ValueError('Choose the microSD root with Atmosphère and ovlSysmodules.')
    target = contents/tid
    if target.exists() or target.is_symlink():
        raise FileExistsError('Existing module directory. Import its pair.bin instead.')
    data = personalize(template, pair(key_path))
    target.mkdir()
    for name, body in [('exefs.nsp',data), ('toolbox.json',metadata)]:
        dest = target/name
        with dest.open('xb') as output:
            output.write(body)
            output.flush()
            os.fsync(output.fileno())
        if dest.read_bytes() != body:
            raise IOError('Readback failed: '+name)
