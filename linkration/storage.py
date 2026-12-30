"""SQLite storage. One active manually selected bundle and interface."""
import csv
import sqlite3
from datetime import datetime
from pathlib import Path
from .core import Counters, counter_delta, budget_summary

SCHEMA = """
CREATE TABLE IF NOT EXISTS bundle (
  id INTEGER PRIMARY KEY CHECK(id=1), interface TEXT NOT NULL, limit_bytes INTEGER NOT NULL,
  initial_used INTEGER NOT NULL, started TEXT NOT NULL, expires TEXT NOT NULL,
  boot REAL NOT NULL, sent INTEGER NOT NULL, received INTEGER NOT NULL,
  used INTEGER NOT NULL, gaps INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS samples (
  id INTEGER PRIMARY KEY, observed_at TEXT NOT NULL, sent INTEGER, received INTEGER,
  note TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS probes (
  id INTEGER PRIMARY KEY, observed_at TEXT NOT NULL, target TEXT NOT NULL,
  reachable INTEGER NOT NULL, latency_ms REAL
);
"""

class Store:
    def __init__(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(path, timeout=10)
        self.db.row_factory = sqlite3.Row
        self.db.executescript(SCHEMA)

    def close(self):
        self.db.close()

    def bundle(self):
        return self.db.execute("SELECT * FROM bundle WHERE id=1").fetchone()

    def setup(self, interface, limit, initial_used, now, expires, counters, replace=False):
        if not interface or limit <= 0 or initial_used < 0 or expires <= now:
            raise ValueError("Invalid bundle configuration")
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            if self.bundle() and not replace:
                raise ValueError("A bundle already exists. Export it first, or use --replace.")
            self.db.execute("DELETE FROM samples")
            self.db.execute("DELETE FROM probes")
            self.db.execute("DELETE FROM bundle")
            self.db.execute(
                "INSERT INTO bundle VALUES (1,?,?,?,?,?,?,?,?,?,0)",
                (interface, limit, initial_used, now.isoformat(), expires.isoformat(),
                 counters.boot, counters.sent, counters.received, initial_used))

    def sample(self, counters, now):
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            b = self.bundle()
            if not b:
                raise ValueError("Set up a bundle first.")
            prev = Counters(b["boot"], b["sent"], b["received"])
            delta = counter_delta(prev, counters)
            if delta is None:
                self.db.execute("UPDATE bundle SET gaps=gaps+1 WHERE id=1")
                self.db.execute("INSERT INTO samples(observed_at,note) VALUES (?,?)",
                                (now.isoformat(), "counter reset / reboot: usage unknown"))
            else:
                self.db.execute("UPDATE bundle SET used=used+? WHERE id=1", (sum(delta),))
                self.db.execute("INSERT INTO samples(observed_at,sent,received,note) VALUES (?,?,?,?)",
                                (now.isoformat(), *delta, "observed"))
            self.db.execute("UPDATE bundle SET boot=?,sent=?,received=? WHERE id=1",
                            (counters.boot, counters.sent, counters.received))
            return delta

    def summary(self, now):
        b = self.bundle()
        if not b:
            raise ValueError("Set up a bundle first.")
        result = budget_summary(b["limit_bytes"], b["used"], datetime.fromisoformat(b["expires"]), now)
        return dict(result, interface=b["interface"], gaps=b["gaps"], expires=b["expires"])

    def record_probe(self, now, target, reachable, latency):
        with self.db:
            self.db.execute("INSERT INTO probes(observed_at,target,reachable,latency_ms) VALUES (?,?,?,?)",
                            (now.isoformat(), target, int(reachable), latency))

    def export(self, path, kind):
        if kind == "usage":
            query = "SELECT observed_at,sent,received,note FROM samples ORDER BY id"
            headers = ["observed_at","sent","received","note"]
        elif kind == "probes":
            query = "SELECT observed_at,target,reachable,latency_ms FROM probes ORDER BY id"
            headers = ["observed_at","target","reachable","latency_ms"]
        else:
            raise ValueError("Unknown report kind")
        with open(path, "x", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(headers)
            writer.writerows(self.db.execute(query))
