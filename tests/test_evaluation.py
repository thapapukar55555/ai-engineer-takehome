import json
from pathlib import Path
import tempfile
import unittest

import baseline
from evaluate import BaselineAdapter, audit_labels, canonical, field_scores, latency_summary, response_hash, summarize
from pulse.provider import Client


class MetricTests(unittest.TestCase):
    def test_wrong_prediction_is_both_fp_and_fn(self):
        labels = {"x": {"expected_lead_fields": {"phone": "9851234567"}}}
        rows = [{"id": "x", "lead_fields": {"phone": "9861234567"}}]
        score = field_scores(rows, labels)["phone"]
        self.assertEqual((score["tp"], score["fp"], score["fn"]), (0, 1, 1))

    def test_empty_denominators_are_unknown(self):
        score = field_scores([], {})["phone"]
        self.assertIsNone(score["precision"])
        self.assertIsNone(score["recall"])

    def test_phone_normalization_does_not_validate_away_wrong_numbers(self):
        self.assertEqual(canonical("phone", "७७८१९२०३३४"), "7781920334")

    def test_p95_nearest_rank(self):
        self.assertEqual(latency_summary(list(range(1, 21)))["p95"], 19)
        self.assertIsNone(latency_summary([])["mean"])

    def test_reviews_bind_to_reply_and_context(self):
        row = {"id": "x", "reply": "Price is 3500", "context": [{"text": "3500"}]}
        first = response_hash(row)
        row["context"][0]["text"] = "4500"
        self.assertNotEqual(first, response_hash(row))

    def test_unknown_usage_is_not_zero(self):
        row = {"id": "x", "reply": "", "lead_fields": {}, "latency_s": 1,
               "steps": [{"step": "reply", "input_tokens": None, "output_tokens": None, "cost_usd": None, "latency_s": 1, "error": "HTTP 429"}]}
        labels = [{"id": "x", "expected_lead_fields": {}, "kb_answerable": False, "expected_reply_script": "latin"}]
        result = summarize([row], labels, [], False)
        self.assertIsNone(result["cost_usd"]["total"])
        self.assertIsNone(result["tokens"]["input"])
        self.assertIsNone(result["groundedness"]["claim_support_rate"])
        self.assertEqual(result["provider_requests"], 1)

    def test_stale_review_is_unscored(self):
        row = {"id": "x", "reply": "new answer", "lead_fields": {}, "latency_s": 1, "steps": []}
        labels = [{"id": "x", "expected_lead_fields": {}, "kb_answerable": False, "expected_reply_script": "latin"}]
        stale = {"id": "x", "output_sha256": "stale", "claims": [{"supported": True}], "refusal_correct": True}
        result = summarize([row], labels, [stale], False)
        self.assertEqual(result["groundedness"]["reviewed_outputs"], 0)
        self.assertIsNone(result["correct_refusal"]["rate_on_reviewed"])

    def test_audit_preserves_source_and_corrects_bad_phone(self):
        root = Path(__file__).resolve().parents[1]
        records = [json.loads(x) for x in (root / "conversations.jsonl").read_text(encoding="utf-8").splitlines()]
        before = json.dumps(records, ensure_ascii=False)
        corrected, changes = audit_labels(records)
        self.assertEqual(json.dumps(records, ensure_ascii=False), before)
        self.assertIsNone(next(r for r in corrected if r["id"] == "c009")["expected_lead_fields"]["phone"])
        self.assertEqual(len(changes), 4)

    def test_mock_adapter_preserves_baseline_reply_and_branching(self):
        kb = baseline.load_kb()
        original = baseline.handle_message(baseline.Provider(mock=True), kb, baseline.Conversation(), "Which branch has a sauna?")
        client = Client(mock=True)
        adapted = baseline.handle_message(BaselineAdapter(client), kb, baseline.Conversation(), "Which branch has a sauna?")
        self.assertEqual(original["reply"], adapted["reply"])
        self.assertEqual(original["lead_fields"], adapted["lead_fields"])
        self.assertEqual(original["provider_calls"], len(client.steps))


if __name__ == "__main__":
    unittest.main()
