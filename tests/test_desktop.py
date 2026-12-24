import hashlib
import json
from pathlib import Path
import struct
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'desktop'))
from pairing import MISSING, SYSMODULES, SLOT, install_sd, pair, personalize


class DesktopTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.key = self.root/'local/pair.bin'
        self.template = bytearray(256)
        self.template[:4] = b'NSO0'
        struct.pack_into('<III',self.template,32,256,0,64)
        self.template[192:224] = hashlib.sha256(SLOT).digest()
        self.template.extend(SLOT)

    def test_pair_reused(self):
        first = pair(self.key)
        self.assertEqual(len(first),64)
        self.assertEqual(first,pair(self.key))
        self.assertNotEqual(first,pair(self.root/'other'))

    def test_personalize(self):
        key = pair(self.key)
        data = personalize(self.template,key)
        self.assertEqual(data[256:],key)
        self.assertEqual(data[192:224],hashlib.sha256(key).digest())
        for invalid in [data,self.template+SLOT,self.template[:-1]]:
            with self.assertRaises(ValueError):
                personalize(invalid,key)
        for invalid in [b'', SLOT]:
            with self.assertRaises(ValueError):
                personalize(self.template,invalid)

    def test_new_card_only(self):
        def install():
            install_sd(self.root,'test',b'{}',self.template,self.key,b"display")
        with self.assertRaisesRegex(ValueError, 'microSD root'):
            install()
        contents = self.root/'atmosphere/contents'
        contents.mkdir(parents=True)
        overlay = self.root/'switch/.overlays/ovlSysmodules.ovl'
        overlay.parent.mkdir(parents=True)
        with self.assertRaises(ValueError) as error:
            install()
        self.assertEqual(str(error.exception), MISSING)
        self.assertFalse(self.key.exists())
        overlay.touch()
        display = overlay.with_name("nx-pilot.ovl")
        display.write_bytes(b"old")
        with self.assertRaises(FileExistsError):
            install()
        self.assertFalse(self.key.exists())
        display.unlink()
        install()
        self.assertEqual(display.read_bytes(), b"display")
        target = contents/'test/exefs.nsp'
        self.assertEqual(target.read_bytes(),personalize(self.template,self.key.read_bytes()))
        target.write_bytes(b'original')
        with self.assertRaises(FileExistsError):
            install()
        self.assertEqual(target.read_bytes(),b'original')

    def test_portable_interfaces(self):
        sys.path.insert(0,str(ROOT/'scripts'))
        from autotest import control
        ps = Mock()
        ps.net_if_stats.return_value = {'wifi': Mock(isup=True)}
        ps.net_if_addrs.return_value = {'wifi': [
            Mock(family=control.socket.AF_INET,address=ip,netmask='255.255.255.0')
            for ip in ['192.168.1.8','203.0.113.1','127.0.0.1']]}
        with patch.dict(sys.modules,psutil=ps), patch.object(sys,'platform','win32'):
            self.assertEqual([ip for ip,_ in control.interfaces()],['192.168.1.8'])


class MaintenanceTests(unittest.TestCase):
    def setUp(self):
        sys.path[:0] = [str(ROOT/'scripts'), str(ROOT/'scripts/autotest')]
        import maintenance as m
        self.m = m
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.key = Path(tmp.name)/'pair.bin'
        self.backups = Path(tmp.name)/'backups'
        self.files = {'/switch/.overlays/ovlSysmodules.ovl':b'other', m.BASE:None,
                      m.MODULE:b'PFS0'+pair(self.key), m.META:m.stage.META,
                      m.FLAGS:None,m.BOOT:b'',m.PREFS[0]:b'NX Pilot 1\n'}
        self.card = Mock()
        self.card.exists.side_effect = self.files.__contains__
        self.card.is_dir.side_effect = lambda p: p=='/atmosphere/contents' or (p in self.files and self.files[p] is None)
        self.card.list.side_effect = lambda path: [p for p in self.files if p.startswith(path+'/')]
        self.card.lookup.side_effect = lambda p: (p,)
        self.card.size.side_effect = lambda p: len(self.files[p])
        self.card.read.side_effect = self.files.__getitem__
        self.card.op.side_effect = lambda op,p,fmt: self.files.pop(p)
        self.display = bytes(16)+b'NRO0sdmc:/config/nx-pilot-screen-off.flag 1.0'
        self.files[m.stage.OVERLAY] = self.display+b'old'
        self.package = (b'PFS0NX Pilot 1.0',self.display,'1.0')

    def apply(self, fail=False):
        m = self.m
        def add(card,p,data=None):
            if fail and p==m.MODULE and data.endswith(b'new'):
                raise IOError('transfer error')
            self.assertNotIn(p,self.files)
            self.files[p] = data
        with patch.object(m.stage,'add',add), patch.object(m,'personalize',lambda _,k:b'PFS0'+k+b'new'):
            m.maintain(self.card,self.key,self.backups,self.package)

    def test_missing_sysmodules_or_directory(self):
        for directory in (False, True):
            self.files.pop(SYSMODULES, None)
            if directory:
                self.files[SYSMODULES] = None
            before = self.files.copy()
            with self.assertRaises(ValueError) as error:
                self.apply()
            self.assertEqual(str(error.exception), MISSING)
            self.assertEqual(self.files, before)
            self.assertFalse(self.backups.exists())
        self.package = (b'bad', self.display, '1.0')
        with self.assertRaisesRegex(ValueError, 'Invalid NX Pilot package'):
            self.apply()

    def test_activation_hint_uses_card_even_with_saved_key(self):
        del self.files[self.m.MODULE]
        with patch('builtins.print') as output:
            self.apply()
            output.assert_called_with('Verified NX Pilot 1.0. Exit DBI and enable NX Pilot in Sysmodules > Dynamic.')
            self.apply()
            output.assert_called_with('Verified NX Pilot 1.0. Exit DBI and restart NX Pilot in Sysmodules > Dynamic.')

    def test_update_then_remove(self):
        m = self.m
        old = self.files.copy()
        self.apply()
        self.assertEqual(self.files[m.MODULE],old[m.MODULE]+b'new')
        self.assertEqual(self.files[m.stage.OVERLAY],self.display)
        self.assertEqual(self.files[m.PREFS[0]],old[m.PREFS[0]])
        self.assertIn(m.BOOT,self.files)
        self.assertEqual(next(self.backups.rglob('exefs.nsp')).read_bytes(),old[m.MODULE])
        self.apply()
        self.assertEqual(len(list(self.backups.iterdir())),1)
        m.maintain(self.card,self.key,self.backups)
        self.assertEqual(self.files,{'/switch/.overlays/ovlSysmodules.ovl':b'other'})
        self.assertTrue(self.key.exists())

    def test_repair_duplicate_version(self):
        m = self.m
        self.apply()
        self.files[m.META] = json.dumps(dict(name='NX Pilot 1.0', tid=m.stage.TID,
                                            version='1.0', requires_reboot=False)).encode()
        self.card.op.reset_mock()
        self.apply()
        self.card.op.assert_called_once_with(0x100b,m.META,0)
        meta = json.loads(self.files[m.META])
        self.assertEqual(meta['name'], 'NX Pilot')
        self.assertEqual(meta['version'], '1.0')

    def test_wrong_pair(self):
        self.key.write_bytes(b'x'*64)
        with self.assertRaises(ValueError):
            self.apply()
        self.card.op.assert_not_called()

    def test_failed_update_restores_files(self):
        old = self.files.copy()
        with self.assertRaises(RuntimeError):
            self.apply(True)
        self.assertEqual(self.files,old)

    def test_preserve_unknown_file(self):
        path = self.m.BASE+'/personal'
        self.files[path] = b'other'
        self.m.maintain(self.card,self.key,self.backups)
        self.assertIn(path,self.files)
        self.assertIn(self.m.BASE,self.files)
