from pathlib import Path
import sys
from math import sin, cos, pi
from pairing import FAILED, MISSING, RELEASES
from languages import translate, result_message
from PySide6.QtCore import QProcess, Qt, QTimer, QLocale, QSettings, QPointF, QSize
from PySide6.QtGui import QPixmap, QPainter, QColor, QIcon, QPolygonF
from PySide6.QtWidgets import (QApplication, QWidget, QLabel, QPushButton,
                               QGridLayout, QButtonGroup, QHBoxLayout, QFileDialog, QMessageBox, QVBoxLayout, QLayout)


def flag(code):
    # Draw both flags at high resolution, including on systems without emoji flags.
    image = QPixmap(260, 156)
    image.fill(Qt.white)
    painter = QPainter(image)
    if code == 'ru':
        painter.fillRect(0, 52, 260, 52, QColor('#0039a6'))
        painter.fillRect(0, 104, 260, 52, QColor('#d52b1e'))
    else:
        for row in range(0, 13, 2):
            painter.fillRect(0, 12*row, 260, 12, QColor('#b22234'))
        painter.fillRect(0, 0, 104, 84, QColor('#3c3b6e'))
        painter.setBrush(Qt.white)
        painter.setPen(Qt.NoPen)
        for row in range(9):
            for col in range(6-row%2):
                x, y = (2*col+1+row%2)*104/12, (row+1)*8.4
                painter.drawPolygon(QPolygonF([
                    QPointF(x+r*sin(i*pi/5), y-r*cos(i*pi/5))
                    for i,r in enumerate([4.2,1.7]*5)]))
    painter.end()
    return QIcon(image)


class Pilot(QWidget):
    def __init__(self, version, home, key):
        super().__init__()
        self.key = key
        self.settings = QSettings(str(home/'desktop.ini'), QSettings.IniFormat)
        default = 'ru' if QLocale.system().language() == QLocale.Russian else 'en'
        self.language = self.settings.value('language', default)
        if self.language not in ('ru', 'en'):
            self.language = default
        self.flags = QButtonGroup(self)
        self.labels = {}
        self.result = None
        self.setWindowTitle('NX Pilot')
        self.setFixedWidth(720)
        self.setStyleSheet("""
            QWidget {background:#09192f;color:#d5e1ec;font-size:14px}
            QLabel#hint {color:#ffe8be;font-weight:600}
            QLabel#version {color:#95aac1;font-size:12px}
            QPushButton {background:#142c46;color:#e1edf5;border:1px solid #29435d;
                         padding:10px;border-radius:9px;font-weight:500}
            QPushButton#flag {background:transparent;border:1px solid transparent;padding:0;border-radius:5px}
            QPushButton#flag:hover {background:#29435d}
            QPushButton#flag:checked {border-color:#67e1c7}
            QPushButton#flag:focus {border-color:#ffe8be}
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
            self.labels[button] = text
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
        self.status = QLabel()
        self.set_status(
            'Use USB to install or update NX Pilot. If already installed, enable it in Sysmodules → Dynamic and connect both devices to the same Wi-Fi network.'
            if key.is_file() else
            'Connect your Switch via USB. In DBI, select Run MTP responder.\nThen click Install / Update NX Pilot.')
        self.status.setObjectName('hint')
        self.status.setWordWrap(True)
        self.status.setAlignment(Qt.AlignCenter)
        grid.addWidget(self.status,0,0,1,2)
        self.more = more = QPushButton()
        more.setObjectName('more')
        more.setCheckable(True)
        grid.addWidget(more,2,0,Qt.AlignLeft)
        label = QLabel('Desktop   /   v'+version)
        label.setObjectName('version')
        footer = QHBoxLayout()
        footer.addStretch()
        footer.addWidget(label)
        footer.addSpacing(8)
        footer.setSpacing(4)
        for code, name in [('ru','Русский'), ('en','English')]:
            button = QPushButton()
            button.setObjectName('flag')
            button.setAccessibleName(name)
            button.setToolTip(name)
            button.setIcon(flag(code))
            button.setIconSize(QSize(25,15))
            button.setFixedSize(35,27)
            button.setCheckable(True)
            self.flags.addButton(button)
            button.setChecked(code == self.language)
            button.clicked.connect(lambda checked, lang=code: self.change_language(lang))
            footer.addWidget(button)
        grid.addLayout(footer,2,1)
        panel = QWidget()
        tools = QGridLayout(panel)
        tools.setContentsMargins(0,0,0,0)
        for i,(text,cmd) in enumerate([('Install on microSD','install-sd'),
                ('Import pair.bin','import-pair'),('Console info','info'),
                ('Remove NX Pilot from Switch…','remove-switch'),
                ('Return to Joy-Con','handoff'),('Restart Switch…','reboot')]):
            button = QPushButton(text)
            self.labels[button] = text
            button.clicked.connect(lambda checked=False, action=cmd: self.start(action))
            tools.addWidget(button,i//2,i%2)
            if cmd == 'import-pair':
                self.import_button = button
                button.setEnabled(not key.exists())
        grid.addWidget(panel,3,0,1,2)
        panel.hide()
        more.toggled.connect(panel.setVisible)
        more.toggled.connect(self.refresh_labels)
        self.refresh_labels()
        self.proc = QProcess(self)
        self.proc.setProcessChannelMode(QProcess.MergedChannels)
        self.proc.finished.connect(self.done)
        self.proc.errorOccurred.connect(self.failed)

    def local(self, text):
        return translate(text, self.language)

    def set_status(self, text):
        self.result = None
        self.message = text
        self.refresh_status()

    def refresh_status(self):
        # Only the built-in installation hint may contain an active link.
        missing = bool(self.result and self.result[0] in ('install-module', 'install-sd')
                       and self.result[1] in (MISSING, FAILED) and self.result[2])
        self.status.setTextFormat(Qt.RichText if missing else Qt.PlainText)
        self.status.setOpenExternalLinks(missing)
        self.status.setTextInteractionFlags(Qt.TextBrowserInteraction if missing else Qt.TextSelectableByMouse)
        text = result_message(*self.result, self.language) if self.result else self.local(self.message)
        if missing:
            text = text.replace(RELEASES, f'<a style="color:#67e1c7" href="{RELEASES}">GitHub</a>')
        self.status.setText(text)

    def change_language(self, language):
        self.language = language
        self.settings.setValue('language', self.language)
        self.settings.sync()
        self.refresh_labels()

    def refresh_labels(self):
        for button, text in self.labels.items():
            button.setText(self.local(text))
        if self.preview_button.isChecked():
            self.preview_button.setText(self.local('Hide Switch screen'))
        self.more.setText(('▾  ' if self.more.isChecked() else '▸  ') + self.local('Advanced settings'))
        self.refresh_status()

    def confirm(self, title, message):
        box = QMessageBox(QMessageBox.Question, self.local(title),
                          '\n\n'.join(self.local(part) for part in message.split('\n\n')),
                          QMessageBox.Yes | QMessageBox.Cancel, self)
        box.button(QMessageBox.Yes).setText(self.local('Yes'))
        box.button(QMessageBox.Cancel).setText(self.local('Cancel'))
        box.setDefaultButton(QMessageBox.Cancel)
        return box.exec() == QMessageBox.Yes

    def toggle_preview(self, enabled):
        if enabled and not self.key.is_file():
            self.preview_button.setChecked(False)
            self.set_status('Install NX Pilot or import your existing pair.bin first.')
            return
        self.refresh_labels()
        if enabled:
            self.set_status('Connecting to Switch…')
            self.timer.start()
            self.request_frame()
        else:
            self.timer.stop()
            if self.reader.state() != QProcess.NotRunning:
                self.reader.kill()
                self.reader.waitForFinished(1000)
            self.screen.setFixedHeight(288)
            self.screen.setPixmap(self.cover)
            self.set_status('Screen preview off')

    def request_frame(self):
        if self.timer.isActive() and self.reader.state() == QProcess.NotRunning:
            args = ['preview-frame']
            if not getattr(sys,'frozen',False):
                args.insert(0,str(Path(__file__).with_name('client.py')))
            self.reader.start(sys.executable,args)

    def reader_error(self, error):
        if error == QProcess.FailedToStart:
            self.preview_button.setChecked(False)
            self.set_status(self.reader.errorString())

    def show_frame(self, code, state):
        data = self.reader.readAllStandardOutput()
        self.reader.readAllStandardError()
        if not self.timer.isActive():
            return
        frame = QPixmap()
        if code or state != QProcess.NormalExit or not frame.loadFromData(data):
            self.preview_button.setChecked(False)
            self.set_status('Preview unavailable. Check Wi-Fi and Sysmodules → Dynamic → NX Pilot.')
            return
        self.screen.setFixedHeight(405)
        self.screen.setPixmap(frame)
        self.set_status('Connected  ·  Screen updates every 2 seconds')

    def start(self, cmd):
        self.preview_button.setChecked(False)
        if self.proc.state() != QProcess.NotRunning:
            return
        args = [cmd]
        if cmd in ('install-module','remove-switch'):
            remove = cmd == 'remove-switch'
            if remove:
                message = ('Remove the module, overlay, Auto Start and NX Pilot settings from the Switch? '
                           'The computer keeps its key and a private backup.')
                message += '\n\nStop NX Pilot in Sysmodules, close the overlay and start DBI → Run MTP responder.'
            else:
                message = 'Install the NX Pilot module and overlay on your Switch?'
                if self.key.is_file():
                    message += '\n\nClose the overlay. You can leave NX Pilot running during the USB update. Your pairing and settings will be preserved.'
                message += '\n\nConnect your Switch via USB and select Run MTP responder in DBI. Then click Yes.'
            if not self.confirm('Remove NX Pilot' if remove else 'Install / Update NX Pilot',
                                    message):
                return
            if remove:
                args.append('--confirm')
        elif cmd == 'reboot':
            if not self.confirm('Restart Switch',
                    'Restart the paired Switch? Close all applications and finish transfers first. '
                    'You may need to select a boot option or start NX Pilot again.'):
                return
            args.append('--confirm')
        elif cmd == 'install-sd':
            root = QFileDialog.getExistingDirectory(self,self.local('Choose Switch microSD root'))
            if not root:
                return
            args.append(root)
        elif cmd == 'import-pair':
            file, _ = QFileDialog.getOpenFileName(self,self.local('Import existing key'),'',self.local('Pair (pair.bin)'))
            if not file:
                return
            args.append(file)
        elif cmd in ('info','screen','find') and not self.key.exists():
            self.set_status('Install NX Pilot or import your existing pair.bin first.')
            return
        if not getattr(sys,'frozen',False):
            args.insert(0,str(Path(__file__).with_name('client.py')))
        self.run_command(cmd, args)

    def run_command(self, cmd, args):
        self.cmd = cmd
        self.buttons.setEnabled(False)
        self.set_status('Installing ovlSysmodules and NX Pilot…' if args[-1] == '--with-sysmodules' else 'Working…')
        self.proc.start(sys.executable,args)

    def failed(self, error):
        if error == QProcess.FailedToStart:
            self.buttons.setEnabled(True)
            self.set_status(self.proc.errorString())

    def done(self, code, state):
        self.buttons.setEnabled(True)
        self.import_button.setEnabled(not self.key.exists())
        text = bytes(self.proc.readAllStandardOutput()).decode('utf8','replace').strip()
        if state != QProcess.NormalExit:
            code = 1
        if text and not code and self.cmd.startswith('install'):
            text = text.splitlines()[-1]
        args = self.proc.arguments()
        if (code and self.cmd in ('install-module', 'install-sd') and text == MISSING
                and args[-1:] != ['--with-sysmodules'] and self.confirm('Install ovlSysmodules',
                    'ovlSysmodules is missing. Download v1.3.1 from WerWolv on GitHub, verify it and install it on the card? NX Pilot setup will continue automatically.')):
            self.run_command(self.cmd, args + ['--with-sysmodules'])
            return
        self.result = (self.cmd, text, bool(code))
        self.refresh_status()

    def closeEvent(self, event):
        if self.proc.state() != QProcess.NotRunning:
            event.ignore()
            self.set_status('Wait for the current operation to finish.')
        else:
            self.preview_button.setChecked(False)
            event.accept()


def launch(*args):
    app = QApplication(sys.argv)
    window = Pilot(*args)
    window.show()
    sys.exit(app.exec())
