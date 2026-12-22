"""Summarize NX Pilot audio JSONL, optionally over a Mac epoch time range."""
from collections import Counter
import argparse
import json
from pathlib import Path
from statistics import median


def pcm_state(db):
    """Diagnostic bands for submitted PCM, independent of output gain."""
    if db is None or db < -60:
        return 'Silent'
    return 'Weak' if db < -36 else 'Active'


def summarize(rows):
    states=Counter()
    continuity=Counter()
    active=Counter()
    weak=Counter()
    sources=Counter()
    values={k:[] for k in ('meter_wall_pct','sender_core_pct','fps','free_mib','dbfs')}
    lost=gaps=drains=clips=late_us=0
    worst=[]
    previous=None
    for row in rows:
        state=row['state']
        # Historical JSONL only has rounded raw dBFS and the old -60 cutoff.
        if 'source' not in row and state=='Active' and row.get('dbfs') is not None:
            state=pcm_state(row['dbfs'])
        states[state]+=1
        continuity[row.get('continuity','unknown')]+=1
        if state=='Active':
            active[row['continuity']]+=1
        elif state=='Weak':
            weak[row['continuity']]+=1
        lost+=row.get('lost',0)
        if 'seq' not in row:
            previous=None
            continue
        sources[row.get('source','legacy')]+=1
        if previous is not None and row['time']-previous>2:
            continuity['receiver pause']+=1
        previous=row['time']
        gaps+=row['gaps']
        drains+=row['drains']
        clips+=row['clips']
        late_us+=row['late_us']
        if row['gaps']:
            worst.append((row['late_us'],row['time']))
        for key,bucket in values.items():
            if row[key] is not None and (key!='meter_wall_pct' or row['samples']):
                bucket.append(row[key])
    stats={}
    for key,bucket in values.items():
        if bucket:
            bucket.sort()
            stats[key]=dict(count=len(bucket),min=bucket[0],median=median(bucket),
                            p95=bucket[(95*len(bucket)-1)//100],max=bucket[-1])
    return dict(speaker='unverified',sources=sources,weak_windows=weak,
                states=states,continuity=continuity,active_windows=active,lost_packets=lost,
                suspected_gaps=gaps,queue_drains=drains,clipped_samples=clips,
                late_ms=round(late_us/1000,2),worst_windows=[dict(time=t,late_ms=n/1000)
                for n,t in sorted(worst,reverse=True)[:5]],metrics=stats)


def main():
    p=argparse.ArgumentParser()
    p.add_argument('log',type=Path)
    p.add_argument('--start',type=float,default=0)
    p.add_argument('--end',type=float,default=float('inf'))
    args=p.parse_args()
    if args.end<=args.start:
        p.error('end must be greater than start')
    with args.log.open() as f:
        rows=(json.loads(line) for line in f if line.strip())
        result=summarize(r for r in rows if args.start<=r['time']<args.end)
    print(json.dumps(result,indent=2))


if __name__ == '__main__':
    main()
