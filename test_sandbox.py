import json
import tempfile
import unittest
from threading import Thread
from pathlib import Path
from http.client import HTTPConnection
from orders import server


class SandboxTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "test.db"
        self.start()

    def start(self):
        self.api = server(self.path)
        self.addCleanup(self.api.server_close)
        self.addCleanup(self.api.shutdown)
        Thread(target=self.api.serve_forever, args=(0.02,), daemon=True).start()

    def request(self, method, path="/orders", body=None, **headers):
        connection = HTTPConnection(*self.api.server_address, timeout=3)
        try:
            connection.request(
                method, path, body, {"Content-Type": "application/json", **headers}
            )
            response = connection.getresponse()
            return response.status, json.loads(response.read())
        finally:
            connection.close()

    def test_restart(self):
        self.assertEqual(self.request("POST", body='{"quantity":4}')[0], 201)
        self.api.shutdown()
        self.start()
        self.assertEqual(
            self.request("GET"),
            (200, [dict(id=1, quantity=4, total=1000, state="open")]),
        )

    def test_isolated_orders(self):
        for q in (2, 5):
            self.assertEqual(
                self.request("POST", body=json.dumps({"quantity": q}))[0], 201
            )
        self.request("DELETE", "/orders/1")
        self.assertEqual(
            [r["state"] for r in self.request("GET")[1]], ["open", "cancelled"]
        )

    def test_wrong_type(self):
        self.assertEqual(
            self.request("POST", body="{}", **{"Content-Type": "text/plain"})[0], 415
        )

    def test_bad_origin(self):
        self.assertEqual(
            self.request("POST", body='{"quantity":2}', Origin="https://example.org")[
                0
            ],
            403,
        )
        self.assertEqual(self.request("GET"), (200, []))

    def test_bad_length(self):
        self.assertEqual(
            self.request("POST", body="{}", **{"Content-Length": "invalid"})[0], 400
        )
