from pathlib import Path
import unittest

from pulse.pricing import monthly_price
from pulse.retrieval import Document, Retriever

ROOT = Path(__file__).resolve().parents[1]


class PricingTests(unittest.TestCase):
    def setUp(self):
        self.docs = Retriever(ROOT / "kb").documents

    def test_surcharge_and_registration(self):
        result = monthly_price("Monthly price of Premium at Jhamsikhel?", "en", "Jhamsikhel", self.docs)
        self.assertIn("8,500 + NPR 500", result["reply"])
        self.assertIn("9,000 per month", result["reply"])
        self.assertIn("1,000", result["reply"])

    def test_reads_prices_instead_of_hardcoding_them(self):
        changed = [Document(d.id, d.text.replace("| 8,500", "| 8,600")) for d in self.docs]
        result = monthly_price("Monthly price of Premium at Jhamsikhel?", "en", "Jhamsikhel", changed)
        self.assertIn("9,100 per month", result["reply"])

    def test_complex_queries_and_unknown_branch_fall_back(self):
        for text, branch in (("Premium monthly price and refund policy?", "Thamel"),
                             ("Premium monthly student discount price?", "Thamel"),
                             ("Premium monthly price?", None),
                             ("Premium yearly price at Thamel?", "Thamel")):
            self.assertIsNone(monthly_price(text, "en", branch, self.docs))

    def test_unknown_schema_falls_back(self):
        self.assertIsNone(monthly_price("Premium monthly price?", "en", "Thamel", [Document("04-membership-pricing.md", "Unknown format")]))

    def test_monthly_overview_has_all_plans_fees_and_checked_surcharge(self):
        result = monthly_price("membership kati parcha monthly?", "ne_latin", None, self.docs)
        self.assertEqual(result["route"], "monthly_price_overview")
        for amount in ("3,500", "5,200", "8,500", "1,000", "8,500 + 500 = 9,000"):
            self.assertIn(amount, result["reply"])
        changed = [Document(d.id, d.text.replace("| 5,200", "| 5,400")) for d in self.docs]
        self.assertIn("5,400", monthly_price("monthly membership price?", "en", None, changed)["reply"])
        self.assertIn("1,000", monthly_price("Hi, how much is the monthly membership?", "en", None, self.docs)["reply"])

    def test_price_and_classes_keeps_registration_and_plan_restriction(self):
        plus = monthly_price("Plus monthly price and unlimited classes?", "en", None, self.docs)
        self.assertIn("1,000", plus["reply"])
        self.assertIn("Unlimited group classes are included", plus["reply"])
        basic = monthly_price("Basic monthly price and classes?", "en", None, self.docs)
        self.assertIn("not included", basic["reply"])

    def test_unspecified_branch_price_is_explicitly_monthly_not_universal(self):
        result = monthly_price("what is price in thamel?", "en", "Thamel", self.docs)
        self.assertIn("Monthly membership", result["reply"])
        self.assertIn("Jhamsikhel", result["reply"])
        self.assertIn("8,500 + 500 = 9,000", result["reply"])
        for message in ("day pass price in thamel?", "annual price in thamel?"):
            self.assertIsNone(monthly_price(message, "en", "Thamel", self.docs))


if __name__ == "__main__":
    unittest.main()
