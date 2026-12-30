"""Observe one network interface; optional opt-in TCP probes."""
import ipaddress
import socket
import time
import psutil
from .core import Counters

def interfaces():
    return sorted(psutil.net_io_counters(pernic=True, nowrap=False))

def read_counters(interface):
    counters = psutil.net_io_counters(pernic=True, nowrap=False)
    if interface not in counters:
        raise ValueError(f"Interface {interface!r} is unavailable; usage not sampled.")
    c = counters[interface]
    return Counters(psutil.boot_time(), c.bytes_sent, c.bytes_recv)

def probe(ip, port=443, timeout=3.0):
    """Numeric address avoids DNS lookup; returns TCP connect time, not ping."""
    addr = ipaddress.ip_address(ip)
    family = socket.AF_INET6 if addr.version == 6 else socket.AF_INET
    start = time.monotonic()
    try:
        with socket.socket(family, socket.SOCK_STREAM) as conn:
            conn.settimeout(timeout)
            conn.connect((str(addr), port))
            return True, (time.monotonic() - start) * 1000
    except OSError:
        return False, None
