from pathlib import Path
import unittest

from pulse.engine import Engine, unsupported_amount
from pulse.pricing import annual_price
from pulse.retrieval import Document
from pulse.transfers import transfer_reply

ROOT = Path(__file__).resolve().parents[1]


class NoRequests:
    def complete(self, *args, **kwargs):
        raise AssertionError("This supported policy must not request a model")


class AnnualTransferMemoryTests(unittest.TestCase):
    def setUp(self):
        self.engine = Engine(ROOT, NoRequests())

    def test_annual_premium_uses_annual_surcharge_and_waives_registration(self):
        result = self.engine.handle("What is the annual Premium price at Jhamsikhel, including all fees?", [])
        self.assertIn("NPR 75,000 + 5,500 = 80,500", result["reply"])
        self.assertIn("Registration is waived", result["reply"])
        self.assertIn("include VAT", result["reply"])
        self.assertFalse(unsupported_amount(result["reply"], result["evidence"]))

    def test_annual_prices_and_surcharges_follow_changed_source(self):
        doc = next(d for d in self.engine.retriever.documents if d.id == "04-membership-pricing.md")
        changed = doc.text.replace("75,000", "76,000").replace("5,500 extra", "5,800 extra")
        result = annual_price("Premium annual price?", "en", "Jhamsikhel", [Document(doc.id, changed)])
        self.assertIn("76,000 + 5,800 = 81,800", result["reply"])
        self.assertIsNone(annual_price("Premium annual price?", "en", None, [doc]))
        for text in ("Premium annual price and refund?", "Premium annual price including locker rental?"):
            self.assertIsNone(annual_price(text, "en", "Jhamsikhel", [doc]))

    def test_trial_uses_customer_details_without_extracting_them_again(self):
        history = [{"role": "customer", "text": "My name is Anish Shrestha. My phone is +977 984-123-4567. I prefer Baluwatar."},
                   {"role": "bot", "text": "Thanks for your message."}]
        result = self.engine.handle("Trial ko lagi sidai aauna milcha ki pahilai book garnuparcha?", history)
        self.assertNotIn("naam ke ho", result["reply"])
        self.assertEqual(result["lead_fields"], {"name": None, "phone": None, "preferred_branch": None})
        self.assertIn("24 ghanta", result["reply"])

    def test_bot_details_do_not_fill_booking_fields(self):
        result = self.engine.handle("How can I book a trial?", [{"role": "bot", "text": "My name is Anish. My phone is 9841234567. I prefer Baluwatar."}])
        self.assertIn("What is your name?", result["reply"])

    def test_transfer_and_documents_followup_keep_complete_conditions(self):
        question = "Can I transfer my 6-month membership to my sister?"
        first = self.engine.handle(question, [])
        second = self.engine.handle("What documents do we need?", [{"role": "customer", "text": question}, {"role": "bot", "text": first["reply"]}])
        for result in (first, second):
            self.assertIn("at least 2 full months", result["reply"])
            self.assertIn("NPR 1,500", result["reply"])
            self.assertIn("photo ID", result["reply"])
            self.assertIn("fresh health declaration", result["reply"])
            self.assertIn("no registration fee", result["reply"])
            self.assertIn("qualify for any existing discount", result["reply"])
            self.assertIn("PT sessions are forfeited", result["reply"])
            self.assertEqual(result["evidence"][0]["doc_id"], "18-membership-transfer.md")

    def test_transfer_remaining_months_follow_source(self):
        doc = next(d for d in self.engine.retriever.documents if d.id == "18-membership-transfer.md")
        result = transfer_reply("Can I transfer membership?", "en", [Document(doc.id, doc.text.replace("At least 2 full months", "At least 3 full months"))])
        self.assertIn("at least 3 full months", result["reply"])
        self.assertIsNone(transfer_reply("Can I transfer membership?", "en", [Document(doc.id, "New transfer policy; ask the desk.")]))
