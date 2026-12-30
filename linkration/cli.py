"""Command line entry point."""
import argparse
from datetime import timedelta
from decimal import Decimal, InvalidOperation
import ipaddress
from pathlib import Path
import sys
import time
from . import __version__
from .core import GB, MB, utc_now
from .monitor import interfaces, read_counters, probe
from .storage import Store

def gb_bytes(value):
    try:
        n = Decimal(value) * GB
        if not n.is_finite() or n < 0 or n > 10**15 or n != n.to_integral_value():
            raise ValueError()
        return int(n)
    except (InvalidOperation, ValueError):
        raise argparse.ArgumentTypeError("Enter a non-negative GB value (up to 1,000,000).")

def positive(value):
    n = int(value)
    if n <= 0:
        raise argparse.ArgumentTypeError("Must be positive.")
    return n

def numeric_ip(value):
    try:
        return str(ipaddress.ip_address(value))
    except ValueError:
        raise argparse.ArgumentTypeError("Use a numeric IPv4 or IPv6 address.")

def parser():
    p = argparse.ArgumentParser(prog="linkration", description="Local data-budget companion")
    p.add_argument("--version", action="version", version=__version__)
    p.add_argument("--db", type=Path, default=Path.home()/".linkration"/"data.sqlite3", help="Local database path")
    sub = p.add_subparsers(dest="command", required=True)
    sub.add_parser("interfaces", help="List network interfaces")
    setup = sub.add_parser("setup", help="Start a manually configured bundle")
    setup.add_argument("--interface", required=True)
    setup.add_argument("--gb", type=gb_bytes, required=True)
    setup.add_argument("--days", type=positive, required=True)
    setup.add_argument("--used-gb", type=gb_bytes, default=0, help="Previously consumed data")
    setup.add_argument("--replace", action="store_true", help="Delete previous bundle and history")
    sub.add_parser("status", help="Sample usage and display estimate")
    watch = sub.add_parser("watch", help="Sample periodically until Ctrl+C")
    watch.add_argument("--interval", type=positive, default=300, help="Seconds between samples (min 60)")
    watch.add_argument("--probe-ip", type=numeric_ip, action="append", default=[], help="Optional consenting TCP target; max two")
    watch.add_argument("--port", type=positive, default=443)
    report = sub.add_parser("export", help="Export CSV (will not overwrite)")
    report.add_argument("path", type=Path)
    report.add_argument("--kind", choices=["usage","probes"], default="usage")
    return p

def display(s):
    print(f"Interface: {s['interface']}")
    print(f"Observed / initial usage: {s['used']/MB:.2f} MB ({s['percent']:.1f}%)")
    print(f"Estimated remaining: {s['remaining']/MB:.2f} MB")
    print(f"Days remaining: {s['days']} | Daily allowance: {s['allowance']/MB:.2f} MB")
    print(f"Budget: {s['alert']} | Expiry (UTC): {s['expires']}")
    if s["gaps"]:
        print(f"WARNING: {s['gaps']} counter discontinuity event(s); usage may be understated.")
    print("Device interface estimate, not carrier billing data.")

def main(argv=None):
    args = parser().parse_args(argv)
    if args.command == "interfaces":
        print("\n".join(interfaces()))
        return 0
    store = None
    try:
        store = Store(args.db.expanduser())
        if args.command == "setup":
            if args.days > 3650 or args.gb <= 0:
                raise ValueError("Bundle must be positive and duration at most 3650 days.")
            now = utc_now()
            store.setup(args.interface,args.gb,args.used_gb,now,now+timedelta(days=args.days),
                        read_counters(args.interface),args.replace)
            display(store.summary(now))
            return 0
        if args.command == "export":
            store.export(args.path,args.kind)
            print(f"Exported {args.path}")
            return 0
        b = store.bundle()
        if b is None:
            raise ValueError("Run setup first.")
        if args.command == "watch":
            if args.interval < 60 or len(args.probe_ip)>2 or args.port>65535:
                raise ValueError("Use interval >=60 seconds, at most two targets, port 1–65535.")
        while True:
            now = utc_now()
            b = store.bundle()
            if b is None:
                raise ValueError("Bundle unavailable.")
            store.sample(read_counters(b["interface"]),now)
            display(store.summary(now))
            if args.command == "status":
                return 0
            for ip in args.probe_ip:
                ok, ms = probe(ip,args.port)
                store.record_probe(utc_now(), f"{ip}:{args.port}",ok,ms)
                print(f"TCP {ip}:{args.port}: {ms:.1f} ms" if ok else f"TCP {ip}:{args.port}: unavailable")
            time.sleep(args.interval)
    except KeyboardInterrupt:
        print("\nMonitoring stopped.")
        return 0
    except (ValueError, OSError) as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1
    finally:
        if store:
            store.close()
