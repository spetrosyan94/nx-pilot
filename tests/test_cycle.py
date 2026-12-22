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
    def test_pool_error_survives_successful_retry_elsewhere(self):
        line = "NVN: pool restore at 0x123 size 0x200000 flags 0x64: 593 retries, rc 0x10801 owner=0 info=0 reserve=536 card=58"
        (self.path/'last.log').write_text(line + '\n' + line.replace('0x10801','0x0'))
        failure = summary(self.path)['pool_failure']
        self.assertEqual((failure['reserve'],failure['card'],failure['bytes_hex']), ('536','58','0x200000'))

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

    def test_unchanged_duration_only_for_game(self):
        frames = iter([(o.GAME,self.ok),(o.GAME,self.ok),(o.GAME,self.bad),(0,self.bad)])
        dest = self.path/'watch'
        with patch.object(o.time,'sleep'), patch.object(o.time,'monotonic',side_effect=[0,1,1,4,4,6,6,7]):
            o.monitor(lambda op: next(frames),dest)
        rows = [json.loads(line) for line in (dest/'samples.jsonl').read_text().splitlines()]
        self.assertEqual([row.get('unchanged_seconds') for row in rows],[0,3,0,None])

        self.assertEqual([row.get('black_seconds') for row in rows],[0,3,None,None])

    def test_black_resets_after_visible_frame(self):
        frames = iter([(o.GAME,self.ok),(o.GAME,self.bad),(o.GAME,self.ok),(0,self.ok)])
        dest = self.path/'watch'
        with patch.object(o.time,'sleep'), patch.object(o.time,'monotonic',side_effect=[0,1,1,4,4,6,6,7]):
            o.monitor(lambda op: next(frames),dest)
        rows = [json.loads(line) for line in (dest/'samples.jsonl').read_text().splitlines()]
        self.assertEqual([row.get('black_seconds') for row in rows],[0,None,0,None])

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

    def test_svc_break_after_map_failure(self):
        (self.path/'last.log').write_text(
            'I P10: map 4 KiB rc 10801 tries 608/2400 empty 532 ms 3059 undo 0 stop 2 spills 1 high_KiB 11772 lock 0 restore 0\n'
            'E game memory: MapPhysicalMemory(0x123, 4 KiB) at sdk+0x42 failed with 0x10801 (failure 1); 11 MiB free in the process\n'
            'E game called svcBreak(reason 0) at sdk+0x1, caller sdk+0x2\n')
        stats = summary(self.path)
        self.assertEqual(stats['failed_wait'],('4','10801','608','3059','2','11772'))
        self.assertEqual(stats['map_failure'],('4','sdk+0x42','0x10801','11'))
        self.assertEqual(stats['svc_break'],('sdk+0x1','sdk+0x2'))
        baseline = {'files':{o.LOG:'old'},'results':{'orbitals/last.log':{}}}
        files = {o.LOG:'new',o.LOG.replace('last.log','prev.log'):'old'}
        old = '/atmosphere/fatal_reports/old.log'
        new = '/atmosphere/crash_reports/new.log'
        baseline['files'][old] = 'unchanged'
        files.update({old:'unchanged', new:'fresh', '/atmosphere/fatal_reports/dumps/file.bin':'dump'})
        after = {'files':files,'results':{'orbitals/last.log':stats}}
        with patch('builtins.print'):
            self.assertEqual(o.report(self.path,self.path,baseline,after),2)
            result=json.loads((self.path/'result.json').read_text())
            self.assertEqual(result['changed_system_reports'],[new])
            self.assertTrue(result['previous_matches'])
            self.assertFalse(result['new_dump'])
            self.assertEqual(result['comparison']['failed_cpu_maps'],[None,1])
            files.pop(o.LOG.replace('last.log','prev.log'))
            with self.assertRaisesRegex(RuntimeError,'prev.log'):
                o.report(self.path,self.path,baseline,after)
            files[o.LOG]='old'
            with self.assertRaisesRegex(RuntimeError,'unchanged'):
                o.report(self.path,self.path,baseline,after)
