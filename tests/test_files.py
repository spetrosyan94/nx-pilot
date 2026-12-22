from hashlib import sha256
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from test_ftp import Server
import pilot_files as pf

IMAGE = bytes(16)+b'NRO0'+b'sdmc:/config/nx-pilot-screen-off.flag'


class UploadServer(Server):
    truncate = False
    interrupt = False

    def cwd(self, path):
        if path != pf.PilotFTP.root_check:
            raise AssertionError(path)

    def retrlines(self, cmd, send):
        base = cmd.removeprefix('LIST ').rstrip('/')+'/'
        children = {}
        for name, data in self.data.items():
            if name.startswith(base):
                child, slash, _ = name[len(base):].partition('/')
                children[child] = ('d' if slash else '-', len(data))
        for name,(kind,size) in children.items():
            send(f'{kind}rw 1 test group {size} Jan 01 00:00 {name}')

    def retrbinary(self, cmd, write, blocksize):
        write(self.data[cmd.removeprefix("RETR ")])

    def storbinary(self, cmd, source):
        data = source.read()
        self.data[cmd.removeprefix('STOR ')] = data[:-1] if self.truncate else data

    def rename(self, src, dst):
        if self.interrupt and src.endswith('.part'):
            raise OSError('rename failed')
        self.data[dst] = self.data.pop(src)

    def delete(self, path):
        del self.data[path]


class FileUpdates(unittest.TestCase):
    def setUp(self):
        self.server = UploadServer()
        self.server.data[pf.OVERLAY] = IMAGE
        tmp = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(patch.object(pf,'BACKUPS',Path(tmp)))
        self.enterContext(patch('pilot_ftp.connect',return_value=self.server))
        self.card = self.enterContext(pf.session(5000))

    def test_verified_upgrade(self):
        pf.install(self.card, IMAGE+b'2', True)
        self.assertEqual(self.card.read(pf.OVERLAY),IMAGE+b'2')
        self.assertEqual((pf.BACKUPS/(sha256(IMAGE).hexdigest()+'.ovl')).read_bytes(),IMAGE)
        self.assertFalse(self.card.exists(pf.OVERLAY+'.prev'))

    def test_unchanged_and_missing_consent(self):
        pf.install(self.card, IMAGE)
        with self.assertRaises(pf.CardError):
            pf.install(self.card, IMAGE+b'2')
        self.assertEqual(self.card.read(pf.OVERLAY),IMAGE)

    def test_partial(self):
        self.server.truncate=True
        with self.assertRaises(pf.CardError):
            pf.install(self.card, IMAGE+b'2', True)
        self.assertEqual(self.card.read(pf.OVERLAY),IMAGE)

    def test_rollback(self):
        self.server.interrupt=True
        with self.assertRaises(OSError):
            pf.install(self.card, IMAGE+b'2', True)
        self.assertEqual(self.card.read(pf.OVERLAY),IMAGE)

    def test_endpoint_and_paths(self):
        self.card.create(pf.ENDPOINT,b'NPA1'+bytes(12))
        with self.assertRaises(pf.CardError):
            self.card.create(pf.ENDPOINT,b'replace')
        with self.assertRaises(pf.CardError):
            self.card.create('/other',IMAGE)

    def test_requires_ftp_selection(self):
        self.server.data.clear()
        with self.assertRaises(pf.CardError), pf.session(5000):
            self.fail('unexpected FTP write access')
