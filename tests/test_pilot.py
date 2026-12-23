import io,os,socket,struct,sys,tempfile,threading,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from autotest import control as c
from pilot_logs import summary


class AutoTest(unittest.TestCase):
    def test_audio_activity(self):
        from pilot_logs import audio_activity
        self.assertIsNone(audio_activity('unrelated'))
        queue = 'I P5: audio writes 3 queued 4 peak 5 drained 1 rejects 0 max_gap_ms 7\n'
        pcm = 'I P6: PCM jumps 0 max 2 saturated 0 restarts 0 lag1 0 lag2 0\r\n'
        self.assertNotIn('last_pcm_varied',audio_activity(queue))
        self.assertNotIn('writes',audio_activity(pcm))
        stats = audio_activity(queue+pcm.replace('lag1 0','lag1 8')+queue+pcm)
        self.assertEqual(stats,dict(queue_reports=2,writes=6,drained=2,rejects=0,max_gap_ms=7,
                                    pcm_reports=2,varying_reports=1,last_pcm_varied=False))

    def test_runtime_evidence(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            log = root/'last.log'
            log.write_text("I settings:   fourth_core service, diagnostics off\n"
                           "I fourth_core service: nothing moves: test\n"
                           "I example: barriers (gpu_barrier_l2 on)\n"
                           "I example: gpu_l2_wait: SetReference before L2 cache flushes in lists and at list ends\n"
                           "I P30: CPU map KiB 4 denied 200 last_denied 0 borrowed 1\r\n"
                           "I P10: map 4 KiB rc 0 tries 201/2400\n")
            result = summary(root)
            self.assertEqual(result['fourth_core_setting'],'service')
            self.assertEqual(result['fourth_core_report'],'nothing moves')
            self.assertEqual(result['gpu_barrier_l2'],'on')
            self.assertTrue(result['gpu_l2_wait'].endswith('at list ends'))
            self.assertEqual(result['last_cpu_reserve'],('4','200','0','1','0'))
            log.write_text("I fourth_core service: the graphics service thread runs on the console's core 3, beside the system's services\n"
                           "I P30: CPU map KiB 4 denied 200 last_denied 1 borrowed 0\n"
                           "I P10: map 8 KiB rc 10801 tries 201/2400\n")
            result = summary(root)
            self.assertIn('runs on',result['fourth_core_report'])
            self.assertIsNone(result['last_cpu_reserve'])
            self.assertIsNone(result['gpu_barrier_l2'])

    def test_sleep_guard(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root/'last.log').write_text(
                'I P27: sleep target 1 before 0 after 1 rc 0\n'
                'I P27: frame 300 PS 12af tex 3 sampler 7 linear -1/-1 mip -1 blend 0 mask f\n'
                'I P27: sleep target 0 before 1 after 2 rc ab01\n')
            result = summary(root)
            self.assertEqual(result['sleep_guard_readback'],('0','1','0'))
            self.assertEqual(result['sleep_restore_readback'],('1','2','ab01'))
            self.assertEqual(result['sampler_filters'],{'-1/-1 mip -1':1})

    def test_fragment_and_resolution_samples(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root/'last.log').write_text(
                'I P26: assembled 31 evictions 4\n'
                'I frame pacing: scene size in 600 frames, last 960x540\n'
                'I P24: display 60 source 1920x1080 output 1280x720\n'
                'I P24: display 120 source 1920x1080 output 1280x720\n'
                'I P26: assembled 34 evictions ')
            result = summary(root)
            self.assertEqual(result['assembled_evictions'], ('31','4'))
            self.assertEqual(result['scene_last_samples'], {'960x540':1})
            self.assertEqual(result['display_samples'], {'1920x1080 output 1280x720':2})

    def test_gpu_diagnostics(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root/'last.log').write_text(
                'I P24: display 60 source 1920x1080 output 1280x720\n'
                'E NVN: memory pool 3: mapping 0x1000000 bytes it gave back again failed: 0x10801\n'
                'E NVN: memory pool 4: mapping 0x100000 bytes it gave back again failed: 0x10801\n'
                'I P25: GPU pending yields 12\nI game stopped: out of memory (code 0x101)\n')
            result = summary(root)
            self.assertEqual(result['stop_reason'], 'out of memory')
            self.assertEqual(result['gpu_pending_yields'], '12')
            self.assertEqual(result['gpu_16m_failures'], 1)
            self.assertEqual(result['display_source_output'], ('1920x1080','1280x720'))

    def test_staging_floor(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            log = root/'last.log'
            log.write_text('I P23: FIFO SD slot reuse\n')
            self.assertIsNone(summary(root)['staging_floor_reuse'])
            log.write_text('I P24: trim_floor 1 card_only_reuse 3\n'
                           'I P24: trim_floor 12 card_only_reuse 34\n'
                           'I P24: trim_floor 22 card_only_reuse ')
            self.assertEqual(tuple(summary(root)['staging_floor_reuse']), ('12','34'))

    def test_sd_slots(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            log = root/'last.log'
            log.write_text('I P22: state 2 cooldown 3 shortened 1\n')
            self.assertIsNone(summary(root)['sd_slots'])
            log.write_text('I SD slots: reserved=1 adjacent=0\n')
            self.assertIsNone(summary(root)['sd_slots']['adjacent_pct'])
            with log.open('a') as f:
                f.write('I SD slots: reserved=11 adjacent=7\nI SD slots: reserved=12 adjacent=')
            self.assertEqual(summary(root)['sd_slots'],dict(reserved=11,adjacent=7,adjacent_pct=70.0))

    def test_failed_restore_before_success(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root/'last.log').write_text(
                'I P21: pool free_KiB 16680 initial_pages 118 restored 67\n'
                'I P12: pool ms 3702 restored 67 reserve_admissions 67 stop 2 rc 10801\n'
                'I P21: pool free_KiB 18620 initial_pages 6 restored 6\n'
                'I P12: pool ms 100 restored 6 reserve_admissions 0 stop 0 rc 0\n')
            stats = summary(root)
            self.assertEqual(stats['failed_restore']['initial'],'118')
            self.assertEqual(stats['pool_ms_restored_admitted_stop_rc'][0],'100')

    def test_candidates(self):
        arp = """? (192.168.1.4) at 1:2:3:4:5:6 on en0
? (192.168.1.6) at (incomplete) on en0
? (192.168.1.8) at 1:2:3:4:5:6 on en0 permanent
? (224.0.0.251) at 1:2:3:4:5:6 on en0"""
        self.assertEqual(list(map(str,c.candidates(arp,'192.168.1.4'))),['192.168.1.4'])

    def test_module_info(self):
        stats = struct.pack('<4I', 0x170600, 17, 2, 1)
        legacy = c.module_info(1, stats)
        self.assertIsNone(legacy['module_version'])
        self.assertEqual(legacy['firmware'], '23.6.0')
        self.assertEqual(c.module_info(1, stats + b'0.7.3'), dict(legacy, module_version='0.7.3'))
        with self.assertRaises(ValueError):
            c.module_info(1, stats + b'0.7.3x')

    def test_exchange(self):
        key=os.urandom(64)
        a,b=socket.socketpair()
        a.settimeout(2)
        b.settimeout(2)
        def peer():
            with b:
                challenge=os.urandom(12)
                b.sendall(challenge)
                req=c.receive(b,38)
                cmd=c.AESGCM(key[:32]).decrypt(req[:12],req[12:],challenge)
                data=struct.pack('<IQ',0,1234)+cmd
                reply=c.AESGCM(key[32:]).encrypt(challenge,data,req)
                b.sendall(struct.pack('<I',len(reply))+reply)
        t=threading.Thread(target=peer)
        t.start()
        with a:
            self.assertEqual(c.exchange(a,key,2,4,1234),(1234,struct.pack('<BBQ',2,4,1234)))
        t.join()

    def test_input(self):
        cmd=c.pack_input(['A','HOME','LEFT'],[-127,0,127,0],120)
        self.assertEqual(cmd,bytes([5,1,16,4,129,0,127,0,12,0]))
        with self.assertRaises(ValueError): c.pack_input([], [128]*4,100)

    def test_guard(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)
            ref=path/'ref.jpg'
            c.Image.new('RGB',(320,180),'blue').save(ref)
            commands=[]
            def act(*args):
                commands.append(args)
                return 1234,ref.read_bytes()
            step={'match':str(ref),'click':'A','timeout':0}
            c.run(act,[step],path/'ok',game=1234)
            self.assertEqual(commands,[(1,),(2,0,1234)])
            for i,case in enumerate([dict(step),dict(step,tolerance=0)]):
                commands.clear()
                if i: c.Image.new('RGB',(320,180),'red').save(path/'red.jpg'); case['match']=str(path/'red.jpg')
                with self.assertRaises(TimeoutError):
                    c.run(act,[case],path/str(i),game=4567 if i==0 else 1234)
                self.assertEqual(commands,[(1,)])

    def test_summary(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)
            (path/'last.log').write_text('I P13: CPU map KiB 4 floor 14 tries 3\nI NVN draw dump: started at present 2\nE crash #0 on thread 44: data abort at main+0x123, lr main+0x2, far 0xa4\n')
            s=summary(path)
            self.assertEqual(s['floor_MiB_counts'],{'14':1})
            self.assertEqual(s['crash_pc_far'],('main+0x123','0xa4'))
            self.assertIn('capture_warning',s)
            self.assertFalse(s['capture_complete'])
