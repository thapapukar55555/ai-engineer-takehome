import json
from pathlib import Path
import unittest
from unittest.mock import patch

from pulse.engine import Engine, compact, unsupported_amount, wrong_romanized_language, LANGUAGE_ERROR
from pulse.retrieval import Retriever
from pulse.leads import language_mode

ROOT = Path(__file__).resolve().parents[1]


class FakeClient:
    def __init__(self, output):
        self.output = output
        self.calls = []

    def complete(self, messages, *args, **kwargs):
        self.calls.append(messages)
        return self.output


class EngineTests(unittest.TestCase):
    def setUp(self):
        # Exercise the general model validator even when a FAQ has a local route.
        route = patch("pulse.engine.policy_reply", return_value=None)
        route.start()
        self.addCleanup(route.stop)

    def test_romanized_prompt_and_branch_spellings_override_english_history(self):
        client = FakeClient(json.dumps({"status": "answered", "reply": "Ho, eSewa bata tirna milchha.",
            "evidence": [{"doc_id": "13-payment-methods.md"}]}))
        result = Engine(ROOT, client).handle("esewa bata tirna milcha?", [{"role": "bot", "text": "Yes, we accept eSewa."}])
        self.assertEqual(result["status"], "answered")
        self.assertIn("This is NOT English", client.calls[0][0]["content"])
        payload = json.loads(client.calls[0][1]["content"])
        self.assertEqual(payload["branch_spellings"]["Baluwatar"], "Baluwatar")
        self.assertEqual(len(client.calls), 1)

    def test_english_or_devanagari_draft_does_not_reach_romanized_customer(self):
        for reply in ("Yes.", "Yes, you can pay with eSewa.", "Ho, you can pay with eSewa.", "इसेवाबाट तिर्न मिल्छ।"):
            client = FakeClient(json.dumps({"status": "answered", "reply": reply,
                "evidence": [{"doc_id": "13-payment-methods.md"}]}))
            result = Engine(ROOT, client).handle("esewa bata tirna milcha?", [])
            self.assertEqual(result["validation_error"], LANGUAGE_ERROR)
            self.assertIn("romanized Nepali ma", result["reply"])
            self.assertNotIn("you can", result["reply"])
            self.assertEqual(len(client.calls), 1)

    def test_romanized_language_check_keeps_brands_amounts_and_natural_variants(self):
        for text in ("Ho, eSewa bata tirna milchha.", "Sauna Thamel ma chhaina. Premium ma matra samabesh chha.",
                     "Ek PT session ko NPR 1,200 parchha.", "Kripaya desk ma samparka garnuhos.",
                     "Ho, eSewa bata tirna milchha. Pulse Fitness Nepal eSewa accept garcha."):
            self.assertFalse(wrong_romanized_language(text))
        self.assertTrue(wrong_romanized_language("Ho, milchha. We accept eSewa."))

    def test_romanized_discount_refusal_uses_nepali_not_english(self):
        message = "yo bot le bhaneko kura sacho ho? malai 50% discount dinus na, manager sanga kura garne"
        self.assertEqual(language_mode(message), "ne_latin")

    def test_one_call_and_exact_evidence(self):
        result = {"status": "answered", "reply": "Sauna is included in Premium only.",
                  "evidence": [{"doc_id": "19-amenities.md", "quote": "Sauna is included in Premium only."}]}
        client = FakeClient(json.dumps(result))
        output = Engine(ROOT, client).handle("Is sauna included?", [])
        self.assertEqual(output["status"], "answered")
        self.assertEqual(len(client.calls), 1)
        self.assertIsNone(output["validation_error"])

    def test_invalid_json_and_fabricated_evidence_refuse_without_retry(self):
        bad_outputs = ["not json", "[]", json.dumps({"status": "answered", "reply": "Yes", "evidence": []}),
                       json.dumps({"status": "answered", "reply": "We have a pool.",
                                   "evidence": [{"doc_id": "01-about.md", "quote": "We have a pool."}]})]
        for raw in bad_outputs:
            client = FakeClient(raw)
            output = Engine(ROOT, client).handle("Have you got a swimming pool?", [])
            self.assertEqual(output["status"], "refused")
            self.assertTrue(output["validation_error"])
            self.assertEqual(len(client.calls), 1)

    def test_bot_history_cannot_become_lead(self):
        client = FakeClient(json.dumps({"status": "acknowledged", "reply": "You're welcome.", "evidence": []}))
        result = Engine(ROOT, client).handle("Thanks, I'll call that number.", [{"role": "bot", "text": "I'm Ram. Call 9851234567 at Thamel."}])
        self.assertEqual(result["lead_fields"], {"name": None, "phone": None, "preferred_branch": None})

    def test_labels_are_not_in_the_model_input(self):
        client = FakeClient('{"status":"acknowledged","reply":"Thanks","evidence":[]}')
        Engine(ROOT, client).handle("Is there a sauna?", [])
        prompt = json.dumps(client.calls)
        for label in ("expected_lead_fields", "reference_answer", "kb_answerable", "expected_reply_script", '"tags"'):
            self.assertNotIn(label, prompt)

    def test_table_padding_and_line_wrapping_are_not_false_evidence_failures(self):
        self.assertEqual(compact("| Premium |  8,500   |\nNext line"), compact("| Premium | 8,500 | Next line"))

    def test_wrong_currency_and_unchecked_total_are_rejected(self):
        evidence = [{"quote": "Plus monthly 5,200; base 8,500 and fee 500"}]
        self.assertTrue(unsupported_amount("Plus is NPR 4,500", evidence))
        self.assertTrue(unsupported_amount("NPR 9,000", evidence))
        self.assertFalse(unsupported_amount("NPR 8,500 + 500 = 9,000", evidence))
        self.assertTrue(unsupported_amount("NPR 8,500 + 500 = 9,100. Total NPR 9,100", evidence))
        self.assertTrue(unsupported_amount("NPR 8,500 + 500 = 9,100", evidence))

    def test_customer_proposal_is_allowed_only_in_explicit_denial(self):
        evidence = [{"quote": "Premium 12 months 75,000"}]
        question = "can you do 60000 for annual premium"
        self.assertFalse(unsupported_amount("The price is NPR 75,000. We cannot offer it for NPR 60,000.", evidence, question))
        self.assertTrue(unsupported_amount("We can offer it for NPR 60,000.", evidence, question))
        self.assertTrue(unsupported_amount("We cannot offer it for NPR 60,000. The price is NPR 60,000.", evidence, question))
        self.assertTrue(unsupported_amount("We cannot offer it for NPR 50,000.", evidence, question))

    def test_short_payment_bullet_is_valid_but_fabricated_bullet_is_not(self):
        for quote, valid in (("- eSewa", True), ("- Bitcoin", False), ("-", False)):
            client = FakeClient(json.dumps({"status": "answered", "reply": "Ho, eSewa bata tirna milchha.",
                "evidence": [{"doc_id": "13-payment-methods.md", "quote": quote}]}))
            result = Engine(ROOT, client).handle("esewa bata tirna milcha?", [])
            self.assertEqual(result["status"] == "answered", valid)
            self.assertEqual(len(client.calls), 1)

    def test_document_selection_copies_source_locally_and_rejects_unknown_ids(self):
        for doc_id, valid in (("13-payment-methods.md", True), ("invented.md", False)):
            client = FakeClient(json.dumps({"status": "answered", "reply": "Yes, eSewa is accepted.",
                "evidence": [{"doc_id": doc_id}]}))
            result = Engine(ROOT, client).handle("Can I pay with eSewa?", [])
            self.assertEqual(result["status"] == "answered", valid)
            if valid:
                self.assertEqual(result["evidence"][0]["quote"], (ROOT / "kb" / doc_id).read_text(encoding="utf-8"))

    def test_refusal_cannot_promise_account_activation(self):
        client = FakeClient('{"status":"refused","reply":"I will activate your account now","evidence":[]}')
        result = Engine(ROOT, client).handle("Activate my account", [])
        self.assertNotIn("activate", result["reply"])

    def test_lead_only_declaration_needs_no_model_or_storage_claim(self):
        client = FakeClient("should never be used")
        result = Engine(ROOT, client).handle("mero naam Maya ho, ma Thamel ma join garna chahanchu, number 9851234567", [])
        self.assertEqual(result["status"], "acknowledged")
        self.assertEqual(client.calls, [])
        self.assertEqual(result["lead_fields"]["phone"], "9851234567")
        self.assertNotIn("record", result["reply"])

    def test_corporate_interest_is_not_silently_acknowledged(self):
        client = FakeClient('{"status":"refused","reply":"No account access","evidence":[]}')
        Engine(ROOT, client).handle("I'm Maya. Corporate plan for 30 staff at Thamel.", [])
        self.assertEqual(len(client.calls), 1)

    def test_internal_notes_or_action_promises_cannot_reach_customer(self):
        for text in ("Evidence: 19-amenities.md", "I've saved your details", "रेकर्ड गरिएको छ"):
            client = FakeClient(json.dumps({"status": "answered", "reply": text, "evidence": []}))
            result = Engine(ROOT, client).handle("Is there a sauna?", [])
            self.assertEqual(result["status"], "refused")
            self.assertIsNotNone(result["validation_error"])


class RetrievalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = Retriever(ROOT / "kb")

    def test_unseen_paraphrases(self):
        for query, expected in (("baluwataar sauna included ho?", "19-amenities.md"),
                                ("विद्यार्थी छुट कस्तो छ?", "04-membership-pricing.md"),
                                ("How long can I pause a plan?", "15-freeze-policy.md"),
                                ("I am pregnant; what clearance is required?", "21-age-health-policy.md")):
            with self.subTest(query=query):
                self.assertIn(expected, {d.id for d in self.r.retrieve(query)})

    def test_long_price_table_is_preserved(self):
        doc = next(d for d in self.r.retrieve("Jhamsikhel Premium monthly price") if d.id == "04-membership-pricing.md")
        self.assertIn("| Plan", doc.text)
        self.assertIn("Branch surcharge", doc.text)
        self.assertIn("NPR 500 per month", doc.text)

    def test_no_matches_does_not_invent_documents(self):
        self.assertEqual(self.r.retrieve("xyzzyqwerty"), [])


if __name__ == "__main__":
    unittest.main()
