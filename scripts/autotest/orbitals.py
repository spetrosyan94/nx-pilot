"""One bounded Orbitals test. On timeout hand control back to the agent for verified HOME recovery."""
from contextlib import ExitStack
import argparse
import json
from pathlib import Path
import subprocess
import time
import sys

import control as c
import socket

GAME = 0x010056b12a2c6000
LOG = '/switch/ounce2nx/games/orbitals/logs/last.log'


def plan(name,usb=True):
    profile = json.loads((Path(getattr(sys,'_MEIPASS','.'))/'profiles'/(name+'.json')).read_text())
    if int(profile['game'],16)!=GAME:
        raise ValueError('wrong target for Orbitals')
    if usb:
        c.prepare(profile['steps'],GAME)
    return profile['steps']


def transfer_steps(launch,back):
    # DBI 921 opens a submenu with installation selected. Never accept it.
    ftp = next(i for i,x in enumerate(back) if x['match'].endswith('/dbi-ftp-selected.jpg'))
    active = dict(launch[0],box=[42,3,118,7],tolerance=2,match='build/autotest/refs/ftp-active.jpg')
    selected = dict(back[ftp],click='HOME')
    start = [active,selected,*launch[2:]]
    menu = [dict(back[ftp],match=f'build/autotest/refs/ftp-{name}.jpg',
                 box=[56,39,106,51],click=key,delay=1,tolerance=3)
            for name,key in [('install-sd','DOWN'),('install-nand','DOWN'),('browse','A')]]
    end = [*back[:ftp],dict(back[ftp],click='A',delay=1),*menu,dict(active,click=None)]
    end[-1].pop('click')
    return start,end


def open_ftp(call,folder,steps,allow_active=True):
    """Only enter from a known screen. Never learn a reference from an unknown prompt."""
    route = steps[:-1]
    if not allow_active:
        # First use may open the submenu, but cannot select an uncalibrated action.
        start = next(i+1 for i,x in enumerate(route) if x['match'].endswith('/dbi-ftp-selected.jpg'))
        if any(not Path(x['match']).is_file() for x in route[start:]):
            route = route[:start]
            print('Missing FTP submenu references. Inspect the selection before further input.',flush=True)
    candidates = [0] + [i for i,x in enumerate(route) if x['match'].endswith(
        ('/dbi-first.jpg','/dbi-ftp-selected.jpg'))]
    if allow_active:
        candidates.append(len(route))
    ready = c.prepare(steps if allow_active else route,GAME)
    title,data = call(1)
    shot = c.decode(data)
    matches = []
    for i in candidates:
        step,expected,ref,box = ready[i]
        if expected == title and c.distance(shot.crop(box),ref) <= step['tolerance']:
            matches.append(i)
    if len(matches)!=1:
        raise RuntimeError('Need calibrated HOME, first DBI item or FTP selection. Inspect screen.')
    index = matches[0]
    if index < len(route):
        c.run(call,route[index:],folder/'open-ftp',GAME)
    if allow_active:
        c.run(call,[steps[-1]],folder/'verify-ftp',GAME)
    else:
        title,data = call(1)
        c.decode(data)
        path = folder/'check-ftp.jpg'
        path.write_bytes(data)
        print('Review DBI screen and port before calibration:',path,flush=True)
        if title != ready[-1][1]:
            raise RuntimeError('Application changed during FTP setup')


def stop_ftp(call,folder,back,name='stop-ftp'):
    idle = dict(next(step for step in back if step["match"].endswith("/dbi-ftp-selected.jpg")))
    idle.pop('click')
    c.run(call,[dict(back[-1],click='B'),idle],folder/name,GAME)


def check_transfer(before,port):
    expected = 'ftp' if port else 'usb'
    if before.get('transfer','usb') != expected:
        raise RuntimeError('Check Transfer in NX Pilot and the selected DBI mode')


def monitor(call,folder,seconds=600):
    folder.mkdir()
    start = time.monotonic()
    previous = None
    black_since = None
    until = start+seconds
    while True:
        title,data = call(1)
        frame = c.decode(data)
        (folder/f'{time.time_ns()}-{title:016x}.jpg').write_bytes(data)
        record = dict(elapsed=round(time.monotonic()-start,2),title=f'{title:016x}')
        if title == GAME:
            if frame.getbbox() is None:
                if black_since is None:
                    black_since = record['elapsed']
                record['black_seconds'] = round(record['elapsed'] - black_since, 2)
            else:
                black_since = None
            if data != previous:
                unchanged_since = record['elapsed']
            record['unchanged_seconds'] = round(record['elapsed'] - unchanged_since, 2)
            previous = data
        with (folder/'samples.jsonl').open('a') as stream:
            print(json.dumps(record),file=stream)
        if title==0:
            return
        if title!=GAME:
            raise RuntimeError(f'unexpected application {title:016x}')
        if time.monotonic()>=until:
            raise TimeoutError('game still running; inspect frames before continuing')
        time.sleep(2)


def pull(ftp_port=None):
    owner = '' if ftp_port or sys.platform != 'darwin' else subprocess.check_output(['ioreg','-r','-n','DBI MTP','-l','-w0'],text=True)
    if any('UsbExclusiveOwner' in line and 'Android File Tra' in line for line in owner.splitlines()):
        subprocess.run(['osascript','-e','tell application "Android File Transfer" to quit'],check=True)
        time.sleep(1)
    transport = ['--ftp-port',str(ftp_port)] if ftp_port else []
    proc = subprocess.run([sys.executable if getattr(sys,'frozen',False) else './nx-pilot','pull','--game','orbitals','--wait','20',*transport],
                          encoding="utf-8",stdout=subprocess.PIPE,check=True)
    root = Path(proc.stdout.splitlines()[0].rsplit(' ',2)[0])
    data = json.loads((root/'summary.json').read_text())
    print('Archive',root,flush=True)
    return root,data


def collect(call,folder,back,before,ftp_port=None):
    c.run(call,back,folder/'return',GAME)
    if ftp_port:
        try:
            root,after = pull(ftp_port)
        finally:
            # Never press B against a changed screen.
            stop_ftp(call,folder,back)
    else:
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
    # A system report is evidence to inspect, not a game crash verdict.
    outcome['changed_system_reports'] = sorted(
        name for name,digest in after['files'].items()
        if name.startswith(('/atmosphere/crash_reports/','/atmosphere/fatal_reports/'))
        and name.endswith('.log') and before['files'].get(name) != digest)
    previous = before['results']['orbitals/last.log']
    fields = ('least_free_MiB','zram_net_saved_MiB','zram_failed_stores','zram_fast_refaults_5s',
              'placement_full_growth_fast_sparse_queueKiB','raw_saved_restored','compute_moved_keys',
              'pool_free_KiB_initial_restored','early_raw_rejected_zero_age_cold','state_cooldown_shortened',
              'logical_peak_MiB','scene_translations','fragment_counts',
              'maps_waited_then_succeeded','failed_cpu_maps','failed_gpu_maps','spills_returns_errors',
              'audio_activity','fourth_core_setting','fourth_core_report','gpu_barrier_l2','gpu_l2_wait','last_cpu_reserve',
              'sleep_guard_readback','sleep_restore_readback','sampler_filters',
              'assembled_evictions','scene_last_samples','display_samples',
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
            rows = [json.loads(line) for line in records]
            outcome.update(samples=len(rows),elapsed_seconds=rows[-1]['elapsed'],
                           longest_black_seconds=max(
                               (row['black_seconds'] for row in rows if 'black_seconds' in row),
                               default=None),
                           longest_unchanged_seconds=max(
                               (row['unchanged_seconds'] for row in rows if 'unchanged_seconds' in row),
                               default=None))
    (folder/'result.json').write_text(json.dumps(outcome,indent=2))
    print(outcome)
    if not outcome['previous_matches']:
        raise RuntimeError('prev.log does not match baseline; archive requires inspection')
    return 2 if outcome['crash'] or outcome['svc_break'] else 3


def main():
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--ftp-port',type=int)
    mode.add_argument('--open-ftp',action='store_true')
    mode.add_argument('--close-ftp',action='store_true')
    parser.add_argument('--watch-seconds',type=int,default=900)
    args = parser.parse_args()
    if not 1 <= args.watch_seconds <= 3600:
        parser.error('watch time must be between 1 and 3600 seconds')
    port = args.ftp_port
    if port is not None and not 1 <= port <= 65535:
        parser.error('invalid FTP port')
    usb = not (port or args.open_ftp or args.close_ftp)
    launch,back = plan('orbitals',usb),plan('return-dbi',usb)
    if not usb:
        launch,back = transfer_steps(launch,back)
        if port:
            c.prepare(launch,GAME)
            c.prepare(back,GAME)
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
    try:
        if args.open_ftp:
            open_ftp(call,folder,back,allow_active=False)
            return 0
        if args.close_ftp:
            stop_ftp(call,folder,back)
            return 0
        if port:
            open_ftp(call,folder,back)
        with ExitStack() as stack:
            try:
                screen_off = c.read_screen_setting(port)
                print('Screen off requested:',screen_off,flush=True)
                control = stack.enter_context(c.maintained_display(call,screen_off))
                baseline,before = pull(port)
                (folder/'baseline.txt').write_text(str(baseline))
                check_transfer(before,port)
                if LOG not in before['files']:
                    raise RuntimeError('no baseline')
            finally:
                if port:
                    stop_ftp(call,folder,back,'baseline-stop')
            if port:
                launch = launch[1:]
            sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
            from pilot_audio import recording
            with recording(ip,folder,before.get('audio_analysis',False)):
                c.run(control,launch,folder/'launch',GAME)
                monitor(control,folder/'watch',seconds=args.watch_seconds)
            return collect(control,folder,back,before,port)
    finally:
        try:
            call(3)
        except Exception as exc:
            print('detach failed',exc,file=sys.stderr)


if __name__=='__main__':
    sys.exit(main())
