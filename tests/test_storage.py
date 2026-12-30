import unittest
import tempfile
from pathlib import Path
from datetime import datetime, timedelta, timezone
from linkration.core import Counters
from linkration.storage import Store

NOW = datetime(2026,12,30,tzinfo=timezone.utc)

class StorageTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name)/"data.sqlite3"
        self.store = Store(self.path)
        self.store.setup("eth0",1000,100,NOW,NOW+timedelta(days=4),Counters(1,10,20))

    def tearDown(self):
        self.store.close()
        self.temp.cleanup()

    def test_initial(self):
        self.assertEqual(self.store.summary(NOW)["used"],100)

    def test_samples(self):
        self.store.sample(Counters(1,20,40),NOW)
        self.store.sample(Counters(1,30,50),NOW)
        self.assertEqual(self.store.summary(NOW)["used"],150)

    def test_reset_gap(self):
        self.store.sample(Counters(2,1,2),NOW)
        self.assertEqual(self.store.summary(NOW)["gaps"],1)
        self.assertEqual(self.store.summary(NOW)["used"],100)

    def test_persistence(self):
        self.store.sample(Counters(1,20,40),NOW)
        self.store.close()
        self.store=Store(self.path)
        self.assertEqual(self.store.summary(NOW)["used"],130)

    def test_replace_protected(self):
        with self.assertRaises(ValueError):
            self.store.setup("eth0",2000,0,NOW,NOW+timedelta(days=7),Counters(1,10,20))

    def test_usage_report(self):
        self.store.sample(Counters(1,20,40),NOW)
        path=Path(self.temp.name)/"usage.csv"
        self.store.export(path,"usage")
        self.assertIn("10,20,observed",path.read_text())
        with self.assertRaises(FileExistsError):
            self.store.export(path,"usage")

    def test_probe_report(self):
        self.store.record_probe(NOW,"192.0.2.1:443",False,None)
        path=Path(self.temp.name)/"probes.csv"
        self.store.export(path,"probes")
        self.assertIn("192.0.2.1:443,0,",path.read_text())
