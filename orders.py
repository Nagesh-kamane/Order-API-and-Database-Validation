"""Local order service. Amounts are whole rupees. Run python orders.py to open a sandbox."""

import argparse
import json
import sqlite3
import tempfile
from contextlib import closing
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit


class Orders(BaseHTTPRequestHandler):
    timeout = 10

    def log_message(self, *args):
        pass

    def send_body(self, status, kind, body):
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def reply(self, status, data):
        self.send_body(status, "application/json", json.dumps(data).encode())

    def handle_order(self):
        address = "127.0.0.1:" + str(self.server.server_port)
        if (
            self.headers.get("Host") != address
            or self.headers.get("Origin", "http://" + address) != "http://" + address
        ):
            return self.reply(403, {"error": "use the printed loopback URL"})
        path = urlsplit(self.path).path
        if path == "/" and self.command == "GET":
            body = Path(__file__).with_name("index.html").read_bytes()
            return self.send_body(200, "text/html; charset=utf-8", body)
        parts = path.strip("/").split("/")
        with closing(sqlite3.connect(self.server.db)) as db, db:
            db.row_factory = sqlite3.Row
            if parts == ["orders"] and self.command == "GET":
                rows = db.execute("SELECT * FROM orders ORDER BY id DESC").fetchall()
                return self.reply(200, [dict(row) for row in rows])
            if parts == ["orders"] and self.command == "POST":
                if self.headers.get_content_type() != "application/json":
                    return self.reply(415, {"error": "send application/json"})
                size = self.headers.get("Content-Length", "")
                if (
                    not size.isascii()
                    or not size.isdecimal()
                    or len(size) > 5
                    or not 1 <= int(size) <= 4096
                ):
                    return self.reply(400, {"error": "invalid size"})
                try:
                    data = json.loads(self.rfile.read(int(size)))
                except (ValueError, RecursionError):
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
                and parts[1].isascii()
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


def server(db_path, port=0):
    with closing(sqlite3.connect(db_path)) as db:
        db.execute("""CREATE TABLE IF NOT EXISTS orders(
            id INTEGER PRIMARY KEY, quantity INTEGER NOT NULL CHECK(quantity BETWEEN 1 AND 5),
            total INTEGER NOT NULL CHECK(total = quantity * 250),
            state TEXT NOT NULL CHECK(state IN ('open','cancelled')))""")
    api = ThreadingHTTPServer(("127.0.0.1", port), Orders)
    api.db = db_path
    return api


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--port", type=int, default=0, help="Local port, or 0 for automatic selection"
    )
    parser.add_argument(
        "--db", type=Path, help="Optional path to a dedicated persistent SQLite file"
    )
    args = parser.parse_args()
    with (
        tempfile.TemporaryDirectory() as folder,
        server(args.db or Path(folder) / "demo.db", args.port) as api,
    ):
        print(f"Open http://127.0.0.1:{api.server_port}/  (Ctrl+C to stop)", flush=True)
        try:
            api.serve_forever()
        except KeyboardInterrupt:
            pass
