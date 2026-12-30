import unittest
from datetime import datetime, timedelta, timezone
from linkration.core import Counters, counter_delta, budget_summary

NOW = datetime(2026, 12, 30, tzinfo=timezone.utc)

class CoreTests(unittest.TestCase):
    def test_delta(self):
        self.assertEqual(counter_delta(Counters(1,20,50),Counters(1,30,74)),(10,24))

    def test_reboot(self):
        self.assertIsNone(counter_delta(Counters(1,20,50),Counters(2,30,74)))

    def test_reset(self):
        self.assertIsNone(counter_delta(Counters(1,20,50),Counters(1,10,74)))

    def test_budget(self):
        s=budget_summary(5000,1800,NOW+timedelta(days=4),NOW)
        self.assertEqual((s["remaining"],s["allowance"],s["days"]),(3200,800,4))

    def test_limits(self):
        for used,label in [(79,"OK"),(80,"80% WARNING"),(90,"90% WARNING"),(100,"LIMIT REACHED"),(110,"LIMIT REACHED")]:
            with self.subTest(used=used):
                self.assertEqual(budget_summary(100,used,NOW+timedelta(days=1),NOW)["alert"],label)

    def test_expired(self):
        s=budget_summary(100,5,NOW,NOW)
        self.assertEqual((s["days"],s["allowance"],s["alert"]),(0,0,"EXPIRED"))

    def test_partial_day(self):
        self.assertEqual(budget_summary(100,0,NOW+timedelta(hours=1),NOW)["days"],1)

    def test_invalid(self):
        with self.assertRaises(ValueError):
            budget_summary(0,0,NOW,NOW)
