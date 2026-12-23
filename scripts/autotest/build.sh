#!/bin/bash
set -eu
cd "$(dirname "$0")/../.."
umask 077
dir=build/autotest
mkdir -p "$dir/bridge/source"
if [ ! -d "$dir/upstream" ]; then
    git clone --depth 1 --branch v2.5 https://github.com/olliz0r/sys-botbase.git "$dir/upstream"
fi
test "$(git -C "$dir/upstream" rev-parse HEAD)" = 45b6a6419624ed1a1f34aabc9f37336d5f130e61
cp scripts/autotest/{idle,capture}.h "$dir/bridge/source/"
cp scripts/autotest/bridge.c "$dir/bridge/source/main.c"
cd "$dir"
python3 - <<'PY'
import json,os,pathlib
P=pathlib.Path
if not P('pair.bin').exists():
    with P('pair.bin').open('xb') as f: f.write(os.urandom(64))
secret=P('pair.bin').read_bytes()
assert len(secret)==64
P('bridge/source/pair.h').write_text('static const unsigned char pair[64]={'+','.join(map(str,secret))+'};\n')
version=P('../../VERSION').read_text().strip()
P('bridge/source/version.h').write_text('#define PILOT_VERSION '+json.dumps(version)+'\n')
src=P('upstream/sys-botbase')
P('bridge/Makefile').write_text((src/'Makefile').read_text().replace('sys-botbase','nx-pilot').replace('-lm -lnx','-lmbedcrypto -lm -lnx'))
cfg=json.loads((src/'sys-botbase.json').read_text())
cfg['name']='nx-pilot'
for k in ['program_id','program_id_range_min','program_id_range_max']:
    cfg[k]='0x4300000053544553'
cfg['service_access']=['bsd:u','sfdnsres','set:sys','pm:dmnt','pm:info','hid:dbg','caps:sc','csrng','bsd:s','psm','lbl','hid','fsp-srv','spsm']
cfg['service_host']=[]
cfg['filesystem_access']['permissions']='0x200000'
for obj in cfg['kernel_capabilities']:
    if obj['type']=='syscalls':
        obj['value']={k:v for k,v in obj['value'].items() if int(v,16)<0x40 or k in ('svcGetInfo','svcGetSystemInfo')}
    if obj['type']=='debug_flags':
        obj['value']={k:False for k in obj['value']}
P('bridge/nx-pilot.json').write_text(json.dumps(cfg,indent=2))
PY
docker run --rm --user "$(id -u):$(id -g)" -v "$PWD/bridge:/work" -w /work devkitpro/devkita64@sha256:1fc388c3a0d34bd2045a6dadcb1020e069d5f876a187fd705de14b4440c00282 bash -ec 'make -B'
chmod 600 bridge/nx-pilot.nsp bridge/source/pair.h
