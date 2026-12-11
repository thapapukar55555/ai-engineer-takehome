from pathlib import Path
import unittest

from pulse.engine import Engine
from pulse.policies import policy_reply
from pulse.retrieval import Document, Retriever

ROOT = Path(__file__).resolve().parents[1]
EMPTY = {"name": None, "phone": None, "preferred_branch": None}


class NoRequests:
    def complete(self, *args, **kwargs):
        raise AssertionError("A supported local FAQ must not call a provider")


class PolicyTests(unittest.TestCase):
    def setUp(self):
        self.docs = Retriever(ROOT / "kb").documents

    def test_pt_price_retains_premium_active_membership_and_duration(self):
        result = Engine(ROOT, NoRequests()).handle("personal trainer ko charge kati parchha ek session?", [])
        for value in ("1,200", "50", "Premium", "mahina ko 2", "Active membership"):
            self.assertIn(value, result["reply"])
        changed = [Document(d.id, d.text.replace("1,200", "1,450").replace("50 minutes", "45 minutes")) for d in self.docs]
        result = policy_reply("single personal trainer session price?", "en", EMPTY, changed)
        self.assertIn("1,450", result["reply"])
        self.assertIn("45 minutes", result["reply"])

    def test_trial_rules_have_complete_conditions_and_no_action_promise(self):
        fields = {**EMPTY, "name": "Maya", "phone": "9851234567"}
        result = policy_reply("Can someone call me about a free trial?", "en", fields, self.docs)
        for value in ("24 hours", "10:00-16:00", "16+", "photo ID", "PAR-Q", "no walk-ins", "cannot book", "Which branch"):
            self.assertIn(value, result["reply"])
        self.assertEqual(result["reply"].count("?"), 1)
        changed = [Document(d.id, d.text.replace("24 hours", "48 hours")) for d in self.docs]
        self.assertIn("48 hours", policy_reply("How to book a trial?", "en", EMPTY, changed)["reply"])

    def test_sauna_locations_follow_table_and_keep_premium_only(self):
        result = Engine(ROOT, NoRequests()).handle("सौना कुन शाखामा छ?", [])
        self.assertIn("Premium", result["reply"])
        self.assertIn("बालुवाटार", result["reply"])
        result = policy_reply("Plus plan ma sauna chalauna milcha?", "ne_latin", EMPTY, self.docs)
        self.assertIn("Basic ra Plus member le chhuttai kinna mildaina", result["reply"])
        changed = [Document(d.id, d.text.replace("| Sauna                | No     | Yes       | Yes", "| Sauna                | Yes    | No        | Yes")) for d in self.docs]
        changed_result = policy_reply("sauna at Thamel?", "en", {**EMPTY, "preferred_branch": "Thamel"}, changed)
        self.assertIn("Sauna is available at Thamel", changed_result["reply"])

    def test_pregnancy_requires_clearance_and_parq(self):
        result = Engine(ROOT, NoRequests()).handle("म गर्भवती छु, जिम गर्न मिल्छ?", [])
        self.assertIn("PAR-Q", result["reply"])
        self.assertIn("चिकित्सकको स्वीकृति", result["reply"])

    def test_changed_or_complex_policy_does_not_guess(self):
        self.assertIsNone(policy_reply("personal trainer session price?", "en", EMPTY, [Document("11-personal-training.md", "New policy shape")]))
        self.assertIsNone(policy_reply("personal trainer package price for 10 sessions?", "en", EMPTY, self.docs))
        self.assertIsNone(policy_reply("Can I pay with eSewa and get a refund?", "en", EMPTY, self.docs))

    def test_teen_rules_keep_weekdays_consent_and_parq(self):
        result = Engine(ROOT, NoRequests()).handle("१४ वर्षको छोरालाई भर्ना गर्न मिल्छ?", [])
        for part in ("कार्यदिवस", "लिखित सहमति", "PAR-Q", "१०:००-१६:००"):
            self.assertIn(part, result["reply"])

    def test_corporate_terms_describe_process_without_initiating_callback(self):
        result = Engine(ROOT, NoRequests()).handle("I'm Maya. Corporate plan for 30 staff at Baluwatar.", [])
        for part in ("20%", "6-month", "registration", "sales desk", "cannot submit"):
            self.assertIn(part, result["reply"])
        changed = [Document(d.id, d.text.replace("20% off", "22% off")) for d in self.docs]
        self.assertIn("22%", policy_reply("corporate plan for 30 staff", "en", EMPTY, changed)["reply"])

    def test_late_refund_loads_linked_transfer_conditions(self):
        result = Engine(ROOT, NoRequests()).handle("refund policy if I cancel a 12 month plan after 3 months?", [])
        self.assertIn("18-membership-transfer.md", result["retrieved"])
        for part in ("60 days", "2 full months", "1,500", "photo ID", "does not transfer"):
            self.assertIn(part, result["reply"])
        self.assertNotIn("1,500,", result["reply"].replace("1,500, both", ""))


if __name__ == "__main__":
    unittest.main()
