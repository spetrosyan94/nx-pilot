from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import pilot_audio as audio


def packet(seq,frames=0,energy=0,gaps=0,age=0):
    tick=seq*audio.CLOCK//2
    return (0x314155504e,42,seq,tick,frames//480,frames,energy,0,gaps,0,0,seq*96,
            tick-age if age is not None else 0,seq*192,seq*15,2**30)


class AudioTests(unittest.TestCase):
    def test_wire(self):
        row=packet(1)
        data=audio.PACKET.pack(*row)
        self.assertEqual(len(data),128)
        self.assertEqual(audio.decode(data,42),row)
        for bad in [data[1:],data+b'x',b'x'+data[1:]]:
            self.assertIsNone(audio.decode(bad,42))
        self.assertIsNone(audio.decode(data,43))
        self.assertIsNone(audio.measure(row,row))

    def test_signal(self):
        start=packet(1)
        on=packet(2,24000,48000*16384**2)
        stats=audio.measure(start,on)
        self.assertEqual(stats['state'],'Active')
        self.assertEqual(stats['dbfs'],-6)
        self.assertEqual(stats['fps'],30)
        self.assertEqual(stats['sender_core_pct'],.002)
        self.assertEqual(stats['meter_wall_pct'],.001)
        self.assertEqual(stats['free_mib'],1024)
        self.assertEqual(audio.measure(start,packet(2,24000))['state'],'Silent')
        self.assertEqual(audio.measure(start,packet(2,age=None))['state'],'Unknown')
        self.assertEqual(audio.measure(start,packet(3,age=audio.CLOCK))['state'],'Stalled')
        self.assertIsNone(audio.measure(start,packet(2,energy=17)))

    def test_packet_loss_is_not_audio_loss(self):
        stats=audio.measure(packet(1),packet(3,24000,gaps=1))
        self.assertEqual(stats['lost'],1)
        self.assertEqual(stats['continuity'],'unknown')
        self.assertEqual(audio.measure(packet(1),packet(2,24000,gaps=1))['continuity'],'possible gaps')

    def test_report_separates_silence_from_activity(self):
        from audio_report import summarize
        first=packet(1)
        second=packet(2,24000,48000*8192**2,1)
        third=packet(3,48000,48000*8192**2,2)
        r=summarize([dict(time=0,state='Unknown'),
                     dict(time=1,**audio.measure(first,second)),
                     dict(time=1.5,**audio.measure(second,third))])
        self.assertEqual(r['active_windows'],{'possible gaps':1})
        self.assertEqual(r['states'],{'Active':1,'Silent':1,'Unknown':1})
        self.assertEqual(r['suspected_gaps'],2)
        self.assertEqual(summarize([])['metrics'],{})

    def test_pinned_runtime(self):
        from pilot_logs import summary
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp)
            (d/'last.log').write_text("I fourth_core service: the graphics service thread is pinned to core 3, beside the system's services\n")
            self.assertIn('pinned',summary(d)['fourth_core_report'])

    def test_flag_and_cycle(self):
        import tempfile
        from unittest.mock import Mock,patch
        from pilot_logs import audio_preference
        card=Mock()
        card.size.return_value=11
        card.read.return_value=b'NX Pilot 1\n'
        self.assertTrue(audio_preference(card))
        card.read.return_value=b'NX Pilot 0\n'
        self.assertFalse(audio_preference(card))
        def fake(host,seconds,stop,out):
            out.write('{"state":"Unknown","time":1}\n')
        with tempfile.TemporaryDirectory() as tmp,patch.object(audio,'listen',side_effect=fake) as listener:
            folder=Path(tmp)
            with audio.recording('test',folder,False):
                pass
            listener.assert_not_called()
            with self.assertRaises(TimeoutError),audio.recording('test',folder,True):
                raise TimeoutError
            self.assertIn('Unknown',(folder/'audio-summary.json').read_text())


class AudioV2Tests(unittest.TestCase):
    @staticmethod
    def block(seq, raw=0, ac=0):
        row=packet(seq,24000*(seq-1),raw)
        return (0x324155504e,*row[1:],ac)

    def test_wire_and_baseline(self):
        row=self.block(1)
        data=audio.PACKET_V2.pack(*row)
        self.assertEqual(audio.decode(data,42),row)
        self.assertIsNone(audio.decode(data[:-8],42))
        self.assertIsNone(audio.decode(audio.PACKET_V2.pack(*packet(1),0),42))
        self.assertIsNone(audio.measure(packet(1),self.block(2)))
        self.assertIsNone(audio.measure(row,self.block(2,12,13)))

    def test_levels_and_history(self):
        from audio_report import summarize
        start=self.block(1)
        raw=48000*16384**2
        for value,state in [(0,'Silent'),(32,'Silent'),(33,'Weak'),(519,'Weak'),(520,'Active')]:
            result=audio.measure(start,self.block(2,raw,48000*value**2))
            self.assertEqual(result['state'],state)
            self.assertEqual(result['speaker'],'unverified')
            self.assertEqual(result['source'],'ac')
            self.assertEqual(result['raw_dbfs'],-6)
        old=audio.measure(packet(1),packet(2,24000,48000*300**2,1))
        self.assertEqual(old['source'],'legacy')
        self.assertEqual(old['state'],'Weak')
        old.pop('source')
        old['state']='Active'
        summary=summarize([dict(time=1,**old),dict(time=2,**result)])
        self.assertEqual(summary['weak_windows'],{'possible gaps':1})
        self.assertEqual(summary['sources'],{'legacy':1,'ac':1})
        self.assertEqual(summary['speaker'],'unverified')

    def test_energy_wrap(self):
        a=self.block(1,2**64-100,2**64-20)
        b=self.block(2,0,0)
        self.assertEqual(audio.measure(a,b)['state'],'Silent')
