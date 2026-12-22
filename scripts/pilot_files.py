"""DBI transfers for the Pilot overlay and audio endpoint only."""
from contextlib import contextmanager, closing
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import os

from o2n_card import CardError
from pilot_ftp import FtpLogs
from pilot_logs import transfer_preference

OVERLAY = '/switch/.overlays/nx-pilot.ovl'
ENDPOINT = '/config/nx-pilot-audio.bin'
BACKUPS = Path(__file__).resolve().parents[1]/'build/display/backup'


class PilotFTP(FtpLogs):
    root_check = '/switch/.overlays'

    def create(self, path, data):
        if path not in (OVERLAY, ENDPOINT) or not data:
            raise CardError('Unsupported Pilot file')
        self._upload(path, data, None)

    def _upload(self, path, data, old):
        part = path+'.part'
        backup = path+'.prev'
        self.entries.clear()
        if self.exists(part) or (old is not None and self.exists(backup)):
            raise CardError('Check interrupted transfer (.part or .prev)')
        if self.exists(path) != (old is not None):
            raise CardError('Unexpected destination')
        self.ftp.storbinary('STOR '+self.prefix+part, BytesIO(data))
        self.entries.clear()
        if self.read(part) != data:
            raise CardError('FTP staging readback failed')
        def move(src, dst):
            self.entries.clear()
            if self.exists(dst):
                raise CardError('Destination already exists')
            self.ftp.rename(self.prefix+src, self.prefix+dst)
            self.entries.clear()
        if old is not None:
            self.entries.clear()
            if self.read(path) != old:
                raise CardError('Overlay changed during upload')
            move(path, backup)
        try:
            move(part, path)
            if self.read(path) != data:
                raise CardError('FTP final readback failed')
        except Exception:
            self.entries.clear()
            if old is not None and not self.exists(path) and self.read(backup)==old:
                move(backup, path)
            raise
        if old is not None and self.read(backup)==old:
            self.ftp.delete(self.prefix+backup)
            self.entries.clear()


@contextmanager
def session(port):
    from autotest.stage_module import DbiCard
    with closing(PilotFTP(port) if port is not None else DbiCard()) as card:
        if port is not None and transfer_preference(card) != 'ftp':
            raise CardError('Select FTP in Transfer first')
        yield card


def create(card, path, data):
    from autotest.stage_module import add
    if path not in (OVERLAY, ENDPOINT):
        raise CardError('Unsupported Pilot file')
    if isinstance(card, PilotFTP):
        card.create(path, data)
    else:
        add(card, path, data)


def install(card, data, replace=False):
    def valid(blob):
        return blob[16:20]==b'NRO0' and b'sdmc:/config/nx-pilot-screen-off.flag' in blob
    if not valid(data) or not card.is_dir('/switch/.overlays'):
        raise CardError('Invalid overlay or missing overlay folder')
    if not card.exists(OVERLAY):
        create(card, OVERLAY, data)
    else:
        old = card.read(OVERLAY)
        if old == data:
            return
        if not replace or not old or not valid(old):
            raise CardError('Check existing Pilot overlay before using --replace')
        BACKUPS.mkdir(parents=True,exist_ok=True)
        backup = BACKUPS/(sha256(old).hexdigest()+'.ovl')
        if not backup.exists():
            with backup.open('xb') as f:
                f.write(old)
                f.flush()
                os.fsync(f.fileno())
        if backup.read_bytes()!=old:
            raise CardError('Local rollback copy mismatch')
        if isinstance(card, PilotFTP):
            card._upload(OVERLAY, data, old)
        else:
            card.cache.clear()
            if card.read(OVERLAY)!=old:
                raise CardError('Overlay changed during backup')
            card.op(0x100b,card.lookup(OVERLAY)[0],0)
            card.cache.clear()
            try:
                create(card, OVERLAY, data)
            except Exception:
                card.cache.clear()
                if not card.exists(OVERLAY):
                    create(card, OVERLAY, old)
                raise
    if card.read(OVERLAY)!=data:
        raise CardError('Overlay readback failed')


def main():
    import argparse
    from autotest.stage_module import DISPLAY_BIN
    parser = argparse.ArgumentParser()
    parser.add_argument('--ftp-port', type=int)
    parser.add_argument('--replace', action='store_true')
    args = parser.parse_args()
    with session(args.ftp_port) as card:
        install(card, DISPLAY_BIN.read_bytes(), args.replace)
        print('Verified NX Pilot overlay')


if __name__ == '__main__':
    main()
