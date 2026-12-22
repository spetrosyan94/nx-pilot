from pathlib import Path
import sys
from PySide6.QtCore import QProcess, Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (QApplication, QWidget, QLabel, QPushButton,
                               QGridLayout, QFileDialog, QVBoxLayout)


class Pilot(QWidget):
    def __init__(self, version, home, key):
        super().__init__()
        self.key = key
        self.setWindowTitle('NX Pilot  '+version)
        self.setMinimumWidth(620)
        self.setStyleSheet("""
            QWidget {background:#102031;color:#edf6ff;font-size:14px}
            QLabel#title {font-size:26px;font-weight:bold}
            QLabel#screen {background:#07121e;color:#9db6c9;border-radius:12px}
            QPushButton {background:#24425a;padding:12px;border-radius:8px}
            QPushButton#install {background:#69e2c7;color:#09212b;font-weight:bold}
            QPushButton:hover {border:1px solid #69e2c7}
            QPushButton:disabled {background:#192f43;color:#8595a8}
        """)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24,24,24,24)
        layout.setSpacing(14)
        title = QLabel('NX Pilot   /   '+version)
        title.setObjectName('title')
        layout.addWidget(title)
        layout.addWidget(QLabel('1   Connect via USB and open DBI → Run MTP responder.\n'
                               '2   Install the module, exit DBI and enable NX Pilot in Sysmodules.\n'
                               '3   Join the same private Wi-Fi network and choose Find Switch.'))
        self.buttons = QWidget()
        grid = QGridLayout(self.buttons)
        grid.setContentsMargins(0,0,0,0)
        for i,(text,action) in enumerate([
                ('Install via USB','install-module'),('Import pair.bin','import-pair'),
                ('Find Switch','find'),('Console info','info'),('Capture screen','screen'),
                ('Install on microSD','install-sd')]):
            button = QPushButton(text)
            if not i:
                button.setObjectName('install')
            button.clicked.connect(lambda checked=False, cmd=action: self.start(cmd))
            grid.addWidget(button,i//3,i%3)
            if i == 1:
                self.import_button = button
                button.setEnabled(not key.exists())
        layout.addWidget(self.buttons)
        self.screen = QLabel('Switch  /  Screen capture')
        self.screen.setObjectName('screen')
        self.screen.setAlignment(Qt.AlignCenter)
        self.screen.setMinimumSize(560,315)
        layout.addWidget(self.screen)
        self.status = QLabel('Paired locally' if key.exists() else 'Already installed? Import your existing pair.bin.')
        self.status.setWordWrap(True)
        self.status.setTextFormat(Qt.PlainText)
        self.status.setTextInteractionFlags(Qt.TextSelectableByMouse)
        layout.addWidget(self.status)
        self.proc = QProcess(self)
        self.proc.setProcessChannelMode(QProcess.MergedChannels)
        self.proc.finished.connect(self.done)
        self.proc.errorOccurred.connect(self.failed)

    def start(self, cmd):
        args = [cmd]
        if cmd == 'install-sd':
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
        if not code and self.cmd == 'screen' and text:
            self.screen.setPixmap(QPixmap(text.splitlines()[-1]).scaled(560,315,Qt.KeepAspectRatio,Qt.SmoothTransformation))
        self.status.setText(text or ('Command failed' if code else 'Done'))

    def closeEvent(self, event):
        if self.proc.state() != QProcess.NotRunning:
            event.ignore()
            self.status.setText('Wait for the current operation to finish.')
        else:
            event.accept()


def launch(*args):
    app = QApplication(sys.argv)
    window = Pilot(*args)
    window.show()
    sys.exit(app.exec())
