import hashlib
from pathlib import Path
import struct
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'desktop'))
from pairing import SLOT, install_sd, pair, personalize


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
        with self.assertRaises(ValueError):
            install()
        contents = self.root/'atmosphere/contents'
        contents.mkdir(parents=True)
        overlay = self.root/'switch/.overlays/ovlSysmodules.ovl'
        overlay.parent.mkdir(parents=True)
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
