"""Offscreen preview checks with generated frames, without console access."""
import os
import sys
import tempfile
from pathlib import Path
from unittest.mock import Mock, patch

os.environ['QT_QPA_PLATFORM'] = 'offscreen'
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QMessageBox
from PySide6.QtCore import QProcess, QTimer
from languages import result_message
from window import Pilot
from pairing import FAILED, MISSING, RELEASES, SYSMODULES

app = QApplication([])
with tempfile.TemporaryDirectory() as folder:
    root = Path(folder)
    key = root/'pair.bin'
    inspected = []
    def cancel():
        box = app.activeModalWidget()
        inspected.append((box.button(QMessageBox.Yes).text(), box.defaultButton().text(), box.text()))
        box.reject()
    for paired in (False, True):
        if paired:
            key.write_bytes(bytes(64))
        window = Pilot('test', root, key)
        window.show()
        assert not window.timer.isActive()
        ru, en = window.flags.buttons()
        for button, yes, dismiss, action, condition in (
                (en, 'Yes', 'Cancel', 'Install / Update NX Pilot', 'leave NX Pilot running'),
                (ru, 'Да', 'Отмена', 'Установить / обновить NX Pilot', 'можно оставить включённым')):
            button.click()
            app.processEvents()
            assert window.flags.checkedButton() == button and not button.icon().isNull()
            hint = window.status.text()
            assert 'USB' in hint and ('Wi-Fi' in hint) == paired
            assert ('Sysmodules' in hint) == paired
            if not paired:
                assert action in hint and 'DBI' in hint and 'MTP' in hint
            for command in ('install-module', 'install-sd'):
                args = [command] + (['example card'] if command == 'install-sd' else [])
                proc = Mock()
                proc.arguments.return_value = args
                proc.readAllStandardOutput.return_value = MISSING.encode()
                window.cmd = command
                with patch.object(window,'proc',proc):
                    QTimer.singleShot(0,cancel)
                    window.done(1,QProcess.NormalExit)
                    positive,default,text = inspected.pop()
                    assert default == dismiss and 'WerWolv' in text and '1.3.1' in text
                    proc.start.assert_not_called()
                    with patch.object(window,'confirm',return_value=True):
                        window.done(1,QProcess.NormalExit)
                        proc.start.assert_called_once_with(sys.executable,args+['--with-sysmodules'])
                    proc.arguments.return_value = args+['--with-sysmodules']
                    proc.readAllStandardOutput.return_value = FAILED.encode()
                    window.done(1,QProcess.NormalExit)
                    proc.start.assert_called_once()
                assert window.result == (command, FAILED, True)
                window.refresh_status()
                assert window.status.openExternalLinks()
                assert f'href="{RELEASES}"' in window.status.text()
                assert 'sd:' + SYSMODULES in window.status.text()
                assert ('Повторите' if button == ru else 'retry') in window.status.text()
                window.set_status(hint)
                assert not window.status.openExternalLinks()
            QTimer.singleShot(0, cancel)
            window.start('install-module')
            positive, default, text = inspected.pop()
            assert (positive,default) == (yes,dismiss)
            assert 'DBI' in text and 'USB' in text and 'MTP' in text and yes in text
            assert 'Sysmodules' not in text and (condition in text) == paired
            assert not window.proc.program() and key.is_file() == paired
        if not paired:
            window.close()
    assert window.preview_button.text() == 'Показать экран Switch'
    window.more.click()
    assert 'Дополнительные' in window.more.text()
    QTimer.singleShot(0, cancel)
    window.start('remove-switch')
    assert 'Остановите NX Pilot' in inspected.pop()[2]
    verified = 'Verified NX Pilot 0.9.2. Exit DBI and enable NX Pilot in Sysmodules > Dynamic.'
    assert 'enable NX Pilot' in result_message('install-module', verified, False, 'en')
    assert 'включите NX Pilot' in result_message('install-module', verified, False, 'ru')
    updated = verified.replace('enable', 'restart')
    assert 'restart NX Pilot' in result_message('install-module', updated, False, 'en')
    assert 'перезапустите NX Pilot' in result_message('install-module', updated, False, 'ru')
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
