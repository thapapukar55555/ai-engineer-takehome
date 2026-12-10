import json
import unittest

from judge_outputs import calibration_result, validate_review


class JudgeValidationTests(unittest.TestCase):
    def test_copies_evidence_from_verified_line_numbers(self):
        payload = {"kb_answerable": True, "context": [{"doc_id": "prices", "text": "Basic is NPR 3,500 monthly."}]}
        review = {"claims": [{"claim": "Basic costs 3,500", "supported": True, "evidence": ["prices:1"]}],
                  "answer_complete": True, "refusal_correct": None, "language_match": True}
        result = validate_review(json.dumps(review), payload)
        self.assertIn("3,500", result["claims"][0]["evidence"])

    def test_supporting_quote_must_exist_in_actual_context(self):
        payload = {"kb_answerable": True, "context": [{"doc_id": "prices", "text": "Basic is NPR 3,500 monthly."}]}
        review = {"claims": [{"claim": "Basic costs 4,500", "supported": True, "evidence": ["prices:3"]}],
                  "answer_complete": True, "refusal_correct": None, "language_match": True}
        with self.assertRaises(ValueError):
            validate_review(json.dumps(review), payload)

    def test_refusal_and_completeness_have_separate_denominators(self):
        payload = {"kb_answerable": False, "context": []}
        review = {"claims": [], "answer_complete": True, "refusal_correct": True, "language_match": True}
        result = validate_review(json.dumps(review), payload)
        self.assertIsNone(result["answer_complete"])
        self.assertTrue(result["refusal_correct"])

    def test_unsupported_addition_cannot_be_a_correct_refusal(self):
        payload = {"kb_answerable": False, "context": []}
        review = {"claims": [{"claim": "Technogym equipment", "supported": False, "evidence": []}],
                  "answer_complete": None, "refusal_correct": None, "language_match": True}
        self.assertFalse(validate_review(json.dumps(review), payload)["refusal_correct"])

    def test_judge_cannot_accept_unsupported_calibration_answers(self):
        cases = [{"id": "negative", "expected_grounded": False, "kb_answerable": True}]
        rows = [{"id": "negative", "review": {"claims": [{"supported": True}]}}]
        result = calibration_result(rows, cases)
        self.assertFalse(result["passed"])
        self.assertEqual(result["unsupported_claims_missed"], 1)

    def test_partial_calibration_never_passes(self):
        cases = [{"id": "positive", "expected_grounded": True, "kb_answerable": True}]
        self.assertFalse(calibration_result([], cases)["passed"])
