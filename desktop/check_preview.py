"""Offscreen preview checks with generated frames, without console access."""
import os
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

os.environ['QT_QPA_PLATFORM'] = 'offscreen'
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication
from window import Pilot

app = QApplication([])
with tempfile.TemporaryDirectory() as folder:
    root = Path(folder)
    key = root/'pair.bin'
    key.touch()
    window = Pilot('test', root, key)
    window.show()
    assert not window.timer.isActive()
    frame = window.cover.scaled(320,180)
    assert frame.save(str(root/'test.jpg'))
    worker = root/'client.py'
    worker.write_text("import sys,pathlib;sys.stdout.buffer.write(pathlib.Path(__file__).with_name('test.jpg').read_bytes())")
    received = []
    window.reader.finished.connect(lambda *args: received.append(True))
    with patch('window.__file__',str(root/'window.py')):
        window.preview_button.click()
        assert window.timer.interval() == 2000
        QTest.qWait(3200)
        assert len(received) == 2 and window.screen.height() == 405
        window.preview_button.click()
        assert not window.timer.isActive() and window.screen.height() == 288
        QTest.qWait(2100)
        assert len(received) == 2
        worker.write_text('raise SystemExit(1)')
        window.preview_button.click()
        QTest.qWait(900)
        assert not window.timer.isActive() and not window.preview_button.isChecked()
    window.close()
print('Preview timer, stop and disconnect passed')
