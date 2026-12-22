from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
from ftplib import error_perm

scripts = Path(__file__).resolve().parents[1]/'scripts'
sys.path[:0] = [str(scripts),str(scripts/'autotest')]
from pilot_ftp import FtpLogs, CardError
from pilot_logs import transfer_preference
from orbitals import check_transfer, transfer_steps


class Server:
    def __init__(self):
        self.data = {'/config/nx-pilot-ftp.flag':b'NX Pilot 1\n'}
        self.closed = False
        self.cut = False

    def cwd(self,path):
        if path!='/1: SD Card/switch/ounce2nx/games':
            raise error_perm('550 missing')

    def retrlines(self,cmd,send):
        assert cmd.startswith('LIST /1: SD Card/')
        folder = cmd[len('LIST /1: SD Card'):].rstrip('/')+'/'
        for name,body in self.data.items():
            if name.startswith(folder):
                part,slash,_ = name[len(folder):].partition('/')
                send(('d' if slash else '-')+'rw 1 test group '+str(len(body))+' Jan 01 00:00 '+part)

    def retrbinary(self,cmd,write,blocksize):
        data = self.data[cmd.removeprefix('RETR /1: SD Card')]
        write(data[:-1] if self.cut else data)

    def close(self):
        self.closed = True


class FileTransfer(unittest.TestCase):
    def test_flag_and_root(self):
        server = Server()
        with patch('pilot_ftp.connect',return_value=server):
            card = FtpLogs(5000)
            self.assertEqual(transfer_preference(card),'ftp')
            self.assertFalse(card.is_dir('/atmosphere/crash_reports'))
            server.data.clear()
            self.assertEqual(transfer_preference(FtpLogs(5000)),'usb')
            card.close()
            self.assertTrue(server.closed)

    def test_incomplete(self):
        server = Server()
        server.cut = True
        with patch('pilot_ftp.connect',return_value=server),self.assertRaises(CardError):
            transfer_preference(FtpLogs(5000))

    def test_transport_choice(self):
        check_transfer({},None)
        check_transfer({'transfer':'ftp'},5000)
        for before,port in [({},5000),({'transfer':'ftp'},None),({'transfer':'invalid'},5000)]:
            with self.assertRaises(RuntimeError):
                check_transfer(before,port)

    def test_calibrated_steps(self):
        import json
        def steps(name):
            return json.loads((scripts.parent/'profiles'/(name+'.json')).read_text())['steps']
        start,finish = transfer_steps(steps('orbitals'),steps('return-dbi'))
        self.assertEqual(start[0]['match'],finish[-1]['match'])
        self.assertEqual(finish[-2]['click'],'A')
        self.assertNotIn('click',finish[-1])
        self.assertEqual(start[1]['match'],finish[-5]['match'])
        self.assertEqual(start[1]['click'],'HOME')
        self.assertEqual([(Path(x['match']).name,x['click']) for x in finish[-5:-1]],[
            ('dbi-ftp-selected.jpg','A'),('ftp-install-sd.jpg','DOWN'),
            ('ftp-install-nand.jpg','DOWN'),('ftp-browse.jpg','A')])
        self.assertFalse(any('http' in x['match'] and x.get('click')=='A' for x in finish))

    def test_agent_bootstrap_and_guard(self):
        import orbitals as o
        from unittest.mock import Mock
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            def step(name,shade,title):
                path = folder/(name+'.jpg')
                o.c.Image.new('RGB',(320,180),(shade,shade,shade)).save(path)
                return dict(match=str(path),title=title,screen='home',tolerance=2,click='A')
            steps = [step('home',30,'0'),step('dbi-first',60,'1'),
                     step('dbi-ftp-selected',120,'1'),step('active',220,'1')]
            def frame(i):
                return Path(steps[i]['match']).read_bytes()
            with patch.object(o.c,'run') as run:
                call = Mock(return_value=(1,frame(0)))
                with self.assertRaises(RuntimeError):
                    o.open_ftp(call,folder,steps)
                run.assert_not_called()
                call.return_value = (1,frame(3))
                o.open_ftp(call,folder,steps)
                self.assertEqual(run.call_args.args[1],[steps[-1]])
                run.reset_mock()
                call.side_effect = [(1,frame(1)),(1,frame(3))]
                Path(steps[-1]['match']).unlink()
                o.open_ftp(call,folder,steps,allow_active=False)
                self.assertEqual(run.call_args.args[1],steps[1:3])
                self.assertEqual((folder/'check-ftp.jpg').read_bytes(),call.return_value[1])
                self.assertFalse(Path(steps[-1]['match']).exists())
                steps.insert(3,dict(steps[2],match=str(folder/'ftp-install-sd.jpg'),click='DOWN'))
                run.reset_mock()
                call.side_effect = [(1,frame(2)),(1,frame(1))]
                o.open_ftp(call,folder,steps,allow_active=False)
                run.assert_called_once()
                self.assertEqual(run.call_args.args[1],steps[2:3])
                run.reset_mock()
                with self.assertRaises(FileNotFoundError):
                    o.open_ftp(call,folder,steps)
                run.assert_not_called()

    def test_cleanup_after_failed_pull(self):
        import orbitals as o
        with patch.object(o.c,'run') as run, patch.object(o,'pull',side_effect=OSError):
            with self.assertRaises(OSError):
                o.collect(None,Path('unused'),[dict(match='refs/dbi-ftp-selected.jpg',click='A'),dict(match='active')],{},5000)
            self.assertEqual(run.call_args.args[1],[dict(match='active',click='B'),dict(match='refs/dbi-ftp-selected.jpg')])
