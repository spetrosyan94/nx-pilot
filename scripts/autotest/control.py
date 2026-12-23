"""NX Pilot client. Plan clicks require a matched frame. Manual commands act immediately."""
import argparse
from contextlib import contextmanager
import io
import hmac
import ipaddress
import json
import os
from pathlib import Path
import socket
import re
import subprocess
import sys
from cryptography.exceptions import InvalidTag
import struct
import time
import threading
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
        if rc == 0x801 and (op == 2 or isinstance(op, bytes)):
            raise RuntimeError('Local controller takeover. Remote input paused for 15 seconds.')
        if op == 6 and rc == 1 and button == 0:
            raise RuntimeError('display unavailable: install and restart NX Pilot 0.3, then check lbl access')
        message = f'command {op} failed {rc:#x}, active {active:016x}'
        if op == 1 and len(data) == 24:
            stage, attempts, timeout = struct.unpack_from('<III', data, 12)
            name = {1: 'capsscInitialize', 2: 'JPEG capture', 3: 'JPEG size'}.get(stage, 'unknown')
            message += f', stage {name}, attempts {attempts}, last timeout {timeout} ms'
        raise RuntimeError(message)
    return active, data[12:]


def module_info(active, data):
    ver, battery, charger, controller = struct.unpack('<4I', data[:16])
    version = data[16:].decode('ascii') or None
    if version and not re.fullmatch(r'[0-9]+[.][0-9]+[.][0-9]+', version):
        raise ValueError('invalid module version')
    return dict(title=f'{active:016x}', firmware=f'{(ver>>16)&255}.{(ver>>8)&255}.{ver&255}',
                battery=None if battery > 100 else battery, charger=charger,
                attached=bool(controller), module_version=version)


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


def discovery_packet(key, nonce, reply=False):
    body = (b'NXP!' if reply else b'NXP?') + nonce
    return body + hmac.digest(key, body, 'sha256')


def local_lans(config):
    for block in re.split(r'(?m)^(?=\S)', config):
        if not re.match(r'en\d+:', block):
            continue
        for ip, mask, dest in re.findall(
                r'inet ([\d.]+) netmask (0x[\da-fA-F]+) broadcast ([\d.]+)', block):
            try:
                network = ipaddress.IPv4Network((ip, str(ipaddress.IPv4Address(int(mask,16)))), strict=False)
            except ValueError:
                continue
            if (network.prefixlen <= 30 and str(network.broadcast_address) == dest and
                    any(network.subnet_of(ipaddress.IPv4Network(cidr))
                        for cidr in ('10.0.0.0/8','172.16.0.0/12','192.168.0.0/16'))):
                yield ip, network


def interfaces():
    if sys.platform == 'darwin':
        try:
            config = subprocess.check_output(['/sbin/ifconfig','-a'], text=True,timeout=2)
            yield from local_lans(config)
            return
        except (OSError, subprocess.SubprocessError):
            pass
    import psutil
    stats = psutil.net_if_stats()
    for name, addrs in psutil.net_if_addrs().items():
        if name not in stats or not stats[name].isup:
            continue
        for addr in addrs:
            if addr.family != socket.AF_INET or not addr.netmask:
                continue
            net = ipaddress.IPv4Network((addr.address, addr.netmask), strict=False)
            if net.prefixlen <= 30 and any(net.subnet_of(ipaddress.IPv4Network(cidr))
                    for cidr in ('10.0.0.0/8','172.16.0.0/12','192.168.0.0/16')):
                yield addr.address, net


def paired_lan(key):
    for ip, network in interfaces():
        nonce = os.urandom(16)
        expected = discovery_packet(key,nonce,True)
        try:
            with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as udp:
                udp.setsockopt(socket.SOL_SOCKET,socket.SO_BROADCAST,1)
                udp.bind((ip,0))
                udp.sendto(discovery_packet(key,nonce),(str(network.broadcast_address),6215))
                deadline = time.monotonic()+0.8
                while (left := deadline-time.monotonic()) > 0:
                    udp.settimeout(left)
                    packet,(source,port) = udp.recvfrom(53)
                    if port == 6215 and hmac.compare_digest(expected,packet):
                        addr = ipaddress.IPv4Address(source)
                        if addr in network and source != ip:
                            yield addr
                            break
        except OSError:
            continue


def discover(key):
    saved = BASE / 'paired-ip'
    previous = saved.read_text().strip() if saved.exists() else ''
    arp = os.environ.get('NX_PILOT_ARP','')
    if not arp and sys.platform == 'darwin':
        try:
            arp = subprocess.check_output(['/usr/sbin/arp','-an'], text=True, timeout=3)
        except (OSError, subprocess.SubprocessError):
            pass
    def targets():
        yield from candidates('',previous)
        yield from paired_lan(key)
        # Compatibility with the TCP-only 0.2 release.
        yield from (a for a in candidates(arp,'') if str(a)!=previous)
    for addr in targets():
        try:
            with socket.create_connection((str(addr),6215), timeout=1.5) as sock:
                exchange(sock,key,0)
        except (OSError, EOFError, InvalidTag, ValueError, RuntimeError):
            continue
        saved.write_text(str(addr))
        return addr
    detail = 'Last address unresolved on LAN.' if previous and f'({previous}) at (incomplete)' in arp else ''
    if detail:
        raise RuntimeError('No paired Switch replied. The saved IP has no ARP entry yet. USB and LAN connectivity are independent.')
    raise RuntimeError('No paired Switch replied. Check the module and local TCP reachability.')


def display(call, action='status'):
    state, owned = struct.unpack('<II', call(6, {'status':0,'off':1,'on':2,'renew':3}[action])[1])
    result = {'panel': ('off','on','enabling','disabling')[state], 'leased': owned == 1}
    if owned in (2,20):
        result['auto_off_seconds'] = 15 if owned == 2 else owned
    return result


@contextmanager
def screen_session(call, enabled):
    if not enabled:
        yield call
        return
    # A legacy bridge rejects the status request before any action.
    state = display(call)
    if state.get('auto_off_seconds'):
        # The console owns its timer. No renewals or final panel restore.
        yield call
        return
    if state['leased'] or state['panel'] != 'on':
        raise RuntimeError('display not ready or already leased')
    display(call,'off')
    try:
        last = time.monotonic()
        def checked(*cmd):
            nonlocal last
            if not cmd or time.monotonic()-last >= 5:
                try:
                    display(call,'renew')
                except RuntimeError:
                    # HOME and controller input can wake the panel without
                    # ending the lease. Never override a manual release.
                    if display(call) != {'panel':'on','leased':True}:
                        raise
                    display(call,'on')
                    display(call,'off')
                    time.sleep(.25)
                    if display(call) != {'panel':'off','leased':True}:
                        raise RuntimeError('could not restore test blanking')
                    print('Display blanked again after wake',flush=True)
                last = time.monotonic()
            if cmd:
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


def read_screen_setting(port):
    transport = ['--ftp-port',str(port)] if port is not None else []
    client = sys.executable if getattr(sys,'frozen',False) else './nx-pilot'
    output = subprocess.check_output([client,'status','--wait','20',*transport],text=True)
    values = [line for line in output.splitlines() if line.startswith('Screen off in tests:')]
    if values not in (['Screen off in tests: True'], ['Screen off in tests: False']):
        raise RuntimeError('cannot verify screen preference')
    return values[0].endswith('True')


@contextmanager
def maintained_display(call, enabled, *, interval=1):
    """Keep the panel lease alive during blocking DBI I/O and idle periods."""
    if not enabled:
        yield call
        return
    stop = threading.Event()
    lock = threading.Lock()
    errors = []
    with screen_session(call, True) as checked:
        if checked is call:
            yield call
            return
        def send(*cmd):
            with lock:
                if errors:
                    raise errors[0]
                return checked(*cmd)

        def keep_alive():
            while not stop.wait(interval):
                with lock:
                    try:
                        checked()  # Force renewal even without input or captures.
                    except Exception as exc:
                        errors.append(exc)
                        stop.set()
                        return

        worker = threading.Thread(target=keep_alive,daemon=True)
        worker.start()
        try:
            yield send
            if errors:
                raise errors[0]
        finally:
            stop.set()
            worker.join()


def hold_display(call, seconds):
    with maintained_display(call,True) as send:
        if send is call:
            print('Auto screen off runs locally on Switch')
            return
        print('Screen off session active',flush=True)
        until = time.monotonic()+seconds
        while (remaining := until-time.monotonic()) > 0:
            time.sleep(min(4,remaining))
            send(6,0)


def handoff(call):
    call(6, 4)
    for _ in range(8):
        state = display(call)
        if state['panel'] == 'on' and not module_info(*call(4, 1))['attached']:
            return state
        time.sleep(.15)
    raise RuntimeError('Check the Switch panel and controller. Handoff was not confirmed.')


def lock_refs(folder):
    names = ['0', '1', '2', 'home']
    if (folder/'entry.jpg').is_file():
        names.insert(0, 'entry')
    refs = {}
    for name in names:
        image = decode((folder/(name+'.jpg')).read_bytes())
        if max(ImageStat.Stat(image).stddev) < 9:
            raise ValueError('Blank lock reference')
        if any(distance(image, ref) < .08 for ref in refs.values()):
            raise ValueError('Lock references must show distinct steps')
        refs[name] = image
    return refs


def lock_stage(frame, refs):
    # Clock and battery vary. Compare the body and weight localized changes with RMS.
    def score(ref):
        diff = ImageChops.difference(frame, ref)
        body = diff.crop((0, 13, 160, 90))
        return max(ImageStat.Stat(body).mean) + max(ImageStat.Stat(body).rms) / 3
    scores = sorted((score(ref), name) for name,ref in refs.items())
    if scores[0][0] > 6 or scores[1][0]-scores[0][0] < .12:
        raise RuntimeError('Unknown or ambiguous lock screen. Check the console.')
    return scores[0][1]


def unlock(call, refs):
    # A fixed sequence, with a new image before every press. Never send a
    # second press for a stage that did not advance.
    stages = list(refs)
    pressed = False
    try:
        for i in range(len(stages)):
            active, jpg = call(1)
            if active:
                raise RuntimeError('Unlock requires a console with no application open')
            name = lock_stage(decode(jpg), refs)
            if i == 0 and name == 'home':
                return
            if name != stages[i]:
                raise RuntimeError('Unexpected lock progress. Check the console.')
            if name == 'home':
                return
            pressed = True
            call(2, KEYS.index('A'), 0)
            time.sleep(1.2 if name in ('entry','2') else .45)
    finally:
        if pressed:
            call(3)


def restart(call, reconnect, resume=False):
    active, stamp = call(8)
    if active:
        raise RuntimeError('Close the application before restarting the Switch')
    before, = struct.unpack('<Q', stamp)
    started = time.monotonic()
    try:
        call(7, 1)
    except (OSError, EOFError):
        if not resume:
            raise RuntimeError('Connection closed. Restart unconfirmed. Check the console.')
    if not resume:
        return
    # Never retry the power command. The same running module may still reply.
    while time.monotonic()-started < 120:
        time.sleep(3)
        try:
            reconnect()
            sampled = time.monotonic()
            active, stamp = call(8)
            after, = struct.unpack('<Q', stamp)
            if after + 1500 < before + (sampled-started)*1000:
                return
        except (OSError, EOFError, RuntimeError):
            continue
    raise RuntimeError('Restart unconfirmed. Check boot selection, Wi-Fi and module Auto Start.')


def main():
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument('action', choices=['handoff','reboot','unlock','session','display','press','input','info','find','screen','watch','run','detach','title'])
    parser.add_argument('ip',nargs='?',type=ipaddress.IPv4Address)
    parser.add_argument('--key',action='append',default=[])
    parser.add_argument('--axes',type=int,nargs=4,default=[0]*4)
    parser.add_argument('--ms',type=int,default=120)
    parser.add_argument('--game',type=lambda v:int(v,16))
    parser.add_argument('--plan',type=Path)
    parser.add_argument('--screen-off',action='store_true',help='use only after verifying the console setting')
    parser.add_argument('--ftp-port',type=int,help='read the session preference via DBI FTP instead of USB')
    parser.add_argument('--set',choices=['on','off','toggle','status'])
    parser.add_argument('--seconds',type=int,default=300)
    parser.add_argument('--confirm',action='store_true',help='authorize a single reboot')
    parser.add_argument('--resume',action='store_true',help='wait for a fresh boot and save a frame')
    parser.add_argument('--lock-dir',type=Path,help='local lock progress references')
    args = parser.parse_args()
    if args.confirm != (args.action=='reboot') or (args.resume and not args.confirm):
        parser.error('reboot requires --confirm and optionally --resume')
    if args.lock_dir and not (args.resume or args.action=='unlock'):
        parser.error('--lock-dir requires unlock or reboot --resume')
    refs = lock_refs(args.lock_dir or BASE/'lock') if args.lock_dir or args.action=='unlock' else None
    explicit = args.ip is not None
    if args.action=='session' and not 1<=args.seconds<=3600:
        parser.error('session requires 1..3600 seconds')
    if args.ftp_port is not None and (args.action!='session' or args.screen_off or not 1<=args.ftp_port<=65535):
        parser.error('--ftp-port requires session without --screen-off and a valid port')
    if args.screen_off and args.action not in ('run','watch','session'):
        parser.error('--screen-off requires watch, run or session')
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
        try:
            args.ip = discover(key)
        except RuntimeError as error:
            parser.exit(1, f"{error}\n")
    if args.action == 'find':
        print(args.ip)
        return
    def call(*command):
        with socket.create_connection((str(args.ip),6215),timeout=5) as sock:
            return exchange(sock,key,*command)
    out = BASE/'runs'/str(time.time_ns())
    if args.action=='handoff':
        print(json.dumps(handoff(call)))
    elif args.action=='unlock':
        unlock(call, refs)
        print('HOME matched')
    elif args.action=='reboot':
        def reconnect():
            if not explicit:
                args.ip = discover(key)
        restart(call, reconnect, args.resume)
        if args.resume:
            if refs:
                unlock(call, refs)
            active, jpg = call(1)
            decode(jpg)
            out.mkdir(mode=0o700,parents=True)
            path = out/f'{active:016x}.jpg'
            path.write_bytes(jpg)
            print('New boot confirmed. Screen saved to', path)
        else:
            print('Restart requested. Check the console.')
    elif args.action=='session':
        if args.screen_off or read_screen_setting(args.ftp_port):
            hold_display(call,args.seconds)
        else:
            print('Screen off in tests disabled, leaving display unchanged')
    elif args.action=='display':
        action=args.set or 'status'
        if action=='toggle':
            state=display(call)
            action='on' if state['leased'] or state.get('auto_off_seconds') else 'off'
        if action!='status':
            display(call,action)
            time.sleep(.4)
        print(json.dumps(display(call)))
    elif args.action in ('title','detach'):
        print(f"{call(0 if args.action=='title' else 3)[0]:016x}")
    elif args.action == 'info':
        print(json.dumps(module_info(*call(4, 1))))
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
        with maintained_display(call,args.screen_off) as control:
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
            with maintained_display(call,args.screen_off) as control:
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
