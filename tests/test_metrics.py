import contextlib
import ftplib
import io
import json
from pathlib import Path
import struct
import sys
import tempfile
import unittest
from unittest.mock import patch, MagicMock

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'scripts'), str(ROOT/'scripts/autotest')]
import pilot_metrics as m


def packet(tick=1, idle=0, pid=42):
    return struct.pack('<12Q', pid, tick, 3, idle, 100, 30, 90, 70,
                       m.UNKNOWN, m.UNKNOWN, 100, 101)


class Metrics(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.path = self.root/'data.csv'

    def test_counter_deltas_and_unavailable_pools(self):
        start = m.snapshot(17, packet())
        self.assertIsNone(start['cpu_pct'])
        row = m.snapshot(17, packet(101,75), start)
        self.assertEqual(row['cpu_pct'],25)
        self.assertEqual(row['memory_bytes']['application']['free'],70)
        self.assertIsNone(row['memory_bytes']['system'])
        self.assertIsNone(row['memory_bytes']['system_unsafe'])
        self.assertIsNone(m.snapshot(17, packet(101,m.UNKNOWN), start)['cpu_pct'])
        self.assertIsNone(m.snapshot(17, packet(101,101), start)['cpu_pct'])

    def test_reset_and_title_changes(self):
        start = m.snapshot(17, packet())
        for title, data in [(18,packet(2)), (17,packet(2,pid=43)), (17,packet()), (0,packet())]:
            with self.assertRaises(ValueError):
                m.snapshot(title,data,start)

    def live(self, version):
        (self.root/'pair.bin').write_bytes(bytes(64))
        info = struct.pack('<4I', 0, 40, 1, 0) + version
        with patch.object(m.control,'BASE',self.root), patch.object(m.control,'discover',return_value='localhost'), \
             patch.object(m.socket,'create_connection'), patch.object(m.time,'sleep'), \
             patch.object(m.control,'exchange', side_effect=[(17,info),(17,packet()),
                          (17,packet(m.CLOCK+1,m.CLOCK//2))]) as call:
            rows = list(m.samples(1))
            self.assertEqual([c.args[2:] for c in call.call_args_list],[(4,1),(9,1),(9,1)])
            return rows

    def test_module_version(self):
        for v in (b'', b'0.8.7'):
            with self.assertRaisesRegex(ValueError,'0.9.0'):
                self.live(v)

    def test_live_summary(self):
        result = m.summarize(self.live(b'0.9.0'))
        self.assertEqual(result['seconds'],1)
        self.assertEqual(result['cpu_pct']['mean'],50)
        self.assertIsNone(result['free_bytes']['system'])

    def test_frame_time(self):
        self.path.write_text('frame,timestamp_ns\n0,0\n1,10000000\n2,40000000\n')
        result = m.frames(self.path)
        self.assertEqual(result['fps'],50)
        self.assertEqual(result['frame_ms']['p99'],30)
        self.assertIsNone(result['low_1_fps'])
        self.path.write_text('frame,timestamp_ns\n'+''.join(f'{i},{i*10000000}\n' for i in range(10001)))
        self.assertEqual(m.frames(self.path)['low_01_fps'],100)

    def test_bad_frame_records(self):
        for tail in ('','2,10','1,0','1,-1'):
            self.path.write_text('frame,timestamp_ns\n0,0\n'+tail)
            with self.assertRaises(ValueError):
                m.frames(self.path)

    def test_sysclk(self):
        header='timestamp,profile,app_tid,cpu_hz,cpu_real_hz,soc_milliC,now_mw\n'
        row='1,docked,0123456789abcdef,100,99,43000,-10\n'
        self.path.write_text(header+row)
        readings=m.clocks(self.path)['readings']
        self.assertEqual(readings['cpu_real_hz']['mean'],99)
        self.assertEqual(readings['now_mw']['min'],-10)
        for other in (row, '2,handheld,0123456789abcdef,1,1,1,1\n','2,docked,0123456789abcdee,1,1,1,1\n'):
            self.path.write_text(header+row+other)
            with self.assertRaises(ValueError):
                m.clocks(self.path)

    def test_system_archive(self):
        card = MagicMock()
        folder = m.pilot_logs.SYSTEM[0]
        card.is_dir.side_effect = lambda name:name == folder
        card.list.return_value = ['01798044459_test.log']
        card.get.side_effect = lambda name, dest:Path(dest).write_text('Program ID: 0000000000000011\nResult: 0 (2168-0002)')
        with patch.object(m.pilot_logs,'LOGS',self.root), contextlib.redirect_stdout(io.StringIO()):
            m.pilot_logs.archive(card, system_only=True)
        card.list.assert_called_once_with(folder)
        root=next(self.root.iterdir())
        self.assertEqual(m.diagnostics(root)['reports'][0]['match'],'unknown')
        self.assertEqual(m.diagnostics(root,baseline=root)['reports'],[])
        run = self.root/'run.jsonl'
        row=dict(title='0000000000000011',pid=42,run_id='a',sequence=0,
                 sent_ns=1798044459000000000,received_ns=1798044460000000000)
        for title, expected in [('0000000000000011','title_and_time'),('0000000000000012','time_only')]:
            row['title']=title
            run.write_text(json.dumps(row))
            report=m.diagnostics(root,run)['reports'][0]
            self.assertEqual(report['match'],expected)
            self.assertEqual(report['result'],'2168-0002')
        run.write_text(json.dumps(row)+'\n'+json.dumps(row))
        with self.assertRaises(ValueError):
            m.window(run)

    def test_empty_directory_is_preserved(self):
        card = MagicMock()
        card.is_dir.side_effect = lambda name:name == m.pilot_logs.SYSTEM[0]
        card.list.return_value = []
        with patch.object(m.pilot_logs,'LOGS',self.root), contextlib.redirect_stdout(io.StringIO()):
            m.pilot_logs.archive(card,system_only=True)
        root = next(self.root.iterdir())
        self.assertEqual(m.diagnostics(root)['missing_directories'], list(m.pilot_logs.SYSTEM[1:]))
        self.assertEqual(m.diagnostics(root/'atmosphere')['missing_directories'], list(m.pilot_logs.SYSTEM[1:]))

    def test_denied_is_not_empty(self):
        card = MagicMock()
        card.is_dir.side_effect = ftplib.error_perm('550')
        with patch.object(m.pilot_logs,'LOGS',self.root), self.assertRaises(ftplib.error_perm):
            m.pilot_logs.archive(card,system_only=True)
