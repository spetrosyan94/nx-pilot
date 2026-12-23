"""Offscreen preview checks with generated frames, without console access."""
import os
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

os.environ['QT_QPA_PLATFORM'] = 'offscreen'
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QMessageBox
from PySide6.QtCore import QTimer
from languages import result_message
from window import Pilot

app = QApplication([])
with tempfile.TemporaryDirectory() as folder:
    root = Path(folder)
    key = root/'pair.bin'
    key.touch()
    window = Pilot('test', root, key)
    window.show()
    assert not window.timer.isActive()
    ru, en = window.flags.buttons()
    for button in (en, ru):
        button.click()
        assert window.flags.checkedButton() == button and not button.icon().isNull()
    assert window.preview_button.text() == 'Показать экран Switch'
    assert 'Включите' in window.status.text()
    window.more.click()
    assert 'Дополнительные' in window.more.text()
    inspected = []
    def cancel():
        box = app.activeModalWidget()
        inspected.append((box.button(QMessageBox.Yes).text(), box.defaultButton().text(), box.text()))
        box.reject()
    QTimer.singleShot(0, cancel)
    window.start('reboot')
    assert inspected[0][:2] == ('Да', 'Отмена')
    assert 'сопряжённую' in inspected[0][2]
    assert 'Заряд 52%' in result_message('info', '{"title":"0","battery":52}', False, 'ru')
    assert 'установлен' in result_message('install-module', 'Verified NX Pilot 0.8.5. Exit DBI and restart NX Pilot in Sysmodules > Dynamic.', False, 'ru')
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
        en.click()
        assert window.preview_button.text() == 'Hide Switch screen'
        assert window.timer.isActive() and 'Connected' in window.status.text()
        ru.click()
        assert 'Подключено' in window.status.text()
        window.preview_button.click()
        assert not window.timer.isActive() and window.screen.height() == 288
        QTest.qWait(2100)
        assert len(received) == 2
        worker.write_text('raise SystemExit(1)')
        window.preview_button.click()
        QTest.qWait(900)
        assert not window.timer.isActive() and not window.preview_button.isChecked()
    window.close()
    restored = Pilot('test', root, key)
    assert restored.language == 'ru' and restored.flags.buttons()[0].isChecked()
    restored.close()
print('Preview timer, stop and disconnect passed')
