import io
import json
import os
import unittest
from unittest.mock import patch

from resume_free import quota_remaining


class FreeQuotaTests(unittest.TestCase):
    @patch.dict(os.environ, {"OPENROUTER_API_KEY": "test-key"})
    def test_reads_only_reported_free_request_allowance(self):
        body = {"data": {"label": "secret label must not be printed", "free_model_daily_requests": {"remaining": 17}}}
        with patch("urllib.request.urlopen", return_value=io.BytesIO(json.dumps(body).encode())):
            self.assertEqual(quota_remaining(), 17)

    @patch.dict(os.environ, {"OPENROUTER_API_KEY": "test-key"})
    def test_missing_or_invalid_quota_fails_closed(self):
        for body in ({"data": {}}, {"data": {"free_model_daily_requests": {"remaining": -1}}}):
            with patch("urllib.request.urlopen", return_value=io.BytesIO(json.dumps(body).encode())):
                with self.assertRaises(ValueError):
                    quota_remaining()


if __name__ == "__main__":
    unittest.main()
