"""Receive opt-in O2NX counters. No audio buffers or remote commands."""
import argparse
import ipaddress
import json
import math
from pathlib import Path
import secrets
import socket
import struct
import time
import sys
import threading
from contextlib import contextmanager

from audio_report import pcm_state
from pilot_ftp import paired_host

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT/'build/autotest/audio.bin'
REMOTE = '/config/nx-pilot-audio.bin'
PACKET = struct.Struct('<16Q')
PACKET_V2 = struct.Struct('<17Q')
FORMATS = {PACKET.size: (PACKET, 0x314155504e), PACKET_V2.size: (PACKET_V2, 0x324155504e)}
CLOCK = 19200000
PORT = 6217


def configure(host, port=None):
    from pilot_files import create, session
    with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as sock:
        sock.connect((host,PORT))
        local = ipaddress.IPv4Address(sock.getsockname()[0])
    if not any(local in ipaddress.ip_network(n) for n in ('10.0.0.0/8','172.16.0.0/12','192.168.0.0/16')) or local.packed[-1] in (0,255):
        raise ValueError('Use a supported private LAN address')
    header = b'NPA1'+local.packed
    with session(port) as card:
        if card.exists(REMOTE):
            data=card.read(REMOTE)
            if len(data)!=16 or data[:8]!=header or not any(data[8:]):
                raise ValueError('Check SD audio endpoint before replacing it')
        else:
            data=header+secrets.token_bytes(8)
            create(card,REMOTE,data)
        if card.read(REMOTE)!=data:
            raise OSError('Audio destination readback mismatch')
    CONFIG.parent.mkdir(parents=True,exist_ok=True)
    CONFIG.write_bytes(data)
    print('Verified audio destination. Enable Audio analysis before launching a compatible build.')


def decode(data,tag):
    if len(data) not in FORMATS:
        return None
    layout,magic=FORMATS[len(data)]
    row=layout.unpack(data)
    if row[:2]!=(magic,tag) or not row[2] or row[12]>row[3]:
        return None
    return row


def measure(a,b):
    if a[:2]!=b[:2] or len(a)!=len(b):
        return None
    ticks=b[3]-a[3]
    if b[2]<=a[2] or ticks<=0:
        return None
    writes,n,power,clips,gaps,late,drains,cost=[(b[i]-a[i])%(1<<64) for i in range(4,12)]
    if power>n*2*(1<<30) or clips>n*2 or n>2048*writes or writes>n:
        return None
    age=(b[3]-b[12])*1000/CLOCK if b[12] else None
    corrected=len(b)==17
    energy=(b[16]-a[16])%(1<<64) if corrected else power
    if energy>power:
        return None
    def level(value):
        return 10*math.log10(value/(2*n*32768**2)) if value else None
    db=level(energy)
    raw=level(power)
    if age is None:
        state='Unknown'
    elif age>=1000:
        state='Stalled'
    elif n:
        state=pcm_state(db)
    else:
        state='Unknown'
    lost=b[2]-a[2]-1
    risk='unknown' if lost or ticks>CLOCK*1.5 or not n else 'possible gaps' if gaps or drains else 'no gaps detected'
    return dict(state=state,source='ac' if corrected else 'legacy',speaker='unverified',
                raw_dbfs=round(raw,1) if raw is not None else None,
                dbfs=round(db,1) if db is not None else None,
                last_write_ms=round(age) if age is not None else None,
                samples=n,clips=clips,gaps=gaps,late_us=late,drains=drains,continuity=risk,
                seq=b[2],lost=lost,interval_ms=round(1000*ticks/CLOCK),
                meter_wall_pct=round(100*cost/ticks,5),
                sender_core_pct=round(100*(b[13]-a[13])/ticks,5) if b[13] and a[13] and b[13]>=a[13] else None,
                fps=round(((b[14]-a[14])%2**32)*CLOCK/ticks,2),
                free_mib=round(b[15]/2**20,2))


def listen(host,seconds,stop=None,output=None):
    data=CONFIG.read_bytes()
    if len(data)!=16 or data[:4]!=b'NPA1':
        raise ValueError('Run audio-setup first')
    tag=int.from_bytes(data[8:],'little')
    if not tag:
        raise ValueError('Invalid stream identifier')
    previous=None
    start=last=time.monotonic()
    with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as sock:
        sock.bind((socket.inet_ntoa(data[4:8]),PORT))
        sock.settimeout(.5)
        while time.monotonic()-start<seconds and not (stop and stop.is_set()):
            report=None
            try:
                payload,peer=sock.recvfrom(1024)
                row=decode(payload,tag) if peer[0]==host else None
            except socket.timeout:
                row=None
            now=time.monotonic()
            if row and (previous is None or row[2]>previous[2] and row[3]>previous[3]):
                if previous is not None:
                    report=measure(previous,row)
                previous=row
                last=now
            if now-last>=2:
                previous=None
                report=dict(state='Unknown',speaker='unverified',reason='no fresh telemetry')
                last=now
            if report:
                print(json.dumps(dict(time=time.time(),**report)),file=output,flush=True)


@contextmanager
def recording(host,folder,enabled):
    """The controller remains independent if the optional listener fails."""
    if not enabled:
        yield
        return
    from audio_report import summarize
    path=folder/'audio.jsonl'
    stop=threading.Event()
    def worker():
        try:
            with path.open('x') as out:
                listen(host,7200,stop,out)
        except (OSError,ValueError) as exc:
            print('Audio analysis unavailable:',exc,file=sys.stderr,flush=True)
    thread=threading.Thread(target=worker,daemon=True)
    thread.start()
    try:
        yield
    finally:
        stop.set()
        thread.join(timeout=2)
        if path.exists() and not thread.is_alive():
            try:
                with path.open() as f:
                    report=summarize(json.loads(line) for line in f)
                (folder/'audio-summary.json').write_text(json.dumps(report,indent=2))
            except (OSError,ValueError) as exc:
                print('Audio report unavailable:',exc,file=sys.stderr)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--setup',action='store_true')
    parser.add_argument('--seconds',type=int,default=900)
    parser.add_argument('--ftp-port', type=int)
    args=parser.parse_args()
    if args.ftp_port is not None and not args.setup:
        parser.error('--ftp-port applies to audio-setup only')
    if not 1<=args.seconds<=7200:
        parser.error('expected 1 to 7200 seconds')
    if args.setup:
        configure(paired_host(),args.ftp_port)
    else:
        listen(paired_host(),args.seconds)


if __name__ == '__main__':
    main()
