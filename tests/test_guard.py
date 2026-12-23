"""Run the module's real guard loop with a stalled main thread and mock HDLS."""
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path


@unittest.skipUnless(shutil.which('cc'), 'C compiler required')
class ControllerGuardTest(unittest.TestCase):
    def test_blocked_main(self):
        root = Path(__file__).resolve().parents[1]
        source = (root/'scripts/autotest/bridge.c').read_text()
        guard = source[source.index('static bool pad_attached'):source.index('static void start_guard')]
        with tempfile.TemporaryDirectory() as tmp:
            exe = Path(tmp)/'guard'
            harness = Path(__file__).with_name('guard.c').read_text()
            subprocess.run(['cc', '-std=c11', '-pthread', '-Wall', '-Werror', '-o', exe, '-xc', '-'],
                           input=harness.replace('/* guard implementation */', guard), text=True, check=True)
            subprocess.run([exe], timeout=5, check=True)
