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


def monitor(call,folder,seconds=600):
    folder.mkdir()
    start = time.monotonic()
    until = start+seconds
    while True:
        title,data = call(1)
        c.decode(data)
        (folder/f'{time.time_ns()}-{title:016x}.jpg').write_bytes(data)
        record = dict(elapsed=round(time.monotonic()-start,2),title=f'{title:016x}')
        with (folder/'samples.jsonl').open('a') as stream:
            print(json.dumps(record),file=stream)
        if title==0:
            return
        if title!=GAME:
            raise RuntimeError(f'unexpected application {title:016x}')
        if time.monotonic()>=until:
            raise TimeoutError('game still running; inspect frames before continuing')
        time.sleep(2)


def pull():
    owner = subprocess.check_output(['ioreg','-r','-n','DBI MTP','-l','-w0'],text=True)
    if any('UsbExclusiveOwner' in line and 'Android File Tra' in line for line in owner.splitlines()):
        subprocess.run(['osascript','-e','tell application "Android File Transfer" to quit'],check=True)
        time.sleep(1)
    proc = subprocess.run(['./nx-pilot','pull','--game','orbitals','--wait','20'],
                          text=True,stdout=subprocess.PIPE,check=True)
    root = Path(proc.stdout.splitlines()[0].rsplit(' ',2)[0])
    data = json.loads((root/'summary.json').read_text())
    print('Archive',root,flush=True)
    return root,data


def collect(call,folder,back,before):
    c.run(call,back,folder/'return',GAME)
    root,after = pull()
    return report(folder,root,before,after)


def report(folder,root,before,after):
    if after['files'][LOG]==before['files'][LOG]:
        raise RuntimeError('unchanged last.log, cannot attribute result')
    stats = after['results']['orbitals/last.log']
    dump = LOG.replace('last.log','draw-dump.bin')
    outcome = dict(archive=str(root),crash=stats['crash_pc_far'],svc_break=stats['svc_break'],
                   map_failure=stats['map_failure'], pool_failure=stats.get('pool_failure'),
                   previous_matches=after['files'].get(LOG.replace('last.log','prev.log'))==before['files'][LOG],
                   new_dump=bool(stats['capture_complete'] and after['files'].get(dump)
                                 and after['files'][dump]!=before['files'].get(dump)))
    previous = before['results']['orbitals/last.log']
    fields = ('least_free_MiB','zram_net_saved_MiB','zram_failed_stores','zram_fast_refaults_5s',
              'placement_full_growth_fast_sparse_queueKiB','raw_saved_restored','compute_moved_keys',
              'pool_free_KiB_initial_restored','early_raw_rejected_zero_age_cold','state_cooldown_shortened',
              'logical_peak_MiB','scene_translations','fragment_counts',
              'maps_waited_then_succeeded','failed_cpu_maps','failed_gpu_maps','spills_returns_errors',
              'sd_slots','staging_floor_reuse','gpu_pending_yields','display_source_output',
              'stop_reason','gpu_16m_failures','pool_ms_restored_admitted_stop_rc','failed_restore','sd_pieces_pauses_max_read_wait_us',
              'pool_failure','map_failure','failed_wait','crash_pc_far','svc_break','clocks_MHz','capture_complete')
    outcome['comparison'] = {name:[previous.get(name),stats.get(name)] for name in fields}
    outcome['baseline_sha256'] = before['files'][LOG]
    outcome['last_sha256'] = after['files'][LOG]
    samples = folder/'watch'/'samples.jsonl'
    if samples.exists():
        records = samples.read_text().splitlines()
        if records:
            outcome.update(samples=len(records),elapsed_seconds=json.loads(records[-1])['elapsed'])
    (folder/'result.json').write_text(json.dumps(outcome,indent=2))
    print(outcome)
    if not outcome['previous_matches']:
        raise RuntimeError('prev.log does not match baseline; archive requires inspection')
    return 2 if outcome['crash'] or outcome['svc_break'] else 3


def main():
    launch,back = plan('orbitals'),plan('return-dbi')
    key = (c.BASE/'pair.bin').read_bytes()
    ip = str(c.discover(key))
    def call(*cmd):
        # A timeout after sending a button does not tell us whether it was applied.
        for attempt in range(3):
            try:
                with socket.create_connection((ip,6215),timeout=6) as sock:
                    return c.exchange(sock,key,*cmd)
            except (OSError,EOFError):
                if cmd[0] not in (0,1) or attempt==2:
                    raise
                time.sleep(1)
    folder = c.BASE/'cycles'/str(time.time_ns())
    folder.mkdir(parents=True)
    print(folder,flush=True)
    baseline,before = pull()
    (folder/'baseline.txt').write_text(str(baseline))
    if LOG not in before['files']:
        raise RuntimeError('no baseline')
    try:
        screen_off = before.get('screen_off',False)
        print('Screen off requested:',screen_off,flush=True)
        with c.screen_session(call,screen_off) as control:
            c.run(control,launch,folder/'launch',GAME)
            monitor(control,folder/'watch')
            return collect(control,folder,back,before)
    finally:
        try:
            call(3)
        except Exception as exc:
            print('detach failed',exc,file=sys.stderr)


if __name__=='__main__':
    if len(sys.argv)!=1:
        raise SystemExit('usage: ./nx-pilot orbitals')
    sys.exit(main())
