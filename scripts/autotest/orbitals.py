"""One bounded Orbitals test. Never confirm a system error or force-close a running game."""
import json
from pathlib import Path
import subprocess
import time
import sys

import control as c
import socket

GAME = 0x010056b12a2c6000
LOG = '/switch/ounce2nx/games/orbitals/logs/last.log'


def plan(name):
    profile = json.loads(Path('profiles',name+'.json').read_text())
    if int(profile['game'],16)!=GAME:
        raise ValueError('wrong target for Orbitals')
    c.prepare(profile['steps'],GAME)
    return profile['steps']


def monitor(call,folder,seconds=300):
    folder.mkdir()
    until = time.monotonic()+seconds
    while True:
        title,data = call(1)
        c.decode(data)
        (folder/f'{time.time_ns()}-{title:016x}.jpg').write_bytes(data)
        if title==0:
            return
        if title!=GAME:
            raise RuntimeError(f'unexpected application {title:016x}')
        if time.monotonic()>=until:
            raise TimeoutError('game still running; inspect frames before continuing')
        time.sleep(2)


def pull():
    proc = subprocess.run(['./nx-pilot','pull','--game','orbitals','--wait','20'],
                          text=True,stdout=subprocess.PIPE,check=True)
    root = Path(proc.stdout.splitlines()[0].rsplit(' ',2)[0])
    data = json.loads((root/'summary.json').read_text())
    print('Archive',root,flush=True)
    return root,data


def collect(call,folder,back,before):
    c.run(call,back,folder/'return',GAME)
    owner = subprocess.check_output(['ioreg','-r','-n','DBI MTP','-l','-w0'],text=True)
    if any('UsbExclusiveOwner' in line and 'Android File Tra' in line for line in owner.splitlines()):
        subprocess.run(['osascript','-e','tell application "Android File Transfer" to quit'],check=True)
        time.sleep(1)
    root,after = pull()
    if after['files'][LOG]==before['files'][LOG]:
        raise RuntimeError('unchanged last.log, cannot attribute result')
    stats = after['results']['orbitals/last.log']
    dump = LOG.replace('last.log','draw-dump.bin')
    outcome = dict(archive=str(root),crash=stats['crash_pc_far'],
                   previous_matches=after['files'].get(LOG.replace('last.log','prev.log'))==before['files'][LOG],
                   new_dump=bool(stats['capture_complete'] and after['files'].get(dump)
                                 and after['files'][dump]!=before['files'].get(dump)))
    (folder/'result.json').write_text(json.dumps(outcome,indent=2))
    print(outcome)
    return 2 if outcome['crash'] else 3


def main():
    launch,back = plan('orbitals'),plan('return-dbi')
    key = (c.BASE/'pair.bin').read_bytes()
    ip = str(c.discover(key))
    def call(*cmd):
        with socket.create_connection((ip,6215),timeout=6) as sock:
            return c.exchange(sock,key,*cmd)
    folder = c.BASE/'cycles'/str(time.time_ns())
    folder.mkdir(parents=True)
    print(folder,flush=True)
    baseline,before = pull()
    (folder/'baseline.txt').write_text(str(baseline))
    if LOG not in before['files']:
        raise RuntimeError('no baseline')
    try:
        c.run(call,launch,folder/'launch',GAME)
        monitor(call,folder/'watch')
        return collect(call,folder,back,before)
    finally:
        try:
            call(3)
        except Exception as exc:
            print('detach failed',exc,file=sys.stderr)


if __name__=='__main__':
    if len(sys.argv)!=1:
        raise SystemExit('usage: ./nx-pilot orbitals')
    sys.exit(main())
