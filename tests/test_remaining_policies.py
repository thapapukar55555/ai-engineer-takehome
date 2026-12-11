from pathlib import Path
import unittest

from pulse.engine import Engine, wrong_romanized_language
from pulse.freeze import freeze_reply
from pulse.offerings import unlisted_package
from pulse.retrieval import Document

ROOT = Path(__file__).resolve().parents[1]


class NoRequests:
    def complete(self, *args, **kwargs):
        raise AssertionError("Source-checked policy must not request a model")


class RemainingPolicyTests(unittest.TestCase):
    def setUp(self):
        self.engine = Engine(ROOT, NoRequests())

    def test_romanized_freeze_keeps_all_conditions_without_model(self):
        result = self.engine.handle("Ma dui hapta bahira janchhu. Membership freeze garna milcha? K conditions chha?", [])
        self.assertEqual(result["route"], "freeze_policy")
        self.assertFalse(wrong_romanized_language(result["reply"]))
        for condition in ("7-30", "barsa ma jamma 30", "6 ra 12", "NPR 500", "2 din agadi", "bitisakeko miti", "day pass", "doctor ko letter"):
            self.assertIn(condition, result["reply"])
        self.assertEqual(result["evidence"][0]["doc_id"], "15-freeze-policy.md")

    def test_freeze_values_follow_source_and_changed_schema_falls_back(self):
        text = (ROOT / "kb" / "15-freeze-policy.md").read_text(encoding="utf-8")
        changed = text.replace("NPR 500", "NPR 650").replace("at least 2 days", "at least 4 days").replace("Minimum freeze length is 7", "Minimum freeze length is 9")
        result = freeze_reply("Can I freeze my membership?", "en", [Document("15-freeze-policy.md", changed)])
        for value in ("NPR 650", "at least 4 days", "9-30"):
            self.assertIn(value, result["reply"])
        self.assertIsNone(freeze_reply("Can I freeze my membership?", "en", [Document("15-freeze-policy.md", "Ask the desk about our new policy.")]))

    def test_freeze_does_not_confirm_remaining_account_allowance(self):
        self.assertIsNone(freeze_reply("I already used 20 freeze days. Can I freeze 20 more?", "en", self.engine.retriever.documents))

    def test_half_now_half_next_month_uses_explicit_payment_policy(self):
        result = self.engine.handle("Can I pay half now and half next month?", [])
        self.assertEqual(result["status"], "answered")
        self.assertIn("no instalment", result["reply"])
        self.assertEqual(result["evidence"][0]["doc_id"], "13-payment-methods.md")

    def test_unknown_weight_loss_package_is_not_denied_or_confirmed(self):
        for message in ("Do you offer a special weight-loss package?", "weight loss package chha?"):
            result = self.engine.handle(message, [])
            self.assertEqual(result["status"], "refused")
            self.assertEqual(result["route"], "unlisted_offering")
            self.assertNotIn("We do not have", result["reply"])
            self.assertIn("confirm", result["reply"])
            self.assertEqual(result["evidence"][0]["doc_id"], "25-contact.md")

    def test_new_offering_document_is_not_overridden_by_absence_guard(self):
        docs = [Document("new-policy.md", "A weight-loss package is available; ask the desk for eligibility.")]
        self.assertIsNone(unlisted_package("Do you offer a weight-loss package?", "en", docs, None, None))

    def test_devanagari_teen_question_keeps_health_and_pt_conditions(self):
        result = self.engine.handle("म १५ वर्षको भएँ। जिम र समूह कक्षामा सहभागी हुन पाउँछु?", [])
        self.assertEqual(result["route"], "teen_membership_rules")
        self.assertEqual(result["language_mode"], "ne_deva")
        for value in ("PAR-Q", "PT", "अभिभावकको लिखित सहमति", "१०:००-१६:००"):
            self.assertIn(value, result["reply"])
        self.assertNotIn("म १५ वर्षको भएँ", result["reply"])
