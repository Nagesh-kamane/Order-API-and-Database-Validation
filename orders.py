"""Local order service with a disposable SQLite database. All amounts are whole rupees."""

import json
import sqlite3
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlsplit


class Orders(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def reply(self, status, data):
        body = json.dumps(data).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def handle_order(self):
        parts = urlsplit(self.path).path.strip("/").split("/")
        with sqlite3.connect(self.server.db) as db:
            db.row_factory = sqlite3.Row
            if parts == ["orders"] and self.command == "POST":
                size = int(self.headers.get("Content-Length", 0))
                if size < 1 or size > 4096:
                    return self.reply(400, {"error": "invalid size"})
                try:
                    data = json.loads(self.rfile.read(size))
                except (ValueError, UnicodeError):
                    return self.reply(400, {"error": "invalid JSON"})
                qty = data.get("quantity") if isinstance(data, dict) else None
                if type(qty) is not int or not 1 <= qty <= 5:
                    return self.reply(
                        422, {"error": "quantity must be an integer from 1 to 5"}
                    )
                number = db.execute(
                    "INSERT INTO orders(quantity,total,state) VALUES (?,?,'open')",
                    (qty, 250 * qty),
                ).lastrowid
                status = 201
            elif (
                len(parts) == 2
                and parts[0] == "orders"
                and parts[1].isdigit()
                and len(parts[1]) < 10
                and self.command in ("GET", "DELETE")
            ):
                number = int(parts[1])
                status = 200
                if self.command == "DELETE":
                    db.execute(
                        "UPDATE orders SET state='cancelled' WHERE id=?", (number,)
                    )
            else:
                return self.reply(404, {"error": "order not found"})
            row = db.execute("SELECT * FROM orders WHERE id=?", (number,)).fetchone()
            db.commit()
            if row is None:
                return self.reply(404, {"error": "order not found"})
            return self.reply(status, dict(row))

    do_GET = do_POST = do_DELETE = handle_order


def server(db_path):
    with sqlite3.connect(db_path) as db:
        db.execute(
            "CREATE TABLE orders(id INTEGER PRIMARY KEY, quantity INTEGER, total INTEGER, state TEXT)"
        )
    api = HTTPServer(("127.0.0.1", 0), Orders)
    api.db = db_path
    return api
