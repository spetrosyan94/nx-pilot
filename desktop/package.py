from pathlib import Path
import sys
import subprocess

mac = sys.platform == 'darwin'
name = 'NX Pilot' if mac else 'nx-pilot'
args = [sys.executable, '-m', 'PyInstaller','--noconfirm','--onedir','--name',name,
        '--paths','scripts','--paths','scripts/autotest','--collect-all','libusb_package',
        '--add-data','build/desktop/module.template:.','--add-data','profiles:profiles',
        '--add-data','build/display/nx-pilot/nx-pilot.ovl:.',
        '--add-data','VERSION:.','--add-data','docs/cover.png:.','--add-data','LICENSE:.','--add-data','LICENSE.Ounce2NX:.']
if mac:
    args += ['--windowed','--osx-bundle-identifier','dev.nxpilot.desktop']
subprocess.run([*args,*sys.argv[1:],'desktop/client.py'],check=True)
