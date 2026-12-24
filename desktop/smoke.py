"""Exercise the packaged client against a disposable microSD layout."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

with tempfile.TemporaryDirectory() as folder:
    home = Path(folder)
    env = dict(os.environ, HOME=folder, USERPROFILE=folder, QT_QPA_PLATFORM='offscreen')
    def run(*args, success=True):
        res = subprocess.run([sys.argv[1], *args], env=env, capture_output=True, timeout=45)
        if (res.returncode == 0) != success:
            raise RuntimeError((args, res.stderr.decode(errors='replace')))
        return res.stdout if success else res.stderr

    assert b'Desktop dependencies' in run('--self-test')
    for cmd in ('orbitals','install-display','audio','pull','run','session','reboot','unlock','handoff'):
        assert b'usage:' in run(cmd, '--help'), cmd
    for cmd in ('metrics','monitor','benchmark','diagnostics'):
        assert b'usage:' in run(cmd, '--help'), cmd
    frames = home/'sample frames.csv'
    frames.write_text('frame,timestamp_ns\n0,0\n1,20000000\n')
    assert b'"fps": 50.0' in run('benchmark','--frames',frames)
    assert b'"reports": []' in run('diagnostics',home)
    run('reboot',success=False)
    card = home/'card'
    contents = card/'atmosphere/contents'
    contents.mkdir(parents=True)
    overlay = card/'switch/.overlays/ovlSysmodules.ovl'
    overlay.parent.mkdir(parents=True)
    assert b'https://github.com/WerWolv/ovl-sysmodules/releases/latest' in run('install-sd',card,success=False)
    assert not (home/'.nx-pilot/build/autotest/pair.bin').exists()
    overlay.touch()
    run('install-sd',card)
    assert overlay.with_name('nx-pilot.ovl').read_bytes()[16:20] == b'NRO0'
    key = (home/'.nx-pilot/build/autotest/pair.bin').read_bytes()
    module = (contents/'4300000053544553/exefs.nsp').read_bytes()
    assert len(key) == 64 and module.count(key) == 1 and module.startswith(b'PFS0')
    run('install-sd',card,success=False)
    print('Packaged CLI and microSD checks passed')
