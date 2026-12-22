import os
import sys
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from autotest import control as c

CONFIG = """en0: flags=8863
    inet 192.168.42.10 netmask 0xffffff00 broadcast 192.168.42.255
utun1: flags=8051
    inet 10.0.0.1 netmask 0xffffff00 broadcast 10.0.0.255
en1: flags=8863
    inet 203.0.113.1 netmask 0xffffff00 broadcast 203.0.113.255
en2: flags=8863
    inet 192.168.0.1 netmask 0xffffff00 broadcast 192.168.42.255
"""


class Discovery(unittest.TestCase):
    def test_private_interface_only(self):
        self.assertEqual(list(c.local_lans(CONFIG)), [('192.168.42.10', c.ipaddress.IPv4Network('192.168.42.0/24'))])

    def test_authenticated_reply(self):
        key = os.urandom(64)
        nonce = os.urandom(16)
        valid = c.discovery_packet(key, nonce, True)
        self.assertEqual(len(valid), 52)
        peer = ('192.168.42.23',6215)
        udp = Mock()
        udp.recvfrom.side_effect = [
            (c.discovery_packet(key,nonce), peer),
            (c.discovery_packet(key,os.urandom(16),True), peer),
            (c.discovery_packet(os.urandom(64),nonce,True), peer),
            (valid, ('192.168.2.23',6215)),
            (valid, (peer[0],123)),
            (valid, peer),
        ]
        with patch.object(c.sys,'platform','darwin'), patch.object(c.subprocess,'check_output',return_value=CONFIG), patch.object(c.os,'urandom',return_value=nonce), patch.object(c.socket,'socket') as sock:
            sock.return_value.__enter__.return_value = udp
            self.assertEqual(list(c.paired_lan(key)),[c.ipaddress.IPv4Address(peer[0])])
        self.assertEqual(udp.recvfrom.call_count,6)
        udp.sendto.assert_called_once_with(c.discovery_packet(key,nonce),('192.168.42.255',6215))
