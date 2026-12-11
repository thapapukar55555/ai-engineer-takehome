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
        for text, branch in (("Premium monthly price and classes?", "Thamel"),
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


if __name__ == "__main__":
    unittest.main()
