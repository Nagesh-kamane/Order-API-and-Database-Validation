"""Execute isolated HTTP tests. Write request and SQL evidence for the preview."""

import json
import sqlite3
import tempfile
import threading
import unittest
from http.client import HTTPConnection
from pathlib import Path
from orders import server

evidence = []
cases = [
    ("Minimum quantity", "POST", 1, 201),
    ("Maximum quantity", "POST", 5, 201),
    ("Standard order", "POST", 3, 201),
    ("Zero units", "POST", 0, 422),
    ("Over the limit", "POST", 6, 422),
    ("Fractional units", "POST", 1.5, 422),
    ("Boolean quantity", "POST", True, 422),
    ("Missing quantity", "POST", None, 422),
    ("Malformed JSON", "POST", "malformed", 400),
    ("Retrieve an order", "GET", 1, 200),
    ("Unknown order", "GET", 99, 404),
    ("Cancel an order", "DELETE", 1, 200),
    ("Repeat cancellation", "DELETE", 1, 200),
    ("Cancel missing order", "DELETE", 99, 404),
]


class OrdersTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = tempfile.TemporaryDirectory()
        cls.path = Path(cls.folder.name) / "test.db"
        cls.api = server(cls.path)
        cls.worker = threading.Thread(target=cls.api.serve_forever, daemon=True)
        cls.worker.start()

    @classmethod
    def tearDownClass(cls):
        cls.api.shutdown()
        cls.worker.join()
        cls.api.server_close()
        cls.folder.cleanup()

    def request(self, method, path, body=None):
        conn = HTTPConnection(*self.api.server_address, timeout=3)
        try:
            conn.request(method, path, body, {"Content-Type": "application/json"})
            response = conn.getresponse()
            self.assertEqual(response.getheader("Content-Type"), "application/json")
            return response.status, json.loads(response.read())
        finally:
            conn.close()

    def check(self, name, method, value, expected):
        with sqlite3.connect(self.path) as db:
            db.execute("DELETE FROM orders")
        route, body = "/orders", None
        if method == "POST":
            body = json.dumps({} if value is None else {"quantity": value})
            if value == "malformed":
                body = '{"quantity":'
        else:
            route += "/" + str(value)
            if value == 1:
                self.assertEqual(
                    self.request("POST", "/orders", '{"quantity":2}')[0], 201
                )
                if name == "Repeat cancellation":
                    self.assertEqual(self.request("DELETE", route)[0], 200)
        actual, payload = self.request(method, route, body)
        with sqlite3.connect(self.path) as db:
            db.row_factory = sqlite3.Row
            rows = [dict(r) for r in db.execute("SELECT * FROM orders ORDER BY id")]
        self.assertEqual(actual, expected)
        if expected >= 400:
            self.assertIn("error", payload)
            self.assertEqual(rows, [])
        else:
            qty = value if method == "POST" else 2
            target = dict(
                id=1,
                quantity=qty,
                total={1: 250, 2: 500, 3: 750, 5: 1250}[qty],
                state="cancelled" if method == "DELETE" else "open",
            )
            self.assertEqual(payload, target)
            self.assertEqual(rows, [target])
        evidence.append(
            dict(
                name=name,
                method=method,
                path=route,
                body=body,
                expected=expected,
                actual=actual,
                response=payload,
                rows=rows,
            )
        )


def make_test(case):
    def test(self):
        self.check(*case)

    return test


for i, case in enumerate(cases, 1):
    setattr(
        OrdersTest,
        "test_%02d_" % i + case[0].lower().replace(" ", "_"),
        make_test(case),
    )

if __name__ == "__main__":
    result = unittest.main(exit=False, verbosity=2)
    if not result.result.wasSuccessful() or len(evidence) != len(cases):
        raise SystemExit(1)
    Path("api_results.json").write_text(
        json.dumps(evidence, indent=2), encoding="utf-8"
    )
