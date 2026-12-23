"""Switch hardware test runner. Archive DBI reads separately from control."""
import argparse
import ftplib
import collections
import contextlib
import datetime
import hashlib
import json
from pathlib import Path
import re
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
LOGS = ROOT / "build/logs"
GAMES = '/switch/ounce2nx/games'
SYSTEM = ('/atmosphere/crash_reports','/atmosphere/fatal_reports','/atmosphere/fatal_errors','/atmosphere/logs')


def audio_activity(log):
    # Queue depth alone cannot distinguish silence. P6 records source PCM differences.
    queue = re.findall(
        r"^I P5: audio writes (\d+) queued \d+ peak \d+ drained (\d+) rejects (\d+) max_gap_ms (\d+)\r?$",
        log, re.M)
    pcm = re.findall(
        r"^I P6: PCM jumps \d+ max \d+ saturated \d+ restarts \d+ lag1 (\d+) lag2 (\d+)\r?$",
        log, re.M)
    if not queue and not pcm:
        return None
    result = {}
    if queue:
        writes, drained, rejects, gaps = zip(*(map(int, row) for row in queue))
        result.update(queue_reports=len(queue), writes=sum(writes), drained=sum(drained),
                      rejects=sum(rejects), max_gap_ms=max(gaps))
    if pcm:
        varying = [int(a) > 0 or int(b) > 0 for a,b in pcm]
        result.update(pcm_reports=len(pcm), varying_reports=sum(varying),
                      last_pcm_varied=varying[-1])
    return result


def summary(folder, filename="last.log"):
    log = (folder / filename).read_text(errors="replace")
    def last(pattern):
        hits = re.findall(pattern, log, re.M)
        return hits[-1] if hits else None
    failed_pool = last(r"NVN: pool restore at 0x[0-9a-f]+ size (0x[0-9a-f]+) flags (0x[0-9a-f]+): (\d+) retries, rc (0x[1-9a-f][0-9a-f]*) owner=\d+ info=\d+ reserve=(\d+) card=(\d+)")
    slots = last(r"^I SD slots: reserved=(\d+) adjacent=(\d+)\s*$")
    sd_slots = None
    if slots:
        reserved, adjacent = map(int, slots)
        sd_slots = dict(reserved=reserved, adjacent=adjacent,
                        adjacent_pct=round(100 * adjacent / (reserved - 1), 2)
                        if reserved > 1 and adjacent < reserved else None)
    # A successful pool can follow a failed one. Match only adjacent diagnostics.
    failed_restore = last(
        r"^I P21: pool free_KiB (\d+) initial_pages (\d+) restored (\d+)\r?\n"
        r"I P12: pool ms (\d+) restored \3 reserve_admissions (\d+) stop (\d+) rc ([1-9a-fA-F][0-9a-fA-F]*)\r?$")
    stats = {
        "failed_restore": dict(zip(("free_KiB","initial","restored","ms","admitted","stop","rc"), failed_restore)) if failed_restore else None,
        "sd_pieces_pauses_max_read_wait_us": last(r"(\d+) spill pieces, (\d+) pauses; longest read behind write (\d+) us"),
        "sd_slots": sd_slots,
        "pool_ms_restored_admitted_stop_rc": last(r"P12: pool ms (\d+) restored (\d+) reserve_admissions (\d+) stop (\d+) rc (\S+)"),
        "pool_failure": dict(zip(("bytes_hex", "flags", "retries", "rc", "reserve", "card"), failed_pool)) if failed_pool else None,
        "archive": folder.parent.name, "log": filename,
        "crash_pc_far": last(r"^E crash #.*? at (\S+), lr .*?, far (\S+)"),
        "svc_break": last(r"^E game called svcBreak.*? at (\S+?), caller (\S+)"),
        "failed_wait": last(r"P10: map (\d+) KiB rc ([1-9a-fA-F][0-9a-fA-F]*) tries (\d+)/\d+ empty \d+ ms (\d+) undo \S+ stop (\d+) spills \d+ high_KiB (\d+)"),
        "map_failure": last(r"^E game memory: MapPhysicalMemory\(\S+ (\d+) KiB\) at (\S+) failed with (\S+).*?; (\d+) MiB free"),
        "gfx_timeout_ms": last(r"gfx: operation \d+ did not finish in (\d+) ms"),
        "zram_net_saved_MiB": last(r"memory zram: compressed .*?net saved (\d+) MiB"),
        "zram_failed_stores": last(r"memory zram: failed stores (\d+)"),
        "zram_fast_refaults_5s": last(r"memory zram: .*?fast_refaults_5s (\d+)"),
        "least_free_MiB": last(r"least in the run (\d+) MiB"),
        "maps_waited_then_succeeded": last(r"(\d+) maps waited for a reclaim pass and then succeeded"),
        "failed_cpu_maps": len(re.findall(r"^E game memory: MapPhysicalMemory\(", log, re.M)),
        "failed_gpu_maps": len(re.findall(r"^E NVN: memory pool .*mapping .*failed", log, re.M)),
        "placement_full_growth_fast_sparse_queueKiB": last(r"P17: full (\d+) grow_fail (\d+) fast_place (\d+) sparse_pick (\d+) queued_KiB (\d+)"),
        "pool_free_KiB_initial_restored": last(r"P21: pool free_KiB (\d+) initial_pages (\d+) restored (\d+)"),
        "early_raw_rejected_zero_age_cold": last(r"P21: early_raw (\d+) rejected (\d+) zero_wait (\d+) age (\d+) cold (\d+)"),
        "audio_activity": audio_activity(log),
        "fourth_core_setting": last(r"^I settings:\s+fourth_core (off|on|service),"),
        "fourth_core_report": last(r"^I fourth_core (?:on|service): (nothing moves|the graphics service thread(?: and the threads the game pins to its core 3)? (?:runs? on the console's core 3|is pinned to core 3))"),
        "gpu_barrier_l2": last(r"^I .*?\(gpu_barrier_l2 (on|alternate)\)\r?$"),
        "gpu_l2_wait": last(r"^I .*?gpu_l2_wait: (SetReference before L2 cache flushes in lists(?: and at list ends)?)\r?$"),
        "last_cpu_reserve": last(
            r"^I P30: CPU map KiB (\d+) denied (\d+) last_denied ([01]) borrowed ([01])\r?\n"
            r"I P10: map \1 KiB rc ([0-9a-fA-F]+) tries "),
        "sleep_guard_readback": last(r"^I P27: sleep target 1 before (\d+) after (\d+) rc ([0-9a-fA-F]+)\r?$"),
        "sleep_restore_readback": last(r"^I P27: sleep target 0 before (\d+) after (\d+) rc ([0-9a-fA-F]+)\r?$"),
        "sampler_filters": dict(collections.Counter(re.findall(
            r"^I P27: frame \d+ PS [a-f0-9]+ tex \d+ sampler \d+ linear (-?\d+/-?\d+ mip -?\d+) blend ",log,re.M))),
        "assembled_evictions": last(r"^I P26: assembled (\d+) evictions (\d+)\r?$"),
        "scene_last_samples": dict(collections.Counter(re.findall(
            r"^I frame pacing: scene size [^\n]*, last (\d+x\d+)\r?$", log, re.M))),
        "display_samples": dict(collections.Counter(re.findall(
            r"^I P24: display \d+ source (\d+x\d+ output \d+x\d+)\r?$", log, re.M))),
        "gpu_pending_yields": last(r"^I P25: GPU pending yields (\d+)\s*$"),
        "display_source_output": last(r"^I P24: display \d+ source (\d+x\d+) output (\d+x\d+)\s*$"),
        "stop_reason": last(r"^I game stopped: ([^\n(]+?) \(code "),
        "gpu_16m_failures": len(re.findall(r"^E NVN: memory pool \d+: mapping 0x1000000 bytes .*failed: 0x10801", log, re.M)),
        "staging_floor_reuse": last(r"P24: trim_floor (\d+) card_only_reuse (\d+)\b"),
        "state_cooldown_shortened": last(r"P22: state (\d+) cooldown (\d+) shortened (\d+)"),
        "raw_saved_restored": last(r"P18: raw saved (\d+) restored (\d+)"),
        "compute_moved_keys": sorted(set(re.findall(r"P17: CS ([0-9a-f]+) moved [1-9a-f][0-9a-f]* ", log))),
        "logical_peak_MiB": last(r"game memory: \d+ MiB logically mapped by the game .*?peak (\d+) MiB"),
        "scene_translations": len(re.findall(r"^I P16: VS .*? scene GPU ", log, re.M)),
        "mapped_unbacked_MiB": last(r"game memory: (\d+) MiB logically mapped by the game .*?; (\d+) MiB currently without"),
        "floor_MiB_counts": dict(collections.Counter(re.findall(r"P(?:13|15): CPU map KiB \d+ floor (\d+)", log))),
        "spills_returns_errors": last(r"spilled_chunks=(\d+), staged_back=(\d+).*?card_io_errors=(\d+)"),
        "clocks_MHz": last(r"clocks at present CPU (\d+) GPU (\d+) EMC (\d+)"),
        "capture_start": last(r"draw dump: started at present (\d+)"),
        "capture_complete": bool(last(r"draw dump: wrote .*draw-dump.bin")),
        "fragment_counts": [int(v) for v in re.findall(r"P6: draw \d+ valid 1 VS .*? FS (\d+)", log)],
        "last_error": last(r"^E (?:game called svcBreak|crash #|gfx: operation).*"),
    }
    if stats['capture_start'] and int(stats['capture_start']) < 1100:
        stats['capture_warning'] = 'early; menu not confirmed'
    return stats


def valid(name):
    return bool(name) and name not in ('.','..') and Path(name).name==name and '\\' not in name and not name.endswith('.part')


def audio_preference(c):
    flag='/config/nx-pilot-audio.flag'
    marker=b'NX Pilot 1\n'
    return c.size(flag)==len(marker) and c.read(flag)==marker


def display_preference(c):
    flag='/config/nx-pilot-screen-off.flag'
    marker=b'NX Pilot 1\n'
    return c.size(flag)==len(marker) and c.read(flag)==marker


def transfer_preference(c):
    path = '/config/nx-pilot-ftp.flag'
    if not c.exists(path):
        return 'usb'
    if c.size(path)==len(b'NX Pilot 1\n') and c.read(path)==b'NX Pilot 1\n':
        return 'ftp'
    return 'invalid'


def archive(c, game=None, system_only=False):
    root = LOGS / datetime.datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    root.mkdir(parents=True,mode=0o700)
    games = [] if system_only or not c.is_dir(GAMES) else [n for n in c.list(GAMES) if valid(n) and c.is_dir(GAMES+'/'+n+'/logs')]
    if game and game not in games:
        raise ValueError('No such game log directory')
    dirs = list(SYSTEM)+[GAMES+'/'+n+'/logs' for n in games if not game or n==game]
    manifest={}
    def copy(folder,depth):
        if not c.is_dir(folder): return
        for name in c.list(folder):
            if not valid(name): continue
            remote=folder+'/'+name
            if c.is_dir(remote):
                if depth: copy(remote,depth-1)
                continue
            dest=root/remote.lstrip('/')
            dest.parent.mkdir(parents=True,exist_ok=True)
            if dest.exists(): raise ValueError('duplicate file')
            tmp=dest.with_name(name+'.part')
            c.get(remote,str(tmp))
            tmp.rename(dest)
            with dest.open('rb') as f:
                manifest[remote]=hashlib.file_digest(f,'sha256').hexdigest()
    directories={}
    for folder in dirs:
        if not c.is_dir(folder):
            directories[folder]='missing'
            continue
        if system_only:
            (root/folder.lstrip('/')).mkdir(parents=True,exist_ok=True)
        count=len(manifest)
        copy(folder,4)
        directories[folder]='copied' if len(manifest)>count else 'empty'
    if system_only:
        data=dict(files=manifest,directories=directories)
        (root/'summary.json').write_text(json.dumps(data,indent=2),encoding='utf8')
        print(json.dumps(dict(archive=str(root),files=len(manifest),directories=directories)))
        return
    results={}
    for name in games:
        folder=root/GAMES.lstrip('/')/name/'logs'
        for log in ['last.log','prev.log']:
            if (folder/log).is_file():
                stats=summary(folder,log)
                stats['archive']=root.name
                results[name+'/'+log]=stats
    screen_off = display_preference(c)
    data=json.dumps(dict(files=manifest,results=results,screen_off=screen_off,audio_analysis=audio_preference(c),transfer=transfer_preference(c)),indent=2)
    (root/'summary.json').write_text(data)
    print(root,len(manifest),'files')
    print(json.dumps(results,indent=2))


def transfer(args):
    from o2n_dbi import DbiCard
    import o2n_card
    class Session(DbiCard):
        def op(self, code, *p, **kw):
            try:
                return super().op(code, *p, **kw)
            except o2n_card.CardError as e:
                if code != 0x1002 or '201e' not in str(e).lower():
                    raise
                super().op(0x1003)
                self.tx = -1
                return super().op(0x1002, 1)
    end = time.monotonic() + args.wait
    while True:
        try:
            if args.ftp_port is not None:
                from pilot_ftp import FtpLogs
                card = FtpLogs(args.ftp_port)
            else:
                card = Session()
            break
        except (o2n_card.CardError, ConnectionRefusedError):
            if time.monotonic() >= end:
                raise
            time.sleep(2)
    with contextlib.closing(card) as c:
        if args.ftp_port is not None and args.action!='status' and transfer_preference(c)!='ftp':
            raise ValueError('Select FTP in the NX Pilot overlay before reading logs')
        if args.action=='pull':
            archive(c,args.game,args.system_only)
        elif args.action=='games':
            print(*[n for n in c.list(GAMES) if valid(n) and c.is_dir(GAMES+'/'+n)],sep='\n')
        else:
            print('File transfer:',transfer_preference(c))
            print('Screen off in tests:',display_preference(c))
            print('Audio analysis:',audio_preference(c))
            print('DBI SD connected, NX Pilot present:',c.exists('/atmosphere/contents/4300000053544553/exefs.nsp'))


def main():
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest='action', required=True)
    for name in ('status','games','pull'):
        p = sub.add_parser(name)
        p.add_argument('--wait', type=int, default=0)
        selection = p.add_mutually_exclusive_group()
        selection.add_argument('--game')
        if name == 'pull':
            selection.add_argument('--system-only',action='store_true')
        p.add_argument('--ftp-port',type=int)
    sub.add_parser('compare').add_argument('runs', nargs='+',type=Path)
    args = parser.parse_args()
    if args.action == 'compare':
        for path in args.runs:
            print(path,json.dumps(summary(path.parent,path.name), indent=2))
    else:
        from o2n_card import CardError
        try:
            transfer(args)
        except (CardError, ValueError, RuntimeError, ftplib.Error, OSError, EOFError) as exc:
            parser.exit(1, str(exc)+'\n')


if __name__ == '__main__':
    main()
