import unittest

from estimate_cost import estimate

PRICES = {"provider": "groq", "model": "test", "input_usd_per_million": 1,
          "cached_input_usd_per_million": 0.5, "output_usd_per_million": 2}


class CostEstimateTests(unittest.TestCase):
    def test_uses_separate_input_output_prices_and_step_attribution(self):
        rows = [{"steps": [{"provider": "groq", "model": "test", "step": "reply", "input_tokens": 1000, "output_tokens": 100}]}]
        result = estimate(rows, PRICES)
        self.assertAlmostEqual(result["total"]["total_usd_no_input_cached"], 0.0012)
        self.assertAlmostEqual(result["total"]["total_usd_all_input_cached"], 0.0007)
        self.assertEqual(result["by_step"]["reply"]["requests"], 1)

    def test_unknown_usage_does_not_become_zero_total(self):
        rows = [{"steps": [{"provider": "groq", "model": "test", "step": "reply", "input_tokens": None, "output_tokens": None}]}]
        result = estimate(rows, PRICES)
        self.assertIsNone(result["total"]["total_usd_no_input_cached"])
        self.assertEqual(result["total"]["unknown_usage_requests"], 1)

    def test_refuses_mixed_models(self):
        rows = [{"steps": [{"provider": "groq", "model": "other", "step": "reply", "input_tokens": 1, "output_tokens": 1}]}]
        with self.assertRaises(ValueError):
            estimate(rows, PRICES)
