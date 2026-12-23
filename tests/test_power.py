import io
import shutil
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from autotest import control as c


class PowerTest(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.object(c.time, 'sleep'))
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))

    @unittest.skipUnless(shutil.which("cc"), "C compiler required")
    def test_idle(self):
        exe = self.root/'idle'
        subprocess.run(['cc','-Wall','-Werror', str(Path(__file__).with_name('idle.c')), '-o',exe],check=True)
        subprocess.run([exe],check=True)

    def test_handoff(self):
        call = Mock(side_effect=[None,(0,struct.pack('<II',1,2)),(0,bytes(16))])
        self.assertEqual(c.handoff(call)['panel'],'on')
        self.assertEqual([x.args for x in call.call_args_list],[(6,4),(6,0),(4,1)])

    def test_active(self):
        call = Mock(return_value=(1,bytes(8)))
        with self.assertRaises(RuntimeError):
            c.restart(call,Mock())
        call.assert_called_once_with(8)

    def test_reconnect(self):
        def tick(n):
            return 0, struct.pack('<Q', n)
        call = Mock(side_effect=[tick(50000), EOFError(), tick(53000),tick(1100)])
        connect = Mock()
        c.restart(call,connect,True)
        self.assertEqual(connect.call_count,2)
        self.assertEqual([x.args for x in call.call_args_list],[(8,),(7,1),(8,),(8,)])

    def test_lost_reply(self):
        call = Mock(side_effect=[(0,bytes(8)),EOFError()])
        with self.assertRaises(RuntimeError):
            c.restart(call,Mock())
        self.assertEqual(call.call_count,2)

    def frame(self,n):
        image=c.Image.new('RGB',(320,180))
        image.paste('white',(20+n*34,50,50+n*34,130))
        out=io.BytesIO()
        image.save(out,'JPEG')
        return out.getvalue()

    def test_unlock(self):
        names=['0','1','2','home']
        for i,name in enumerate(names):
            (self.root/(name+'.jpg')).write_bytes(self.frame(i))
        refs=c.lock_refs(self.root)
        for seq,count,active,ok in [([0,1,2,3],3,0,True),([3],0,0,True),([0,0],1,0,False),
                                    ([0,4],1,0,False),([0],0,1,False),([4],0,0,False)]:
            frames=iter(seq)
            call=Mock(side_effect=lambda op,*args: (active,self.frame(next(frames))) if op==1 else None)
            if ok:
                c.unlock(call,refs)
            else:
                with self.assertRaises(RuntimeError):
                    c.unlock(call,refs)
            ops=[x.args for x in call.call_args_list]
            self.assertEqual(ops.count((2,0,0)),count)
            if count:
                self.assertEqual(ops[-1],(3,))
        (self.root/'1.jpg').write_bytes(self.frame(0))
        with self.assertRaises(ValueError):
            c.lock_refs(self.root)
