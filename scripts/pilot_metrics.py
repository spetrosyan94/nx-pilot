"""Read-only console counters and offline reports. No controller commands."""
import argparse
from contextlib import nullcontext
import csv
import hashlib
import json
import math
from pathlib import Path
import re
import socket
import struct
import time
import uuid

import sys
if __name__ == '__main__':
    sys.path.insert(0, str(Path(__file__).resolve().parent/'autotest'))
import control
import pilot_logs

CLOCK = 19_200_000
UNKNOWN = 2**64 - 1
POOLS = ('application', 'applet', 'system', 'system_unsafe')


def snapshot(title, data, previous=None):
    pid, tick, core, idle, *sizes = struct.unpack('<12Q', data)
    if core > 3 or bool(title) != bool(pid):
        raise ValueError('Invalid application or CPU identifier')
    row = dict(title=f'{title:016x}', pid=pid, tick=tick, core=core,
               idle_ticks=None if idle == UNKNOWN else idle, cpu_pct=None)
    if previous:
        if any(row[k] != previous[k] for k in ('title', 'pid', 'core')):
            raise ValueError('Application, process or CPU changed. Start a new run.')
        elapsed = tick - previous['tick']
        if elapsed <= 0:
            raise ValueError('Console clock reset')
        if previous['idle_ticks'] is not None and idle != UNKNOWN:
            free = idle - previous['idle_ticks']
            if 0 <= free <= elapsed:
                row['cpu_pct'] = round(100 * (elapsed - free) / elapsed, 3)
    row['memory_bytes'] = {}
    for name, total, used in zip(POOLS, sizes[::2], sizes[1::2]):
        row['memory_bytes'][name] = (dict(total=total, used=used, free=total-used)
                                     if used <= total < UNKNOWN else None)
    return row


def samples(duration):
    key = (control.BASE/'pair.bin').read_bytes()
    ip = str(control.discover(key))

    def request(*cmd):
        with socket.create_connection((ip, 6215), timeout=5) as sock:
            return control.exchange(sock, key, *cmd)

    info = control.module_info(*request(4, 1))
    if tuple(map(int, (info['module_version'] or '0').split('.'))) < (0, 9, 0):
        raise ValueError('Live metrics require Switch module 0.9.0 or later')
    run = uuid.uuid4().hex
    previous = None
    start = time.monotonic()
    for index in range(duration+1):
        delay = start + index - time.monotonic()
        if delay > 0:
            time.sleep(delay)
        elif delay < -0.5:
            raise RuntimeError('Sampling delayed. Recording incomplete.')
        sent = time.time_ns()
        row = snapshot(*request(9, 1), previous)
        if row['title'] != info['title']:
            raise ValueError('Application changed during setup')
        row.update(run_id=run, sequence=index, sent_ns=sent, received_ns=time.time_ns(),
                   module=info['module_version'], firmware=info['firmware'])
        yield row
        previous = row


def stats(values):
    if not values:
        return None
    return dict(count=len(values), min=min(values), max=max(values),
                mean=round(sum(values)/len(values), 4))


def summarize(rows):
    first, last = rows[0], rows[-1]
    return dict(run_id=first['run_id'], title=first['title'], pid=first['pid'],
                samples=len(rows), seconds=round((last['tick']-first['tick'])/CLOCK, 3),
                core=first['core'], cpu_pct=stats([r['cpu_pct'] for r in rows if r['cpu_pct'] is not None]),
                free_bytes={p:stats([r['memory_bytes'][p]['free'] for r in rows
                                     if r['memory_bytes'][p] is not None]) for p in POOLS})


def frames(path):
    intervals = []
    previous = None
    with path.open(encoding='utf-8-sig', newline='') as stream:
        for row in csv.DictReader(stream):
            number, ns = int(row['frame']), int(row['timestamp_ns'])
            if previous is not None:
                if number != previous[0]+1 or ns <= previous[1]:
                    raise ValueError('Missing frame or non-increasing timestamp')
                intervals.append((ns-previous[1])/1e6)
            previous = number, ns
    n = len(intervals)
    if not n:
        raise ValueError('Need at least two frames')
    intervals.sort()

    def low(divisor):
        if n < 10*divisor:
            return None
        tail = intervals[-math.ceil(n/divisor):]
        return round(1000*len(tail)/sum(tail), 3)

    return dict(intervals=n, fps=round(1000*n/sum(intervals), 3),
                frame_ms={f'p{q}':intervals[math.ceil(n*q/100)-1] for q in (50, 95, 99)},
                low_1_fps=low(100), low_01_fps=low(1000))


def clocks(path):
    with path.open(encoding='utf-8-sig', newline='') as stream:
        reader = csv.DictReader(stream)
        fields = reader.fieldnames or []
        columns = [k for k in fields if k.endswith(('_hz', '_milliC', '_mw'))]
        if not columns or not {'timestamp','profile','app_tid'} <= set(fields) or len(set(fields)) != len(fields):
            raise ValueError('Expected a sys-clk context.csv header')
        values = {k:[] for k in columns}
        start = end = identity = None
        for row in reader:
            stamp = int(row['timestamp'])
            current = row['app_tid'].lower(), row['profile']
            if not re.fullmatch('[0-9a-f]{16}', current[0]) or not current[1]:
                raise ValueError('Invalid sys-clk title or profile')
            if identity is None:
                identity, start = current, stamp
            elif identity != current or stamp <= end:
                raise ValueError('Select one title and profile with increasing timestamps')
            end = stamp
            for k in columns:
                if row[k] != '':
                    values[k].append(int(row[k]))
    if not identity:
        raise ValueError('No sys-clk samples')
    return dict(title=identity[0], profile=identity[1], start_ms=start, end_ms=end,
                readings={k:stats(v) for k,v in values.items()})


def window(path):
    with path.open(encoding='utf8') as stream:
        first = last = None
        for index, line in enumerate(stream):
            row = json.loads(line)
            if first is None:
                first = row
            if (any(row[k] != first[k] for k in ('run_id','pid','title')) or
                    row['sequence'] != index or row['received_ns'] < row['sent_ns'] or
                    (last and row['sent_ns'] < last['received_ns'])):
                raise ValueError('Inconsistent run or host clock')
            last = row
    if not first:
        raise ValueError('Empty recording')
    return first, last


def diagnostics(root, run=None, baseline=None):
    if not root.is_dir():
        raise ValueError('Expected an archive directory')
    before = set()
    if baseline:
        manifest = json.loads((baseline/'summary.json').read_text(encoding='utf8'))
        before = set(manifest['files'].values())
    first, last = window(run) if run else (None, None)
    reports = []
    # Older exports contain crash_reports directly under the archive root.
    base = root/'atmosphere' if (root/'atmosphere').is_dir() else root
    missing = []
    for folder in pilot_logs.SYSTEM:
        directory = base/Path(folder).name
        if not directory.is_dir() or directory.is_symlink():
            missing.append(folder)
            continue
        for path in directory.rglob('*'):
            if not path.is_file() or path.is_symlink() or path.name.endswith('.part'):
                continue
            with path.open('rb') as stream:
                header = stream.read(16384).decode('utf8', 'replace')
                stream.seek(0)
                digest = hashlib.file_digest(stream, 'sha256').hexdigest()
            if digest in before:
                continue
            stamp = re.match(r'^(\d{10,12})_', path.name)
            second = int(stamp[1]) if stamp else None
            program = re.search(r'^\s*Program ID:\s*([a-fA-F0-9]{16})\b', header, re.M)
            result = re.search(r'^\s*Result:.*?\((\d{4}-\d{4})\)', header, re.M)
            title = program[1].lower() if program else None
            match = 'unknown'
            if first and second is not None:
                if not first['sent_ns']//10**9 <= second <= last['received_ns']//10**9:
                    match = 'outside_window'
                elif title and title == first['title'] and first['pid']:
                    match = 'title_and_time'
                else:
                    match = 'time_only'
            reports.append(dict(file=path.relative_to(root).as_posix(), sha256=digest,
                                timestamp_s=second, title=title, result=result[1] if result else None,
                                match=match))
    reports.sort(key=lambda item:(item['timestamp_s'] or 0, item['file']))
    return dict(run_id=first['run_id'] if first else None, baseline_used=bool(baseline),
                missing_directories=missing, reports=reports)


def main():
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest='action', required=True)
    sub.add_parser('metrics')
    for action in ('monitor','benchmark'):
        cmd = sub.add_parser(action)
        mode = cmd.add_mutually_exclusive_group(required=True)
        mode.add_argument('--duration', type=int, metavar='SECONDS')
        cmd.add_argument('--output', type=Path, help='New live JSONL file')
        if action == 'benchmark':
            mode.add_argument('--frames', type=Path)
            mode.add_argument('--sys-clk', type=Path)
    cmd = sub.add_parser('diagnostics')
    cmd.add_argument('archive', type=Path)
    cmd.add_argument('--baseline', type=Path)
    cmd.add_argument('--run', type=Path)
    args = parser.parse_args()
    try:
        if args.action == 'diagnostics':
            result = diagnostics(args.archive, args.run, args.baseline)
        elif args.action == 'metrics':
            result = next(samples(0))
        elif args.duration is None:
            if args.output:
                parser.error('--output is for live recordings only')
            result = frames(args.frames) if args.frames else clocks(args.sys_clk)
        else:
            if not 1 <= args.duration <= 3600:
                parser.error('duration must be 1–3600 seconds')
            rows = []
            with args.output.open('x', encoding='utf8') if args.output else nullcontext() as out:
                for row in samples(args.duration):
                    if out:
                        print(json.dumps(row), file=out, flush=True)
                    if args.action == 'monitor':
                        print(json.dumps(row), flush=True)
                    else:
                        rows.append(row)
            if args.action == 'monitor':
                return
            result = summarize(rows)
        print(json.dumps(result))
    except (OSError, ValueError, KeyError, TypeError, AttributeError, EOFError,
            RuntimeError, struct.error, csv.Error) as exc:
        parser.exit(1, f'{exc}\n')


if __name__ == '__main__':
    main()
