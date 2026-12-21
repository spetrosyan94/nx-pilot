import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
sys.path.insert(0,str(ROOT/'scripts/autotest'))
import orbitals as o
from pilot_logs import summary,valid

c = o.c


class CycleTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name)
        self.ref = self.path/'frame.jpg'
        img = c.Image.new('RGB',(320,180),'black')
        img.save(self.ref)
        self.ok = self.ref.read_bytes()
        img.paste('white',(10,10,30,30))
        buf = io.BytesIO()
        img.save(buf,format='JPEG')
        self.bad = buf.getvalue()
        self.step = dict(match=str(self.ref),click='A',box=[5,5,15,15],timeout=0)

    def test_validate_all_before_input(self):
        for extra in [dict(delay=-1),dict(stable=0),dict(box=[1,1,0,0]),dict(typo=True)]:
            with self.assertRaises(ValueError):
                c.run(None,[self.step,extra],self.path/'run',123)
        with self.assertRaises(ValueError):
            c.prepare([self.step],None)

    def test_local_selection(self):
        self.assertLess(c.distance(c.decode(self.ok),c.decode(self.bad)),4)
        with self.assertRaises(TimeoutError):
            c.run(lambda op:(123,self.bad),[self.step],self.path/'run',123)

    def test_stable_requires_consecutive_frames(self):
        frames = iter([self.ok,self.bad,self.ok,self.ok])
        calls = []
        def call(*args):
            calls.append(args)
            return 123,next(frames) if args[0]==1 else b''
        with patch.object(c.time,'sleep'):
            c.run(call,[dict(self.step,stable=2,timeout=5)],self.path/'run',123)
        self.assertEqual(calls,[(1,)]*4+[(2,0,123)])

    def test_stale_combo(self):
        with self.assertRaisesRegex(RuntimeError,'application changed'):
            c.run(lambda op:(123 if op==1 else 999,self.ok),
                  [dict(self.step,click='P2RIGHT')],self.path/'run',123)

    def test_exit_and_timeout(self):
        o.monitor(lambda op:(0,self.ok),self.path/'end',0)
        with self.assertRaises(TimeoutError):
            o.monitor(lambda op:(o.GAME,self.ok),self.path/'timeout',0)
        with self.assertRaises(RuntimeError):
            o.monitor(lambda op:(42,self.ok),self.path/'unexpected',0)

    def test_profiles_without_private_images(self):
        for p in (ROOT/'profiles').glob('*.json'):
            data=json.loads(p.read_text())
            steps=data if isinstance(data,list) else data['steps']
            with patch.object(Path,'read_bytes',return_value=self.ok):
                c.prepare(steps,None if isinstance(data,list) else int(data['game'],16))

    def test_log_fields(self):
        self.assertFalse(any(valid(x) for x in ['../evil','.', '..','a/b','a.part']))
        (self.path/'last.log').write_text('least in the run 8 MiB\n11 maps waited for a reclaim pass and then succeeded\n'
                     'memory zram: compressed 3 chunks (net saved 2 MiB)\n'
                     'memory zram: failed stores 1\nmemory zram: age_skips 9, fast_refaults_5s 3')
        stats=summary(self.path)
        self.assertEqual(stats['zram_net_saved_MiB'],'2')
        self.assertEqual(stats['zram_failed_stores'],'1')
        self.assertEqual(stats['zram_fast_refaults_5s'],'3')
        self.assertEqual((stats['least_free_MiB'],stats['maps_waited_then_succeeded']),('8','11'))
