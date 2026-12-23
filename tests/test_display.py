import io
from pathlib import Path
import struct
import sys
import unittest
from unittest.mock import patch, Mock

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts/autotest'))
import control as c
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from pilot_logs import display_preference


class DisplayTest(unittest.TestCase):
    def setUp(self):
        self.ops = []
        self.dark = False
        self.owned = False
        sleep = patch.object(c.time,'sleep')
        sleep.start()
        self.addCleanup(sleep.stop)

    def call(self, op, arg=0):
        self.ops.append((op,arg))
        if op == 6:
            if arg in (1,2):
                self.owned = arg == 1
            return 0, struct.pack('<II',int(not self.owned),int(self.owned))
        buf = io.BytesIO()
        c.Image.new('RGB',(320,180),'black' if self.dark else 'white').save(buf,'JPEG')
        return 0,buf.getvalue()

    def test_timer_versions(self):
        for marker, seconds in [(0,None),(1,None),(2,15),(20,20)]:
            state=c.display(Mock(return_value=(0,struct.pack('<II',1,marker))))
            self.assertEqual(state.get('auto_off_seconds'),seconds)
            self.assertEqual(state['leased'],marker==1)

    def test_setting_requires_exact_marker(self):
        card=Mock()
        card.size.return_value=None
        self.assertFalse(display_preference(card))
        card.read.assert_not_called()
        card.size.return_value=11
        card.read.return_value=b'NX Pilot 0\n'
        self.assertFalse(display_preference(card))
        card.read.return_value=b'NX Pilot 1\n'
        self.assertTrue(display_preference(card))
        card.read.assert_called_with('/config/nx-pilot-screen-off.flag')

    def test_disabled_no_commands(self):
        with c.screen_session(self.call,False):
            pass
        self.assertEqual(self.ops,[])

    def test_refresh_and_restore(self):
        with patch.object(c.time,'monotonic',side_effect=[0,1,6,6]):
            with c.screen_session(self.call,True) as send:
                send(1)
                send(1)
        self.assertEqual(self.ops,[(6,0),(6,1),(6,0),(1,0),(1,0),(6,3),(1,0),(6,2)])

    def test_dark_stops_before_input(self):
        self.dark=True
        with self.assertRaisesRegex(RuntimeError,'dark capture'):
            with c.screen_session(self.call,True):
                self.fail()
        self.assertFalse(self.owned)

    def test_interrupt(self):
        with self.assertRaises(KeyboardInterrupt):
            with c.screen_session(self.call,True):
                raise KeyboardInterrupt
        self.assertFalse(self.owned)

    def test_unavailable(self):
        def unsupported(*args):
            self.ops.append(args)
            raise RuntimeError('unsupported')
        with self.assertRaisesRegex(RuntimeError,'unsupported'):
            with c.screen_session(unsupported,True):
                self.fail()
        self.assertEqual(self.ops,[(6,0)])

    def test_renew_failure_stops_input(self):
        def fail_renew(*args):
            if args == (6,3):
                raise TimeoutError
            return self.call(*args)
        with patch.object(c.time,'monotonic',side_effect=[0,6]):
            with self.assertRaises(TimeoutError):
                with c.screen_session(fail_renew,True) as send:
                    send(2,1)
        self.assertFalse(self.owned)
        self.assertNotIn((2,1),self.ops)

    def test_home_wake_reblanks_only_owned_screen(self):
        def woke(*args):
            if args == (6,3):
                self.dark_wake = True
                raise RuntimeError('panel awake')
            if args == (6,0) and getattr(self,'dark_wake',False):
                self.dark_wake = False
                return 0,struct.pack('<II',1,1)
            return self.call(*args)
        with patch.object(c.time,'monotonic',side_effect=[0,6,6]):
            with c.screen_session(woke,True) as send:
                send(1)
        self.assertEqual(self.ops.count((6,1)),2)
        self.assertFalse(self.owned)

    def test_manual_release_stays_visible(self):
        def released(*args):
            if args == (6,3):
                self.owned = False
                raise RuntimeError('released')
            return self.call(*args)
        with patch.object(c.time,'monotonic',side_effect=[0,6]):
            with self.assertRaisesRegex(RuntimeError,'released'):
                with c.screen_session(released,True) as send:
                    send(2,1)
        self.assertEqual(self.ops.count((6,1)),1)
        self.assertNotIn((2,1),self.ops)

    def test_heartbeat_during_blocking_transfer(self):
        import threading
        renewed = threading.Event()
        def transfer(*args):
            if args == (6,3):
                renewed.set()
            return self.call(*args)
        with c.maintained_display(transfer,True,interval=.005):
            self.assertTrue(renewed.wait(1))
            self.assertTrue(self.owned)
        self.assertFalse(self.owned)
        self.assertEqual(self.ops[-1],(6,2))

    def test_background_release_aborts_next_input(self):
        import threading
        released = threading.Event()
        def manual(*args):
            if args == (6,3):
                self.owned = False
                released.set()
                raise RuntimeError('released')
            return self.call(*args)
        with self.assertRaisesRegex(RuntimeError,'released'):
            with c.maintained_display(manual,True,interval=.005) as send:
                self.assertTrue(released.wait(1))
                send(2,1)
        self.assertEqual(self.ops.count((6,1)),1)
        self.assertNotIn((2,1),self.ops)

    def test_console_timer_never_leases_or_restores(self):
        def local(*args):
            if args == (6,0):
                self.ops.append(args)
                return 0,struct.pack('<II',0,2)
            return self.call(*args)
        with c.maintained_display(local,True) as send:
            self.assertIs(send,local)
            send(2,1)
        self.assertEqual(self.ops,[(6,0),(2,1)])
        c.hold_display(local,600)
        self.assertEqual(self.ops[2:],[(6,0)])

    def test_verified_setting(self):
        with patch.object(c.subprocess,'check_output') as status:
            for enabled in (True,False):
                status.return_value=f'Screen off in tests: {enabled}\n'
                self.assertEqual(c.read_screen_setting(None),enabled)
            status.return_value='File transfer: ftp'
            with self.assertRaises(RuntimeError):
                c.read_screen_setting(5000)
