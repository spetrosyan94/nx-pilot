from pathlib import Path
import sys
from PySide6.QtCore import QProcess, Qt, QTimer
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (QApplication, QWidget, QLabel, QPushButton,
                               QGridLayout, QFileDialog, QMessageBox, QVBoxLayout, QLayout)


class Pilot(QWidget):
    def __init__(self, version, home, key):
        super().__init__()
        self.key = key
        self.setWindowTitle('NX Pilot')
        self.setFixedWidth(720)
        self.setStyleSheet("""
            QWidget {background:#09192f;color:#d5e1ec;font-size:14px}
            QLabel#hint {color:#ffe8be;font-weight:600}
            QLabel#version {color:#95aac1;font-size:12px}
            QPushButton {background:#142c46;color:#e1edf5;border:1px solid #29435d;
                         padding:10px;border-radius:9px;font-weight:500}
            QPushButton:hover {background:#203f5b}
            QPushButton#usb, QPushButton#wifi {padding:15px;font-size:16px;font-weight:bold}
            QPushButton#usb {background:#ff802f;color:#09192f;border:none}
            QPushButton#usb:hover {background:#ff9954}
            QPushButton#wifi {background:#102f39;color:#67e1c7;border:1px solid #368a80}
            QPushButton#wifi:hover {background:#194648}
            QPushButton#more {background:transparent;color:#b2c6dc;border:none;padding:5px}
            QPushButton#more:hover {color:#ffe8be}
            QPushButton:focus {border:2px solid #ffe8be}
            QPushButton:disabled, QPushButton#usb:disabled, QPushButton#wifi:disabled
                {background:#152940;color:#8399b1;border:1px solid #20344c}
        """)
        layout = QVBoxLayout(self)
        layout.setSizeConstraint(QLayout.SetFixedSize)
        layout.setContentsMargins(0,0,0,0)
        layout.setSpacing(0)
        self.screen = QLabel()
        self.screen.setAlignment(Qt.AlignCenter)
        self.screen.setFixedSize(720,288)
        assets = Path(sys._MEIPASS) if getattr(sys,'frozen',False) else Path(__file__).resolve().parents[1]/'docs'
        self.cover = QPixmap(str(assets/'cover.png'))
        self.screen.setPixmap(self.cover.scaledToWidth(1440,Qt.SmoothTransformation))
        self.screen.setScaledContents(True)
        layout.addWidget(self.screen)
        self.buttons = QWidget()
        layout.addWidget(self.buttons)
        grid = QGridLayout(self.buttons)
        grid.setContentsMargins(32,6,32,18)
        grid.setHorizontalSpacing(14)
        grid.setVerticalSpacing(14)
        for i, (text, cmd, style) in enumerate([
                ('Install / Update NX Pilot', 'install-module', 'usb'),
                ('Show Switch screen', 'preview', 'wifi')]):
            button = QPushButton(text)
            button.setObjectName(style)
            if cmd == 'preview':
                button.setCheckable(True)
                button.toggled.connect(self.toggle_preview)
            else:
                button.clicked.connect(lambda checked=False, action=cmd: self.start(action))
            grid.addWidget(button,1,i)
            grid.setColumnStretch(i,1)
        self.preview_button = button
        self.timer = QTimer(self)
        self.timer.setInterval(2000)
        self.timer.timeout.connect(self.request_frame)
        self.reader = QProcess(self)
        self.reader.finished.connect(self.show_frame)
        self.reader.errorOccurred.connect(self.reader_error)
        self.status = QLabel('Ready to connect  ·  Enable NX Pilot in Sysmodules and join the same Wi-Fi.'
                             if key.exists() else 'Connect your Switch via USB and open DBI → Run MTP responder.')
        self.status.setObjectName('hint')
        self.status.setWordWrap(True)
        self.status.setAlignment(Qt.AlignCenter)
        self.status.setTextFormat(Qt.PlainText)
        self.status.setTextInteractionFlags(Qt.TextSelectableByMouse)
        grid.addWidget(self.status,0,0,1,2)
        more = QPushButton('▸  Advanced settings')
        more.setObjectName('more')
        more.setCheckable(True)
        grid.addWidget(more,2,0,Qt.AlignLeft)
        label = QLabel('Desktop   /   v'+version)
        label.setObjectName('version')
        grid.addWidget(label,2,1,Qt.AlignRight)
        panel = QWidget()
        tools = QGridLayout(panel)
        tools.setContentsMargins(0,0,0,0)
        for i,(text,cmd) in enumerate([('Install on microSD','install-sd'),
                ('Import pair.bin','import-pair'),('Console info','info'),
                ('Remove NX Pilot from Switch…','remove-switch'),
                ('Return to Joy-Con','handoff'),('Restart Switch…','reboot')]):
            button = QPushButton(text)
            button.clicked.connect(lambda checked=False, action=cmd: self.start(action))
            tools.addWidget(button,i//2,i%2)
            if cmd == 'import-pair':
                self.import_button = button
                button.setEnabled(not key.exists())
        grid.addWidget(panel,3,0,1,2)
        panel.hide()
        more.toggled.connect(panel.setVisible)
        more.toggled.connect(lambda open_: more.setText(('▾' if open_ else '▸')+'  Advanced settings'))
        self.proc = QProcess(self)
        self.proc.setProcessChannelMode(QProcess.MergedChannels)
        self.proc.finished.connect(self.done)
        self.proc.errorOccurred.connect(self.failed)

    def toggle_preview(self, enabled):
        if enabled and not self.key.is_file():
            self.preview_button.setChecked(False)
            self.status.setText('Install NX Pilot or import your existing pair.bin first.')
            return
        self.preview_button.setText('Hide Switch screen' if enabled else 'Show Switch screen')
        if enabled:
            self.status.setText('Connecting to Switch…')
            self.timer.start()
            self.request_frame()
        else:
            self.timer.stop()
            if self.reader.state() != QProcess.NotRunning:
                self.reader.kill()
                self.reader.waitForFinished(1000)
            self.screen.setFixedHeight(288)
            self.screen.setPixmap(self.cover)
            self.status.setText('Screen preview off')

    def request_frame(self):
        if self.timer.isActive() and self.reader.state() == QProcess.NotRunning:
            args = ['preview-frame']
            if not getattr(sys,'frozen',False):
                args.insert(0,str(Path(__file__).with_name('client.py')))
            self.reader.start(sys.executable,args)

    def reader_error(self, error):
        if error == QProcess.FailedToStart:
            self.preview_button.setChecked(False)
            self.status.setText(self.reader.errorString())

    def show_frame(self, code, state):
        data = self.reader.readAllStandardOutput()
        self.reader.readAllStandardError()
        if not self.timer.isActive():
            return
        frame = QPixmap()
        if code or state != QProcess.NormalExit or not frame.loadFromData(data):
            self.preview_button.setChecked(False)
            self.status.setText('Preview unavailable. Check Wi-Fi and Sysmodules → Dynamic → NX Pilot.')
            return
        self.screen.setFixedHeight(405)
        self.screen.setPixmap(frame)
        self.status.setText('Connected  ·  Screen updates every 2 seconds')

    def start(self, cmd):
        self.preview_button.setChecked(False)
        if self.proc.state() != QProcess.NotRunning:
            return
        args = [cmd]
        if cmd in ('install-module','remove-switch'):
            remove = cmd == 'remove-switch'
            message = ('Remove the module, overlay, Auto Start and NX Pilot settings from the Switch? '
                       'The computer keeps its key and a private backup.' if remove else
                       'Install or update the module and overlay? Your pairing and settings are preserved.')
            message += '\n\nStop NX Pilot in Sysmodules, close the overlay and start DBI → Run MTP responder.'
            if QMessageBox.question(self, 'Remove NX Pilot' if remove else 'Install / Update NX Pilot',
                                    message, QMessageBox.Yes | QMessageBox.Cancel,
                                    QMessageBox.Cancel) != QMessageBox.Yes:
                return
            if remove:
                args.append('--confirm')
        elif cmd == 'reboot':
            if QMessageBox.question(self, 'Restart Switch',
                    'Restart the paired Switch? Close all applications and finish transfers first. '
                    'You may need to select a boot option or start NX Pilot again.',
                    QMessageBox.Yes | QMessageBox.Cancel, QMessageBox.Cancel) != QMessageBox.Yes:
                return
            args.append('--confirm')
        elif cmd == 'install-sd':
            root = QFileDialog.getExistingDirectory(self,'Choose Switch microSD root')
            if not root:
                return
            args.append(root)
        elif cmd == 'import-pair':
            file, _ = QFileDialog.getOpenFileName(self,'Import existing key','','Pair (pair.bin)')
            if not file:
                return
            args.append(file)
        elif cmd in ('info','screen','find') and not self.key.exists():
            self.status.setText('Install NX Pilot or import your existing pair.bin first.')
            return
        if not getattr(sys,'frozen',False):
            args.insert(0,str(Path(__file__).with_name('client.py')))
        self.cmd = cmd
        self.buttons.setEnabled(False)
        self.status.setText('Working…')
        self.proc.start(sys.executable,args)

    def failed(self, error):
        if error == QProcess.FailedToStart:
            self.buttons.setEnabled(True)
            self.status.setText(self.proc.errorString())

    def done(self, code, state):
        self.buttons.setEnabled(True)
        self.import_button.setEnabled(not self.key.exists())
        text = bytes(self.proc.readAllStandardOutput()).decode('utf8','replace').strip()
        if state != QProcess.NormalExit:
            code = 1
        if not code and self.cmd.startswith('install'):
            text = text.splitlines()[-1]
        self.status.setText(text or ('Command failed' if code else 'Done'))

    def closeEvent(self, event):
        if self.proc.state() != QProcess.NotRunning:
            event.ignore()
            self.status.setText('Wait for the current operation to finish.')
        else:
            self.preview_button.setChecked(False)
            event.accept()


def launch(*args):
    app = QApplication(sys.argv)
    window = Pilot(*args)
    window.show()
    sys.exit(app.exec())
