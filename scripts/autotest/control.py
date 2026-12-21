"""NX Pilot client. Plan clicks require a matched frame. Manual commands act immediately."""
import argparse
from contextlib import contextmanager
import io
import ipaddress
import json
import os
from pathlib import Path
import socket
import re
import subprocess
from cryptography.exceptions import InvalidTag
import struct
import time
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from PIL import Image, ImageChops, ImageStat

BASE = Path(__file__).resolve().parents[2] / 'build/autotest'
BITS = 'A B X Y L3 R3 L R ZL ZR PLUS MINUS LEFT UP RIGHT DOWN'.split()
MASK = {name:1<<i for i,name in enumerate(BITS)}
MASK.update(HOME=1<<18, CAPTURE=1<<19)
KEYS = 'A B PLUS MINUS LEFT RIGHT UP DOWN X Y L R STICKS P2A ZL ZR L3 R3 HOME CAPTURE'.split()


def receive(sock, size):
    data = bytearray()
    while len(data) < size:
        chunk = sock.recv(size - len(data))
        if not chunk:
            raise EOFError('short response')
        data.extend(chunk)
    return bytes(data)


def exchange(sock, key, op, button=0, title=0):
    challenge = receive(sock, 12)
    nonce = os.urandom(12)
    cmd = op if isinstance(op,bytes) else struct.pack('<BBQ', op, button, title)
    req = nonce + AESGCM(key[:32]).encrypt(nonce, cmd, challenge)
    sock.sendall(req)
    length, = struct.unpack('<I', receive(sock, 4))
    if not 28 <= length <= 0x80000 + 40:
        raise ValueError('bad frame length')
    data = AESGCM(key[32:]).decrypt(challenge, receive(sock, length), req)
    rc, active = struct.unpack_from('<IQ', data)
    if rc:
        if op == 6 and rc == 1 and button == 0:
            raise RuntimeError('display unavailable: install and restart NX Pilot 0.2, then check lbl access')
        raise RuntimeError(f'command {op} failed {rc:#x}, active {active:016x}')
    return active, data[12:]


def decode(data):
    im = Image.open(io.BytesIO(data), formats=['JPEG'])
    if im.width > 1920 or im.height > 1080 or im.width < 320:
        raise ValueError('unexpected screenshot size')
    return im.convert('RGB').resize((160, 90))


def distance(left, right):
    return max(ImageStat.Stat(ImageChops.difference(left, right)).mean)


def pack_input(keys, axes, ms):
    mask=0
    for k in keys:
        mask |= MASK[k.upper()]
    if len(axes)!=4 or any(abs(v)>127 for v in axes) or not 10<=ms<=2550:
        raise ValueError("axes -127..127, time 10..2550 ms")
    return bytes([5])+mask.to_bytes(3,"little")+struct.pack("<4bBB",*axes,round(ms/10),0)


def prepare(steps, game):
    if not isinstance(steps, list) or not steps:
        raise ValueError('expected nonempty plan')
    ready = []
    for step in steps:
        allowed = {'screen','match','click','timeout','interval','tolerance','box','stable','delay','title'}
        if not isinstance(step,dict) or set(step)-allowed:
            raise ValueError('invalid step or unknown option')
        screen = step.get('screen','game')
        if screen not in ('home','game'):
            raise ValueError('unknown screen')
        expected = game if screen=='game' else None
        if 'title' in step:
            value = int(step['title'],16)
            if expected is not None and expected != value:
                raise ValueError('conflicting title IDs')
            expected = value
        reference = decode(Path(step['match']).read_bytes()) if 'match' in step else None
        if 'click' in step:
            if reference is None or step['click'] not in KEYS+['P2RIGHT']:
                raise ValueError('click requires a reference and valid key')
            if screen=='game' and not expected:
                raise ValueError('game click requires a nonzero title ID')
        box = step.get('box',[0,0,160,90])
        x,y,r,b = box
        if not all(type(i) is int for i in box) or not (0<=x<r<=160 and 0<=y<b<=90):
            raise ValueError('invalid reference box')
        for name, low, high in [('timeout',0,600),('interval',.25,30),('delay',0,30),
                                ('tolerance',0,8),('stable',1,10)]:
            if name in step and (type(step[name]) not in (int,float) or not low<=step[name]<=high):
                raise ValueError('invalid '+name)
        if type(step.get('stable',1)) is not int:
            raise ValueError('stable must be an integer')
        ready.append((step,expected,reference.crop(box) if reference else None,box))
    return ready


def run(call, steps, out, game=None):
    ready = prepare(steps,game)
    out.mkdir(mode=0o700, parents=True, exist_ok=False)
    index = 0
    for number,(step,expected,reference,box) in enumerate(ready,1):
        button = step.get('click')
        until = time.monotonic() + step.get('timeout',10)
        last, changed = None, time.monotonic()
        count, previous = 0, None
        while True:
            active, data = call(1)
            shot = decode(data)
            index += 1
            filename = out/f'{index:04d}-{active:016x}.jpg'
            filename.write_bytes(data)
            if last is None or distance(shot,last) > 2:
                last, changed = shot, time.monotonic()
            diff = distance(shot.crop(box),reference) if reference else None
            print(filename, 'step', number, 'diff', diff, 'static_seconds', int(time.monotonic()-changed), flush=True)
            if reference is None and expected is not None and active != expected:
                raise RuntimeError(f'application changed to {active:016x}')
            if previous != active:
                count = 0
            previous = active
            matched = (expected is None or active==expected) and diff is not None and diff<=step.get('tolerance',4)
            count = count+1 if matched else 0
            if count>=step.get('stable',1):
                if button=='P2RIGHT':
                    if call(0)[0]!=active:
                        raise RuntimeError('application changed before input')
                    call(pack_input(['MINUS','RIGHT'],[0]*4,120))
                elif button:
                    call(2,KEYS.index(button),active)
                time.sleep(step.get('delay',.6 if button else 0))
                break
            remaining = until-time.monotonic()
            if remaining<=0:
                if reference is not None:
                    raise TimeoutError(f"step {number}: missing {step['match']}")
                break
            time.sleep(min(remaining,step.get('interval',2)))


def candidates(arp, previous):
    seen = set()
    addresses = [previous]
    for row in arp.splitlines():
        if 'permanent' in row or 'incomplete' in row:
            continue
        match = re.search(r'\(([0-9.]+)\) at [0-9a-fA-F:]+ on en[0-9]+', row)
        if match:
            addresses.append(match.group(1))
    for value in addresses:
        try:
            addr = ipaddress.IPv4Address(value)
        except ValueError:
            continue
        if addr in seen or not addr.is_private or addr.is_loopback or addr.is_reserved or addr.is_unspecified:
            continue
        seen.add(addr)
        yield addr


def discover(key):
    saved = BASE / 'paired-ip'
    previous = saved.read_text().strip() if saved.exists() else ''
    arp = os.environ.get('NX_PILOT_ARP') or subprocess.check_output(['arp','-an'], text=True)
    for addr in candidates(arp, previous):
        try:
            with socket.create_connection((str(addr),6215), timeout=1.5) as sock:
                exchange(sock,key,0)
        except (OSError, EOFError, InvalidTag, ValueError, RuntimeError):
            continue
        saved.write_text(str(addr))
        return addr
    raise RuntimeError('No paired Switch in local ARP cache. Check Wi-Fi and NX Pilot or pass IP.')


def display(call, action='status'):
    state, owned = struct.unpack('<II', call(6, {'status':0,'off':1,'on':2,'renew':3}[action])[1])
    return {'panel': ('off','on','enabling','disabling')[state], 'leased': bool(owned)}


@contextmanager
def screen_session(call, enabled):
    if not enabled:
        yield call
        return
    # A legacy bridge rejects the status request before any action.
    state = display(call)
    if state['leased'] or state['panel'] != 'on':
        raise RuntimeError('display not ready or already leased')
    display(call,'off')
    try:
        last = time.monotonic()
        def checked(*cmd):
            nonlocal last
            if time.monotonic()-last >= 5:
                display(call,'renew')
                last = time.monotonic()
            return call(*cmd)
        time.sleep(.4)
        if display(call)['panel'] != 'off':
            raise RuntimeError('panel did not turn off')
        # Abort before sending input if capture became unavailable.
        frame = decode(call(1)[1])
        if max(high for _, high in frame.getextrema()) < 12:
            raise RuntimeError('dark capture, check the panel and screenshot service')
        yield checked
    finally:
        display(call,'on')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('action', choices=['display','press','input','info','find','screen','watch','run','detach','title'])
    parser.add_argument('ip',nargs='?',type=ipaddress.IPv4Address)
    parser.add_argument('--key',action='append',default=[])
    parser.add_argument('--axes',type=int,nargs=4,default=[0]*4)
    parser.add_argument('--ms',type=int,default=120)
    parser.add_argument('--game',type=lambda v:int(v,16))
    parser.add_argument('--plan',type=Path)
    parser.add_argument('--screen-off',action='store_true')
    parser.add_argument('--set',choices=['on','off','toggle','status'])
    parser.add_argument('--seconds',type=int,default=300)
    args = parser.parse_args()
    if args.screen_off and args.action not in ('run','watch'):
        parser.error('--screen-off requires watch or run')
    if args.set and args.action!='display':
        parser.error('--set requires display')
    if args.action=='input' and args.game is not None:
        parser.error('input does not support --game, use press')
    if args.action=='watch' and not 1<=args.seconds<=600:
        parser.error('watch requires 1..600 seconds')
    if args.ip is not None and (not args.ip.is_private or args.ip.is_unspecified):
        parser.error('use local address')
    key = (BASE/'pair.bin').read_bytes()
    if len(key)!=64:
        raise ValueError('pairing data missing')
    if args.ip is None or args.action == 'find':
        args.ip = discover(key)
    if args.action == 'find':
        print(args.ip)
        return
    def call(*command):
        with socket.create_connection((str(args.ip),6215),timeout=5) as sock:
            return exchange(sock,key,*command)
    out = BASE/'runs'/str(time.time_ns())
    if args.action=='display':
        action=args.set or 'status'
        if action=='toggle':
            action='on' if display(call)['leased'] else 'off'
        if action!='status':
            display(call,action)
            time.sleep(.4)
        print(json.dumps(display(call)))
    elif args.action in ('title','detach'):
        print(f"{call(0 if args.action=='title' else 3)[0]:016x}")
    elif args.action == 'info':
        active, data=call(4)
        ver, battery, charger, controller=struct.unpack('<4I',data)
        print(json.dumps(dict(title=f'{active:016x}', firmware=f'{(ver>>16)&255}.{(ver>>8)&255}.{ver&255}', battery=None if battery>100 else battery, charger=charger, attached=bool(controller))))
    elif args.action == 'press':
        if len(args.key)!=1 or args.key[0].upper() not in KEYS:
            parser.error('choose one --key from '+str(KEYS))
        active = call(0)[0] if args.game is None else args.game
        print('OK',hex(call(2,KEYS.index(args.key[0].upper()),active)[0]))
    elif args.action == 'input':
        print('OK',hex(call(pack_input(args.key,args.axes,args.ms))[0]))
    elif args.action == 'screen':
        active, jpg = call(1)
        decode(jpg)
        out.mkdir(mode=0o700,parents=True)
        path = out/f'{active:016x}.jpg'
        path.write_bytes(jpg)
        print(path)
    elif args.action == 'watch':
        with screen_session(call,args.screen_off) as control:
            run(control,[{'timeout':args.seconds}],out,args.game)
    else:
        if not args.plan:
            parser.error('run requires --plan')
        plan = json.loads(args.plan.read_text())
        if isinstance(plan,dict):
            game = int(plan['game'],16)
            if args.game is not None and args.game!=game:
                parser.error('plan targets a different game')
            args.game,plan = game,plan['steps']
        try:
            with screen_session(call,args.screen_off) as control:
                run(control,plan,out,args.game)
        except BaseException:
            try:
                call(3)
            except Exception as cleanup:
                print('Detach failed:',cleanup)
            raise
        else:
            call(3)


if __name__ == '__main__':
    main()
