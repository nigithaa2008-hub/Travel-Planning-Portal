"""Storage and validation for the Travel Planning Portal."""
import math
import sqlite3
from datetime import date

DESTINATIONS = {
    "Goa": "Beaches, seafood and Portuguese-era churches.",
    "Jaipur": "Forts, palaces and colourful bazaars.",
    "Munnar": "Tea gardens and cool hill weather.",
    "Ooty": "Nilgiri hills, lakes and a heritage toy train.",
    "Varanasi": "River ghats, temples and evening aarti.",
}

SCHEMA = """
CREATE TABLE IF NOT EXISTS trips (
    id INTEGER PRIMARY KEY, name TEXT NOT NULL, destination TEXT NOT NULL,
    start TEXT NOT NULL, end TEXT NOT NULL, budget REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS activities (
    id INTEGER PRIMARY KEY,
    trip_id INTEGER NOT NULL REFERENCES trips(id) ON DELETE CASCADE,
    day TEXT NOT NULL, time TEXT NOT NULL, title TEXT NOT NULL, cost REAL NOT NULL
);
"""


def _text(value, label):
    value = value.strip()
    if not value or len(value) > 100:
        raise ValueError(f"{label} must be 1 to 100 characters.")
    return value


def _money(value, label):
    try:
        amount = float(value)
    except ValueError:
        raise ValueError(f"{label} must be a number.") from None
    if not math.isfinite(amount) or amount < 0:
        raise ValueError(f"{label} must be 0 or more.")
    return amount


def _date(value):
    try:
        return date.fromisoformat(value)
    except ValueError:
        raise ValueError("Enter a valid date.") from None


class TravelDB:
    def __init__(self, path="travel.db"):
        self.conn = sqlite3.connect(path)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys = ON")
        self.conn.executescript(SCHEMA)

    def add_trip(self, name, destination, start, end, budget):
        name = _text(name, "Trip name")
        destination = _text(destination, "Destination")
        first, last = _date(start), _date(end)
        if last < first:
            raise ValueError("End date cannot be before start date.")
        with self.conn:
            cur = self.conn.execute(
                "INSERT INTO trips (name, destination, start, end, budget)"
                " VALUES (?, ?, ?, ?, ?)",
                (name, destination, first.isoformat(), last.isoformat(),
                 _money(budget, "Budget")),
            )
        return cur.lastrowid

    def trips(self):
        return self.conn.execute("SELECT * FROM trips ORDER BY start, id").fetchall()

    def trip(self, trip_id):
        return self.conn.execute("SELECT * FROM trips WHERE id = ?", (trip_id,)).fetchone()

    def add_activity(self, trip_id, day, time, title, cost):
        trip = self.trip(trip_id)
        if trip is None:
            raise ValueError("Trip not found.")
        day = _date(day).isoformat()
        if not trip["start"] <= day <= trip["end"]:
            raise ValueError("Activity date must be within the trip dates.")
        with self.conn:
            self.conn.execute(
                "INSERT INTO activities (trip_id, day, time, title, cost)"
                " VALUES (?, ?, ?, ?, ?)",
                (trip_id, day, time.strip()[:5], _text(title, "Activity"),
                 _money(cost, "Cost")),
            )

    def activities(self, trip_id):
        return self.conn.execute(
            "SELECT * FROM activities WHERE trip_id = ? ORDER BY day, time, id",
            (trip_id,),
        ).fetchall()

    def spent(self, trip_id):
        return self.conn.execute(
            "SELECT COALESCE(SUM(cost), 0) FROM activities WHERE trip_id = ?",
            (trip_id,),
        ).fetchone()[0]

    def delete_activity(self, trip_id, activity_id):
        with self.conn:
            self.conn.execute(
                "DELETE FROM activities WHERE id = ? AND trip_id = ?",
                (activity_id, trip_id),
            )

    def delete_trip(self, trip_id):
        with self.conn:
            self.conn.execute("DELETE FROM trips WHERE id = ?", (trip_id,))
