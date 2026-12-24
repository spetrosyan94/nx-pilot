"""DBI maintenance of a paired NX Pilot installation only."""
import json
import os
import tempfile
from pathlib import Path
from pairing import BLOCKED, download_sysmodules, MISSING, SYSMODULES, pair, personalize, validate_package
import stage_module as stage

BASE = stage.BASE
MODULE = BASE + '/exefs.nsp'
META = BASE + '/toolbox.json'
FLAGS = BASE + '/flags'
BOOT = FLAGS + '/boot2.flag'
AUDIO = '/config/nx-pilot-audio.bin'
PREFS = tuple('/config/nx-pilot-'+s+'.flag' for s in ('screen-off','ftp','audio'))
FILES = (BOOT, MODULE, META, stage.OVERLAY, AUDIO, *PREFS)


def metadata(version):
    return json.dumps(dict(name='NX Pilot', tid=stage.TID,
                           requires_reboot=False, version=version)).encode()


def read(card, path):
    card.cache.clear()
    if not card.exists(path):
        return None
    if card.is_dir(path) or card.size(path) > 4*1024*1024:
        raise ValueError('Unexpected entry at '+path)
    data = card.read(path)
    if data is None:
        raise IOError('Failed to read '+path)
    return data


def inspect(card, key, remove):
    old = {p: read(card,p) for p in (FILES if remove else (MODULE,META,stage.OVERLAY))}
    module = old[MODULE]
    if module is not None:
        if not key.is_file():
            raise ValueError('Import the original pair.bin first.')
        secret = key.read_bytes()
        if len(secret)!=64 or not module.startswith(b'PFS0') or module.count(secret)!=1:
            raise ValueError('Module does not match this pairing. No changes made.')
    if old[META] is not None:
        meta = json.loads(old[META])
        if meta.get('tid') != stage.TID or meta.get('name','').split()[:2] != ['NX','Pilot']:
            raise ValueError('Unknown module metadata')
    ovl = old[stage.OVERLAY]
    if ovl is not None and (ovl[16:20]!=b'NRO0' or b'sdmc:/config/nx-pilot-screen-off.flag' not in ovl):
        raise ValueError('Unknown overlay')
    if remove:
        if old[BOOT] not in (None,b'') or any(old[p] not in (None,b'NX Pilot 1\n') for p in PREFS):
            raise ValueError('Unknown flag data')
        if old[AUDIO] is not None and (len(old[AUDIO])!=16 or not old[AUDIO].startswith(b'NPA1')):
            raise ValueError('Unknown audio data')
    return old


def backup(root, old):
    root.mkdir(parents=True,exist_ok=True,mode=0o700)
    folder = Path(tempfile.mkdtemp(dir=root,prefix='switch-'))
    for path, body in old.items():
        if body is None:
            continue
        dest = folder/path.lstrip('/')
        dest.parent.mkdir(parents=True,exist_ok=True)
        with dest.open('xb') as f:
            f.write(body)
            f.flush()
            os.fsync(f.fileno())
        if dest.read_bytes()!=body:
            raise IOError('Backup failed')
    return folder


def delete(card, path, expected):
    if path in (BASE,FLAGS):
        card.cache.clear()
        if not card.is_dir(path) or card.list(path):
            return
    elif path not in FILES or expected is None or read(card,path)!=expected:
        raise ValueError('File changed, stopping: '+path)
    card.op(0x100b,card.lookup(path)[0],0)
    card.cache.clear()
    if card.exists(path):
        raise IOError('Could not remove '+path)


def maintain(card, key, backups, package=None, fetch=False):
    remove = package is None
    if not card.is_dir('/atmosphere/contents'):
        raise ValueError('Missing Atmosphère')
    old = inspect(card,key,remove)
    if remove:
        changes = {p:None for p in FILES if old[p] is not None}
    else:
        template, overlay, version = package
        validate_package(template, overlay, version)
        if card.is_dir(SYSMODULES) or (card.exists('/switch/.overlays') and not card.is_dir('/switch/.overlays')):
            raise ValueError(BLOCKED)
        if not card.exists(SYSMODULES) and not stage.sysmodules_present(card):
            if not fetch:
                raise ValueError(MISSING)
            body = download_sysmodules()
            try:
                stage.add_sysmodules(card, body)
            except Exception as exc:
                raise IOError('Check ovlSysmodules.ovl on the card before retrying. The write could not be verified.') from exc
        wanted = {stage.OVERLAY:overlay, META:metadata(version), MODULE:personalize(template,pair(key))}
        changes = {p:data for p,data in wanted.items() if old[p]!=data}
    saved = backup(backups,old) if any(old[p] is not None for p in changes) else None
    if saved:
        print('Private backup:',saved)
    if not remove and not card.exists(BASE):
        stage.add(card,BASE)
    touched = []
    try:
        for path, data in changes.items():
            if old[path] is not None:
                delete(card,path,old[path])
            touched.append(path)
            if data is not None:
                stage.add(card,path,data)
            if read(card,path) != data:
                raise IOError('Verification failed: '+path)
    except Exception as err:
        if not remove:
            for path in reversed(touched):
                current = read(card,path)
                if current is not None and current == changes[path]:
                    delete(card,path,current)
                if old[path] is not None and read(card,path) is None:
                    stage.add(card,path,old[path])
        raise RuntimeError('Operation interrupted. Check the card and private backup.') from err
    if remove:
        for folder in (FLAGS, BASE):
            delete(card,folder,None)
        if card.exists(BASE):
            print('Unrecognized files left in the module folder.')
        print('NX Pilot removed. Exit DBI and reboot the Switch.')
    else:
        action = 'restart' if old[MODULE] is not None else 'enable'
        print(f'Verified NX Pilot {version}. Exit DBI and {action} NX Pilot in Sysmodules > Dynamic.')
