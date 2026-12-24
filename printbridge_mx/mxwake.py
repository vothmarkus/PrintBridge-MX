#!/usr/bin/python3 -I
"""CUPS backend for a sleeping PrintBridge. Hand off all bytes to CUPS socket."""
import ipaddress
import os
import socket
import sys
import time
from urllib.parse import urlsplit

SOCKET_BACKEND = "/usr/lib/cups/backend/socket"
WAKE_SECONDS = 30


def target(uri):
    parsed = urlsplit(uri)
    host = ipaddress.IPv4Address(parsed.hostname)
    if uri != f"mxwake://{host}:9100" or not host.is_private or host.is_multicast or host.is_unspecified:
        raise ValueError("Invalid PrintBridge destination")
    return str(host), 9100


def wait_for_port(address):
    # The ESP opens TCP only after claiming USB. A zero-byte probe never prints.
    deadline = time.monotonic() + WAKE_SECONDS
    while (remaining := deadline - time.monotonic()) > 0:
        try:
            with socket.create_connection(address, timeout=min(remaining, 1.0)):
                return True
        except OSError:
            time.sleep(max(0, min(0.5, deadline - time.monotonic())))
    return False


def main():
    if len(sys.argv) == 1:  # no device discovery
        return 0
    try:
        address = target(os.environ.get("DEVICE_URI", ""))
    except (ValueError, TypeError):
        print("ERROR: Ungültiges PrintBridge-Druckziel", file=sys.stderr)
        return 4  # CUPS_BACKEND_STOP
    # Keep job-state=processing so the existing UDP monitor can wake the ESP.
    # Do not consume stdin or open the spool file. SIGTERM cancels this wait.
    print("INFO: Warte auf den USB-Drucker (max. 30 s)", file=sys.stderr)
    if not wait_for_port(address):
        print("INFO: Einschaltzeit abgelaufen, CUPS übernimmt", file=sys.stderr)
    uri = f"socket://{address[0]}:{address[1]}"
    os.environ["DEVICE_URI"] = uri
    os.execv(SOCKET_BACKEND, [uri, *sys.argv[1:]])


if __name__ == "__main__":
    sys.exit(main())
