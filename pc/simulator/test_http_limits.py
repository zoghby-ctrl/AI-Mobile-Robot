"""HTTP handler checks for request-size validation."""
import json
import threading
import unittest
import urllib.error
import urllib.request

if __package__:
    from . import simulator as s
else:
    import simulator as s


class HttpLimitsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = s.make_server(s.Simulator(), port=0)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base = f"http://127.0.0.1:{cls.server.server_address[1]}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=2)

    def post_raw(self, path, data):
        req = urllib.request.Request(self.base + path, data=data, method="POST",
                                     headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=3) as response:
                return response.status, json.loads(response.read())
        except urllib.error.HTTPError as exc:
            return exc.code, json.loads(exc.read())

    def test_oversized_body_rejected(self):
        status, body = self.post_raw("/heartbeat", b"x" * (s.MAX_REQUEST_BYTES + 1))
        self.assertEqual(status, 413)
        self.assertEqual(body, {"accepted": False, "reason": "payload_too_large"})

    def test_body_at_limit_is_processed(self):
        payload = b"{}" + b" " * (s.MAX_REQUEST_BYTES - 2)
        status, body = self.post_raw("/heartbeat", payload)
        self.assertEqual(status, 200)
        self.assertEqual(body, {"accepted": True, "reason": None})

    def test_normal_heartbeat_still_works(self):
        status, body = self.post_raw("/heartbeat", b"{}")
        self.assertEqual(status, 200)
        self.assertEqual(body, {"accepted": True, "reason": None})

    def test_malformed_json_uses_shared_reason(self):
        for raw in (b"", b"{", b'{"confidence": NaN}'):
            with self.subTest(raw=raw):
                self.assertEqual(
                    self.post_raw("/command", raw),
                    (400, {"accepted": False, "reason": "invalid_json"}),
                )


if __name__ == "__main__":
    unittest.main()
