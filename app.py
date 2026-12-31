"""Travel Planning Portal: python app.py, then open http://127.0.0.1:8000"""
import re
import secrets
from html import escape
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs

from db import DESTINATIONS, TravelDB

TOKEN = secrets.token_hex(16)  # blocks forms submitted from other websites

STYLE = """
body{font-family:system-ui,sans-serif;background:#f2f6f8;color:#17252a;
     max-width:760px;margin:auto;padding:16px}
a{color:#0b6e75} .card{background:#fff;border-radius:10px;padding:16px;margin:12px 0}
input,select,button{font:inherit;padding:8px;margin:4px 0;max-width:100%}
button{background:#0b6e75;color:#fff;border:0;border-radius:6px;cursor:pointer}
label{display:block} .error{color:#b00020}
"""


def page(title, body):
    return (
        "<!doctype html><html lang='en'><meta charset='utf-8'>"
        "<meta name='viewport' content='width=device-width,initial-scale=1'>"
        f"<title>{escape(title)}</title><style>{STYLE}</style>"
        f"<h1><a href='/'>Travel Planning Portal</a></h1>{body}</html>"
    )


def form(action, fields, button):
    return (f"<form method='post' action='{action}'>"
            f"<input type='hidden' name='token' value='{TOKEN}'>"
            f"{fields}<button>{button}</button></form>")


def field(label, name, kind="text", extra=""):
    return f"<label>{label} <input type='{kind}' name='{name}' {extra}></label>"


def home_page(db, error=""):
    places = "".join(f"<li><b>{n}</b>: {d}</li>" for n, d in DESTINATIONS.items())
    trips = "".join(
        f"<li><a href='/trip/{t['id']}'>{escape(t['name'])}</a>, "
        f"{escape(t['destination'])} ({t['start']} to {t['end']})</li>"
        for t in db.trips()
    ) or "<li>No trips yet.</li>"
    options = "".join(f"<option value='{n}'>" for n in DESTINATIONS)
    fields = (
        field("Trip name", "name", extra="required maxlength='100'")
        + field("Destination", "destination", extra="list='places' required")
        + f"<datalist id='places'>{options}</datalist>"
        + field("Start date", "start", "date", "required")
        + field("End date", "end", "date", "required")
        + field("Budget (₹)", "budget", "number", "min='0' step='0.01' required")
    )
    return page("Travel Planning Portal", (
        f"<p class='error'>{escape(error)}</p>"
        f"<div class='card'><h2>My trips</h2><ul>{trips}</ul></div>"
        f"<div class='card'><h2>Plan a new trip</h2>{form('/trips', fields, 'Create trip')}</div>"
        f"<div class='card'><h2>Popular destinations</h2><ul>{places}</ul></div>"
    ))


def trip_page(db, trip, error=""):
    tid = trip["id"]
    spent = db.spent(tid)
    left = trip["budget"] - spent
    items = "".join(
        f"<li>{a['day']} {escape(a['time'])} <b>{escape(a['title'])}</b> "
        f"₹{a['cost']:,.2f}"
        + form(f"/trip/{tid}/remove/{a['id']}", "", "Remove") + "</li>"
        for a in db.activities(tid)
    ) or "<li>Nothing planned yet.</li>"
    limits = f"required min='{trip['start']}' max='{trip['end']}'"
    fields = (
        field("Date", "day", "date", limits)
        + field("Time", "time", "time")
        + field("Activity", "title", extra="required maxlength='100'")
        + field("Cost (₹)", "cost", "number", "min='0' step='0.01' value='0' required")
    )
    return page(trip["name"], (
        f"<p class='error'>{escape(error)}</p>"
        f"<div class='card'><h2>{escape(trip['name'])}</h2>"
        f"<p>{escape(trip['destination'])}, {trip['start']} to {trip['end']}</p>"
        f"<p>Budget ₹{trip['budget']:,.2f} | Planned ₹{spent:,.2f} | "
        f"{'Remaining' if left >= 0 else 'Over budget by'} ₹{abs(left):,.2f}</p></div>"
        f"<div class='card'><h2>Itinerary</h2><ul>{items}</ul></div>"
        f"<div class='card'><h2>Add activity</h2>"
        f"{form(f'/trip/{tid}/add', fields, 'Add')}</div>"
        + form(f"/trip/{tid}/delete", "", "Delete this trip")
    ))


class Handler(BaseHTTPRequestHandler):
    db = None

    def reply(self, html, status=200):
        data = html.encode()
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def redirect(self, location):
        self.send_response(303)
        self.send_header("Location", location)
        self.end_headers()

    def not_found(self):
        self.reply(page("Not found", "<p>Page not found.</p>"), 404)

    def do_GET(self):
        if self.path == "/":
            return self.reply(home_page(self.db))
        match = re.fullmatch(r"/trip/(\d{1,9})", self.path)
        trip = match and self.db.trip(int(match[1]))
        if not trip:
            return self.not_found()
        self.reply(trip_page(self.db, trip))

    def do_POST(self):
        length = int(self.headers.get("Content-Length") or 0)
        if not 0 < length <= 10_000:
            return self.reply(page("Error", "<p>Invalid request.</p>"), 400)
        parsed = parse_qs(self.rfile.read(length).decode(errors="replace"))
        data = {key: values[0] for key, values in parsed.items()}
        if data.get("token") != TOKEN:
            return self.reply(page("Error", "<p>Reload the page and try again.</p>"), 403)

        if self.path == "/trips":
            try:
                new_id = self.db.add_trip(*(data.get(k, "") for k in
                    ("name", "destination", "start", "end", "budget")))
            except ValueError as error:
                return self.reply(home_page(self.db, str(error)), 400)
            return self.redirect(f"/trip/{new_id}")

        match = re.fullmatch(r"/trip/(\d{1,9})/(add|delete|remove/(\d{1,9}))", self.path)
        trip = match and self.db.trip(int(match[1]))
        if not trip:
            return self.not_found()
        tid = trip["id"]
        if match[2] == "delete":
            self.db.delete_trip(tid)
            return self.redirect("/")
        if match[2] == "add":
            try:
                self.db.add_activity(tid, *(data.get(k, "") for k in
                    ("day", "time", "title", "cost")))
            except ValueError as error:
                return self.reply(trip_page(self.db, trip, str(error)), 400)
        else:
            self.db.delete_activity(tid, int(match[3]))
        self.redirect(f"/trip/{tid}")


def main():
    Handler.db = TravelDB()
    server = HTTPServer(("127.0.0.1", 8000), Handler)
    print("Open http://127.0.0.1:8000 (Ctrl+C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("Stopped.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
