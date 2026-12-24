"""Create NX Pilot files and optional ovlSysmodules via DBI."""
from contextlib import closing
from io import BytesIO
import json
from pathlib import Path
import struct
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from o2n_dbi import DbiCard, string

TID = '4300000053544553'
BASE = '/atmosphere/contents/' + TID
BIN = Path(__file__).resolve().parents[2]/'build/autotest/bridge/nx-pilot.nsp'
OVERLAY = '/switch/.overlays/nx-pilot.ovl'
DISPLAY_BIN = BIN.parents[2]/'display/nx-pilot/nx-pilot.ovl'
META = json.dumps(dict(name='NX Pilot', tid=TID, requires_reboot=False)).encode()


def add(c, path, data=None):
    if path not in (BASE, BASE+'/exefs.nsp', BASE+'/toolbox.json', OVERLAY, '/config/nx-pilot-audio.bin') or c.exists(path):
        raise ValueError('destination must be new and dedicated to NX Pilot')
    _create(c, path, data)


def sysmodules_present(c):
    # DBI lookup uses exact names even on a case-insensitive card.
    folder = '/switch/.overlays'
    if not c.is_dir(folder):
        if any(name.casefold() == '.overlays' for name in c.list('/switch')):
            raise ValueError('Unsafe overlay path')
        return False
    for name in c.list(folder):
        if name.casefold() == 'ovlsysmodules.ovl':
            if c.is_dir(folder+'/'+name):
                raise ValueError('Unsafe overlay path')
            return True
    return False


def add_sysmodules(c, data):
    folder = '/switch/.overlays'
    path = folder + '/ovlSysmodules.ovl'
    c.cache.clear()
    if not c.exists(folder):
        if sysmodules_present(c):
            raise ValueError('Unsafe overlay path')
        _create(c, folder, None)
    if not c.is_dir(folder) or c.exists(path) or sysmodules_present(c):
        raise ValueError('Unsafe overlay path')
    _create(c, path, data)


def _create(c, path, data):
    parent_path, name = path.rsplit('/',1)
    parent = c.lookup(parent_path)[0]
    folder = data is None
    size = 0 if folder else len(data)
    info = (struct.pack('<IHHI',c.sd,0x3001 if folder else 0x3000,0,size) + bytes(26)
            + struct.pack('<IHII',parent,int(folder),0,0) + string(name) + bytes(3))
    c.op(0x100c,c.sd,parent,data=info)
    if not folder:
        c.op(0x100d,source=BytesIO(data),size=size,progress=lambda n: None)
    c.cache.clear()
    if not (c.is_dir(path) if folder else c.read(path)==data):
        raise RuntimeError('readback failed: ' + path)


def stage_display(c, data=None):
    if data is None:
        data = DISPLAY_BIN.read_bytes()
    if data[16:20] != b'NRO0' or not c.is_dir('/switch/.overlays'):
        raise RuntimeError('missing Tesla overlay directory or invalid overlay')
    if not c.exists(OVERLAY):
        add(c, OVERLAY, data)
    if c.read(OVERLAY) != data:
        raise RuntimeError('refusing to replace existing overlay')
    print('Verified NX Pilot overlay',len(data))


def stage(c, data=None):
    if data is None:
        data=BIN.read_bytes()
    if not data.startswith(b'PFS0') or not c.is_dir('/atmosphere/contents') or not c.exists('/switch/.overlays/ovlSysmodules.ovl'):
        raise RuntimeError('missing module, Atmosphere or overlay')
    if not c.exists(BASE):
        add(c, BASE)
    for name,body in [('exefs.nsp',data),('toolbox.json',META)]:
        path=BASE+'/'+name
        if not c.exists(path):
            add(c,path,body)
        if c.read(path)!=body:
            raise RuntimeError('refusing to replace existing module')
        print('Verified',name,len(body))
    print('Autostart:',c.exists(BASE+'/flags/boot2.flag'))


if __name__=='__main__':
    with closing(DbiCard()) as c:
        (stage_display if sys.argv[1:]==["--display"] else stage)(c)
