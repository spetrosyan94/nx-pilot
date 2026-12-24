"""Desktop and command line share one per-user pairing and transport."""
import os
import sys
from contextlib import closing
from pathlib import Path
from pairing import personalize, install_sd, validate_package

FROZEN = getattr(sys, 'frozen', False)
ROOT = Path(__file__).resolve().parents[1]
ASSETS = Path(sys._MEIPASS) if FROZEN else ROOT / 'build/desktop'
if not FROZEN:
    sys.path[:0] = [str(ROOT/'scripts'), str(ROOT/'scripts/autotest')]
import control
import pilot_logs
import pilot_audio
import stage_module
import maintenance

VERSION = ((ASSETS if FROZEN else ROOT)/'VERSION').read_text().strip()
HOME = Path.home() / '.nx-pilot'
KEY = HOME / 'build/autotest/pair.bin'


def overlay_data():
    path = ASSETS/'nx-pilot.ovl' if FROZEN else stage_module.DISPLAY_BIN
    return path.read_bytes()


def read_package():
    try:
        return (ASSETS/'module.template').read_bytes(), overlay_data(), VERSION
    except OSError as exc:
        raise ValueError('Invalid NX Pilot package. Download NX Pilot again.') from exc


def install(remove=False, fetch=False):
    package = None if remove else read_package()
    with closing(stage_module.DbiCard()) as card:
        maintenance.maintain(card, KEY, HOME/'backups', package, fetch)


def import_key(path):
    data = path.read_bytes()
    if len(data) != 64 or data == bytes(range(64)):
        raise ValueError('Invalid pair.bin')
    KEY.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with KEY.open('xb') as f:
        f.write(data)
    print('Pair imported. Choose Show Switch screen.')


def command():
    action = sys.argv[1]
    if action in ('--help','-h'):
        print('NX Pilot',VERSION)
        print('Install: install-module [--with-sysmodules] | install-sd ROOT [--with-sysmodules] | import-pair FILE | install-display')
        print('Control: find info screen watch run input press detach title display session handoff unlock reboot --confirm [--resume] orbitals')
        print('Diagnostics: metrics monitor benchmark diagnostics')
        print('Files: status games pull compare ftp-open ftp-close audio audio-setup audio-report')
    elif action == '--version':
        print('NX Pilot', VERSION)
    elif action == 'preview-frame':
        import socket
        key = KEY.read_bytes()
        ip = control.discover(key)
        with socket.create_connection((str(ip),6215),timeout=5) as sock:
            _, jpg = control.exchange(sock,key,1)
        control.decode(jpg)
        sys.stdout.buffer.write(jpg)
    elif action == 'install-module':
        install(fetch=sys.argv[2:] == ['--with-sysmodules'])
    elif action == 'remove-switch':
        if sys.argv[2:] != ['--confirm']:
            raise ValueError('Stop NX Pilot and use remove-switch --confirm to remove it via DBI.')
        install(remove=True)
    elif action == 'install-sd':
        template, display, version = read_package()
        validate_package(template, display, version)
        install_sd(Path(sys.argv[2]), stage_module.TID, maintenance.metadata(VERSION),
                   template, KEY, display, fetch=sys.argv[3:] == ['--with-sysmodules'])
        print('Verified. Eject the card safely. Enable NX Pilot in Sysmodules → Dynamic.')
    elif action == 'import-pair':
        import_key(Path(sys.argv[2]))
    elif action in ('metrics','monitor','benchmark','diagnostics'):
        import pilot_metrics
        pilot_metrics.main()
    elif action in ('status','games','pull','compare'):
        pilot_logs.main()
    elif action in ('audio','audio-setup','audio-report','install-display'):
        import audio_report
        import pilot_files
        from autotest import stage_module as overlay
        overlay.DISPLAY_BIN = ASSETS/'nx-pilot.ovl'
        pilot_files.BACKUPS = HOME/'build/display/backup'
        del sys.argv[1]
        if action == 'audio-setup':
            sys.argv.insert(1, '--setup')
        {'audio-report':audio_report.main, 'install-display':pilot_files.main}.get(action,pilot_audio.main)()
    elif action in ('orbitals','ftp-open','ftp-close'):
        import orbitals
        HOME.mkdir(mode=0o700, exist_ok=True)
        os.chdir(HOME)
        del sys.argv[1]
        if action != 'orbitals':
            sys.argv.insert(1, '--'+action[4:]+'-ftp')
        orbitals.main()
    elif action == '--self-test':
        import libusb_package, usb1, ctypes, psutil
        from PySide6 import QtWidgets
        from window import Pilot
        os.environ["QT_QPA_PLATFORM"] = "offscreen"
        app = QtWidgets.QApplication([])
        window = Pilot(VERSION,HOME,KEY)
        window.show()
        app.processEvents()
        window.close()
        usb1.loadLibrary(ctypes.CDLL(str(libusb_package.get_library_path())))
        personalize((ASSETS/'module.template').read_bytes(), os.urandom(64))
        if window.cover.isNull() or VERSION.encode() not in overlay_data() or b'NX Pilot '+VERSION.encode() not in (ASSETS/'module.template').read_bytes():
            raise ValueError('Missing artwork or mismatched Switch package')
        print('Desktop dependencies and template OK')
    else:
        control.main()


if __name__ == '__main__':
    os.umask(0o077)
    control.BASE = KEY.parent
    pilot_audio.CONFIG = KEY.parent/'audio.bin'
    pilot_logs.LOGS = HOME/'build/logs'
    if sys.stderr:
        sys.stderr.reconfigure(encoding='utf-8')
    if sys.stdout:
        sys.stdout.reconfigure(encoding='utf-8')
    if len(sys.argv) > 1:
        try:
            command()
        except Exception as exc:
            sys.exit(str(exc) or type(exc).__name__)
    else:
        from window import launch
        launch(VERSION, HOME, KEY)
