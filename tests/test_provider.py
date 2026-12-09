import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import urllib.error

from pulse.provider import Client, ProviderError, load_env


class ProviderTests(unittest.TestCase):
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
