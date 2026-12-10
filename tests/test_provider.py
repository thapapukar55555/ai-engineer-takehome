import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import urllib.error

from pulse.provider import Client, ProviderError, duration_seconds, load_env


class ProviderTests(unittest.TestCase):
    def test_rate_limit_duration_parser(self):
        self.assertAlmostEqual(duration_seconds("1m2.5s"), 62.5)
        self.assertAlmostEqual(duration_seconds("500ms"), 0.5)

    @patch.dict(os.environ, {"GROQ_API_KEY": "test-private-groq-key", "GROQ_REQUEST_INTERVAL_SECONDS": "0"})
    def test_groq_paces_from_provider_token_headers(self):
        client = Client(provider="groq", model="openai/gpt-oss-120b")
        body = {"id": "generation", "usage": {"prompt_tokens": 20, "completion_tokens": 5},
                "choices": [{"finish_reason": "stop", "message": {"content": "hello"}}]}
        def response():
            stream = io.BytesIO(json.dumps(body).encode())
            stream.headers = {"x-ratelimit-remaining-tokens": "100", "x-ratelimit-reset-tokens": "10s"}
            return stream
        with patch("urllib.request.urlopen", side_effect=lambda *a, **kw: response()), patch("time.perf_counter", return_value=100), patch("time.sleep") as sleep:
            client.complete([{"role": "user", "content": "hello"}], "reply")
            client.complete([{"role": "user", "content": "hello again"}], "reply")
        sleep.assert_called_once_with(11)
        self.assertEqual(client.steps[0].rate_limits["x-ratelimit-remaining-tokens"], "100")

    @patch.dict(os.environ, {"GROQ_API_KEY": "test-private-groq-key", "GROQ_REQUEST_INTERVAL_SECONDS": "0"})
    def test_groq_payload_uses_its_endpoint_and_preserves_unknown_billing(self):
        client = Client(provider="groq", model="openai/gpt-oss-120b")
        body = {"id": "generation", "model": "openai/gpt-oss-120b", "usage": {"prompt_tokens": 123, "completion_tokens": 50},
                "choices": [{"finish_reason": "stop", "message": {"content": "hello"}}]}
        with patch("urllib.request.urlopen", return_value=io.BytesIO(json.dumps(body).encode())) as request:
            self.assertEqual(client.complete([{"role": "user", "content": "hello"}], "reply", response_format={"type": "json_object"}), "hello")
        sent = request.call_args.args[0]
        payload = json.loads(sent.data)
        self.assertEqual(sent.full_url, "https://api.groq.com/openai/v1/chat/completions")
        self.assertNotIn("provider", payload)
        self.assertNotIn("usage", payload)
        self.assertEqual(payload["reasoning_effort"], "low")
        self.assertFalse(payload["include_reasoning"])
        self.assertIsNone(client.steps[0].cost_usd)
        self.assertEqual(client.steps[0].provider, "groq")

    @patch.dict(os.environ, {"GROQ_API_KEY": "test-private-groq-key"})
    def test_groq_has_no_implicit_model_fallback(self):
        with self.assertRaises(ValueError):
            Client(provider="groq", model="arbitrary/paid-or-unsupported")

    def test_dotenv_does_not_evaluate_code_or_override_environment(self):
        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ, {"OPENROUTER_MODEL": "existing"}):
            path = Path(directory) / ".env"
            path.write_text("# comment\nOPENROUTER_MODEL=changed\nTEST_LITERAL='$(do-not-execute)'\n", encoding="utf-8")
            load_env(path)
            self.assertEqual(os.environ["OPENROUTER_MODEL"], "existing")
            self.assertEqual(os.environ["TEST_LITERAL"], "$(do-not-execute)")

    @patch.dict(os.environ, {"OPENROUTER_API_KEY": "test-private-key", "REQUEST_INTERVAL_SECONDS": "0"})
    def test_429_has_one_attempt_and_no_secret(self):
        client = Client(model="example/model:free")
        error = urllib.error.HTTPError("https://openrouter.ai", 429, "limited", {}, None)
        with patch("urllib.request.urlopen", side_effect=error) as request:
            with self.assertRaises(ProviderError) as caught:
                client.complete([{"role": "user", "content": "hello"}], "reply")
        self.assertEqual(request.call_count, 1)
        self.assertEqual(len(client.steps), 1)
        self.assertIsNone(client.steps[0].cost_usd)
        self.assertNotIn("test-private-key", str(caught.exception))

    @patch.dict(os.environ, {"OPENROUTER_API_KEY": "test-private-key", "REQUEST_INTERVAL_SECONDS": "0"})
    def test_truncated_response_keeps_billed_usage(self):
        client = Client(model="example/model:free")
        body = {"id": "generation", "model": "resolved", "usage": {"prompt_tokens": 123, "completion_tokens": 50, "cost": 0},
                "choices": [{"finish_reason": "length", "message": {"content": "cut off"}}]}
        with patch("urllib.request.urlopen", return_value=io.BytesIO(json.dumps(body).encode())):
            with self.assertRaises(ProviderError):
                client.complete([{"role": "user", "content": "hello"}], "reply")
        self.assertEqual(client.steps[0].input_tokens, 123)
        self.assertEqual(client.steps[0].cost_usd, 0)

    @patch.dict(os.environ, {"OPENROUTER_API_KEY": "test-private-key"})
    def test_paid_and_random_routes_are_rejected(self):
        for model in ("openrouter/free", "some/paid-model"):
            with self.assertRaises(ValueError):
                Client(model=model)


if __name__ == "__main__":
    unittest.main()
