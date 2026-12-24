"""Exercise the wake backend without a printer, real delays or network traffic."""
from contextlib import nullcontext
import os
import unittest
from unittest.mock import patch

import mxwake
import run


class WakeBackend(unittest.TestCase):
    def test_destination(self):
        host = "192.168.1.7"
        self.assertEqual(run.device_uri(host, False), "socket://192.168.1.7:9100")
        self.assertEqual(mxwake.target(run.device_uri(host, True)), (host, 9100))
        for bad in ["mxwake://example.org:9100", "mxwake://192.168.1.7:80",
                    "mxwake://8.8.8.8:9100", "mxwake://user@192.168.1.7:9100"]:
            with self.assertRaises(ValueError):
                mxwake.target(bad)

    def test_grace_period(self):
        for ready_at in (0, 13, 29.5, 90):
            clock = [0.0]

            def advance(delay):
                clock[0] += delay

            def connect(addr, timeout):
                self.assertEqual(addr, ("192.168.1.7", 9100))
                self.assertTrue(0 < timeout <= 1)
                if clock[0] < ready_at:
                    raise ConnectionRefusedError()
                return nullcontext()

            with patch.object(mxwake.time, "monotonic", lambda: clock[0]), \
                 patch.object(mxwake.time, "sleep", advance), \
                 patch.object(mxwake.socket, "create_connection", connect):
                self.assertEqual(mxwake.wait_for_port(("192.168.1.7", 9100)), ready_at < 30)
                self.assertEqual(clock[0], min(30, ready_at))

    def test_handoff(self):
        args = ["12", "test", "sample", "1", "PageSize=A4", "/tmp/example"]
        for ready in (True, False):
            with patch.dict(os.environ, DEVICE_URI="mxwake://192.168.1.7:9100"), \
                 patch.object(mxwake.sys, "argv", ["mxwake", *args]), \
                 patch.object(mxwake, "wait_for_port", return_value=ready), \
                 patch.object(mxwake.os, "execv") as handoff:
                mxwake.main()
                uri = "socket://192.168.1.7:9100"
                self.assertEqual(os.environ["DEVICE_URI"], uri)
                handoff.assert_called_once_with(mxwake.SOCKET_BACKEND, [uri, *args])


if __name__ == "__main__":
    unittest.main()
