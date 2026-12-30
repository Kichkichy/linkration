import unittest
from unittest.mock import patch, MagicMock
from linkration.monitor import probe, read_counters
from linkration.cli import gb_bytes, numeric_ip
import argparse

class MonitorTests(unittest.TestCase):
    @patch("linkration.monitor.socket.socket")
    def test_success(self,sock):
        socket=MagicMock()
        sock.return_value.__enter__.return_value=socket
        ok,ms=probe("192.0.2.1")
        self.assertTrue(ok)
        self.assertGreaterEqual(ms,0)
        socket.connect.assert_called_once_with(("192.0.2.1",443))

    @patch("linkration.monitor.socket.socket")
    def test_failure(self,sock):
        sock.return_value.__enter__.return_value.connect.side_effect=OSError()
        self.assertEqual(probe("192.0.2.1"),(False,None))

    def test_invalid_ip(self):
        with self.assertRaises(argparse.ArgumentTypeError):
            numeric_ip("example.com")

    def test_bytes(self):
        self.assertEqual(gb_bytes("1.8"),1800000000)
        for v in ["-1","NaN","Infinity","abc"]:
            with self.subTest(v=v):
                with self.assertRaises(argparse.ArgumentTypeError):
                    gb_bytes(v)

    @patch("linkration.monitor.psutil.net_io_counters",return_value={})
    def test_missing_interface(self,_):
        with self.assertRaises(ValueError):
            read_counters("missing")
