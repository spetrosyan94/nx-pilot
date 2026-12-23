import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
from autotest import control


class CaptureTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which('cc'), 'C compiler required')
    def test_module(self):
        with tempfile.TemporaryDirectory() as tmp:
            exe = Path(tmp)/'capture'
            subprocess.run(['cc', '-std=c11', '-Wall', '-Werror',
                            str(Path(__file__).with_name('capture.c')), '-o', exe], check=True)
            subprocess.run([str(exe)], check=True)

    def test_error_details(self):
        for details, suffix in [(b'', 'active 0000000000000001'),
                                (struct.pack('<III', 1, 0, 0), 'stage capsscInitialize, attempts 0, last timeout 0 ms'),
                                (struct.pack('<III', 2, 3, 1000), 'stage JPEG capture, attempts 3, last timeout 1000 ms')]:
            with self.subTest(details=details), patch.object(control, 'AESGCM') as aes:
                aes.return_value.encrypt.return_value = bytes(26)
                aes.return_value.decrypt.return_value = struct.pack('<IQ', 0xdcce, 1) + details
                sock = Mock()
                sock.recv.side_effect = [bytes(12), struct.pack('<I', 28+len(details)), bytes(28+len(details))]
                with self.assertRaisesRegex(RuntimeError, 'command 1 failed 0xdcce.*' + suffix + '$'):
                    control.exchange(sock, bytes(64), 1)
                sock.sendall.assert_called_once()
