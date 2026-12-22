"""Desktop and command line share one per-user pairing and transport."""
import os
import sys
from contextlib import closing
from pathlib import Path
from pairing import personalize, pair, install_sd

FROZEN = getattr(sys, 'frozen', False)
ROOT = Path(__file__).resolve().parents[1]
ASSETS = Path(sys._MEIPASS) if FROZEN else ROOT / 'build/desktop'
if not FROZEN:
    sys.path[:0] = [str(ROOT/'scripts'), str(ROOT/'scripts/autotest')]
import control
import pilot_logs
import pilot_audio
import stage_module

VERSION = '0.6.2'
HOME = Path.home() / '.nx-pilot'
KEY = HOME / 'build/autotest/pair.bin'


def overlay_data():
    path = ASSETS/'nx-pilot.ovl' if FROZEN else stage_module.DISPLAY_BIN
    data = path.read_bytes()
    if data[16:20] != b'NRO0':
        raise ValueError('Invalid NX Pilot overlay')
    return data


def install():
    overlay = overlay_data()
    template = (ASSETS/'module.template').read_bytes()
    with closing(stage_module.DbiCard()) as card:
        if card.exists(stage_module.BASE+'/exefs.nsp') and not KEY.exists():
            raise RuntimeError('Existing module detected. Import its pair.bin first.')
        if card.exists(stage_module.OVERLAY) and card.read(stage_module.OVERLAY) != overlay:
            raise RuntimeError('Different overlay found. Back it up before updating.')
        stage_module.stage(card, personalize(template, pair(KEY)))
        stage_module.stage_display(card, overlay)
    print('Verified. Exit DBI, enable NX Pilot in Sysmodules → Dynamic, then click Connect to Switch.')


def import_key(path):
    data = path.read_bytes()
    if len(data) != 64 or data == bytes(range(64)):
        raise ValueError('Invalid pair.bin')
    KEY.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with KEY.open('xb') as f:
        f.write(data)
    print('Pair imported. Click Connect to Switch.')


def command():
    action = sys.argv[1]
    if action in ('--help','-h'):
        print('NX Pilot',VERSION)
        print('Install: install-module | install-sd ROOT | import-pair FILE | install-display')
        print('Control: find info screen watch run input press detach title display orbitals')
        print('Files: status games pull compare ftp-open ftp-close audio audio-setup audio-report')
    elif action == '--version':
        print('NX Pilot', VERSION)
    elif action == 'install-module':
        install()
    elif action == 'install-sd':
        install_sd(Path(sys.argv[2]), stage_module.TID, stage_module.META,
                   (ASSETS/'module.template').read_bytes(), KEY, overlay_data())
        print('Verified. Eject the card safely. Enable NX Pilot in Sysmodules → Dynamic.')
    elif action == 'import-pair':
        import_key(Path(sys.argv[2]))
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
        print('Desktop dependencies and template OK')
    else:
        control.main()


if __name__ == '__main__':
    os.umask(0o077)
    control.BASE = KEY.parent
    pilot_audio.CONFIG = KEY.parent/'audio.bin'
    pilot_logs.LOGS = HOME/'build/logs'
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
