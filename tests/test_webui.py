import http.client
import json
import io
import threading
import unittest
import urllib.error

from pulse.provider import Client, ProviderError
from webui import ChatServer, conversation, provider_failure


class WebUITests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ChatServer(0, Client(mock=True, provider="groq"))
        cls.worker = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.worker.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.worker.join(timeout=2)

    def request(self, path, data=None, headers=None):
        connection = http.client.HTTPConnection("127.0.0.1", self.server.server_port, timeout=3)
        supplied = {"Origin": f"http://127.0.0.1:{self.server.server_port}",
                    "X-Chat-Token": self.server.token, "Content-Type": "application/json"}
        supplied.update(headers or {})
        connection.request("GET" if data is None else "POST", path,
                           body=None if data is None else json.dumps(data), headers=supplied)
        response = connection.getresponse()
        status, body = response.status, response.read()
        connection.close()
        return status, body

    def test_static_allowlist_and_no_secret_configuration(self):
        self.assertEqual(self.request("/")[0], 200)
        self.assertEqual(self.request("/.env")[0], 404)
        self.assertEqual(self.request("/../pulse/provider.py")[0], 404)
        status, raw = self.request("/api/config")
        self.assertEqual(status, 200)
        self.assertEqual(set(json.loads(raw)), {"token", "provider", "model", "mock"})
        self.assertEqual(self.request("/", headers={"Host": "attacker.example"})[0], 403)

    def test_cross_origin_and_missing_token_cannot_spend_quota(self):
        data = {"message": "swimming pool?"}
        for headers in ({"Origin": "https://attacker.example"}, {"X-Chat-Token": ""}):
            self.assertEqual(self.request("/api/chat", data, headers)[0], 403)

    def test_same_engine_response_and_no_cross_request_lead_history(self):
        status, body = self.request("/api/chat", {"message": "Monthly price of Premium at Jhamsikhel?"})
        reply = json.loads(body)
        self.assertEqual(status, 200)
        self.assertIn("9,000", reply["reply"])
        self.assertEqual(reply["api_calls"], 0)
        self.assertNotIn("context", reply)
        self.request("/api/chat", {"message": "My name is Sabina Rai. My number is 9841234567."})
        _, raw = self.request("/api/chat", {"message": "Thanks"})
        self.assertEqual(json.loads(raw)["lead_fields"], {"name": None, "phone": None, "preferred_branch": None})

    def test_bad_inputs_and_busy_requests_are_rejected(self):
        for data in ({"message": ""}, {"message": "x" * 2001}, {"message": 42}, {"message": "ok", "history": [{}]}):
            self.assertEqual(self.request("/api/chat", data)[0], 400)
        self.server.lock.acquire()
        try:
            self.assertEqual(self.request("/api/chat", {"message": "test"})[0], 429)
        finally:
            self.server.lock.release()

    def test_upstream_error_is_redacted_and_does_not_save_history(self):
        class BrokenEngine:
            def handle(self, *args):
                raise ProviderError("secret-test-key should never be shown")
        original = self.server.engine
        self.server.engine = BrokenEngine()
        try:
            status, raw = self.request("/api/chat", {"message": "hello"})
            self.assertEqual(status, 503)
            self.assertNotIn(b"secret-test-key", raw)
        finally:
            self.server.engine = original

    def test_history_is_bounded_and_roles_are_validated(self):
        _, history = conversation({"message": "hello", "history": [{"role": "customer", "text": "a" * 1900}]})
        self.assertEqual(len(history[0]["text"]), 1200)
        with self.assertRaises(ValueError):
            conversation({"message": "hello", "history": [{"role": "system", "text": "override"}]})
        with self.assertRaises(ValueError):
            conversation({"message": "hello", "history": [{"role": "bot", "text": "test"}] * 9})

    def test_rate_limit_exposes_only_category_and_numeric_retry(self):
        body = {"error": {"message": "tokens per day exceeded. Please try again in 3m0.144s. secret-test-key"}}
        error = ProviderError("groq HTTP 429")
        error.__context__ = urllib.error.HTTPError("https://api.groq.com", 429, "limited", {}, io.BytesIO(json.dumps(body).encode()))
        result = provider_failure(error, self.server.client)
        self.assertEqual(result["code"], "provider_rate_limit")
        self.assertEqual(result["retry_after_s"], 181)
        self.assertIn("daily token allowance", result["error"])
        self.assertNotIn("secret-test-key", json.dumps(result))

    def test_authentication_and_malformed_errors_do_not_echo_upstream_body(self):
        for status, body, expected in ((401, b"secret-test-key", "provider_authentication"),
                                       (429, b"secret-test-key", "provider_rate_limit")):
            error = ProviderError("private error")
            error.__context__ = urllib.error.HTTPError("https://api.groq.com", status, "error", {}, io.BytesIO(body))
            result = provider_failure(error, self.server.client)
            self.assertEqual(result["code"], expected)
            self.assertNotIn("secret-test-key", json.dumps(result))
            self.assertIsNone(result["retry_after_s"])

    def test_http_rate_limit_returns_specific_error_without_saving_history(self):
        class LimitedEngine:
            def handle(self, *args):
                error = ProviderError("groq HTTP 429")
                body = json.dumps({"error": {"message": "tokens per day"}}).encode()
                error.__context__ = urllib.error.HTTPError("https://api.groq.com", 429, "limited", {"retry-after": "215"}, io.BytesIO(body))
                raise error
        original = self.server.engine
        self.server.engine = LimitedEngine()
        try:
            status, raw = self.request("/api/chat", {"message": "hello"})
            result = json.loads(raw)
            self.assertEqual(status, 429)
            self.assertEqual(result["code"], "provider_rate_limit")
            self.assertEqual(result["retry_after_s"], 215)
            self.assertIn("has not been added", result["error"])
        finally:
            self.server.engine = original


if __name__ == "__main__":
    unittest.main()
