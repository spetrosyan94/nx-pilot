"""Create only the two files for the optional NX Pilot overlay entry via DBI."""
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
META = json.dumps(dict(name='NX Pilot', tid=TID, requires_reboot=False)).encode()


def add(c, path, data=None):
    if path not in (BASE, BASE+'/exefs.nsp', BASE+'/toolbox.json') or c.exists(path):
        raise ValueError('destination must be new and dedicated to NX Pilot')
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


def stage(c):
    data=BIN.read_bytes()
    if not data.startswith(b'PFS0') or not c.is_dir('/atmosphere/contents') or not c.exists('/switch/.overlays/ovlSysmodules.ovl'):
        raise RuntimeError('missing module, Atmosphere or overlay')
    if not c.exists(BASE):
        add(c, BASE)
    # The previous binary has the same authenticated protocol and module ID.
    old = BIN.with_name('switch-test.nsp')
    if old.exists() and c.exists(BASE+'/exefs.nsp') and c.read(BASE+'/exefs.nsp') == old.read_bytes():
        data = old.read_bytes()
        path = BASE+'/toolbox.json'
        original = c.read(path) if c.exists(path) else None
        if original == json.dumps(dict(name='Switch Test', tid=TID, requires_reboot=False)).encode():
            (BIN.parent/'previous-toolbox.json').write_bytes(original)
            c.op(0x100b,c.lookup(path)[0],0)
            c.cache.clear()
            try:
                add(c,path,META)
            except Exception:
                c.cache.clear()
                if not c.exists(path):
                    add(c,path,original)
                raise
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
        stage(c)
