"""Run with: python -m unittest -v"""
import unittest

from db import TravelDB


class TravelTests(unittest.TestCase):
    def setUp(self):
        self.db = TravelDB(":memory:")
        self.addCleanup(self.db.conn.close)
        self.trip = self.db.add_trip("Holiday", "Goa", "2027-01-10", "2027-01-12", "10000")

    def test_budget_total(self):
        self.db.add_activity(self.trip, "2027-01-10", "09:00", "Beach", "500")
        self.db.add_activity(self.trip, "2027-01-11", "", "Museum", "250")
        self.assertEqual(self.db.spent(self.trip), 750)

    def test_end_before_start(self):
        with self.assertRaises(ValueError):
            self.db.add_trip("X", "Goa", "2027-01-12", "2027-01-10", "100")

    def test_bad_budget(self):
        for value in ("-1", "nan", "abc"):
            with self.assertRaises(ValueError):
                self.db.add_trip("X", "Goa", "2027-01-10", "2027-01-12", value)

    def test_activity_outside_trip(self):
        with self.assertRaises(ValueError):
            self.db.add_activity(self.trip, "2027-02-01", "", "Late", "0")

    def test_delete_trip_removes_activities(self):
        self.db.add_activity(self.trip, "2027-01-10", "", "Beach", "500")
        self.db.delete_trip(self.trip)
        self.assertEqual(self.db.activities(self.trip), [])


if __name__ == "__main__":
    unittest.main()
