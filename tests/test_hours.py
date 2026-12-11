from pathlib import Path
import unittest

from pulse.engine import Engine
from pulse.hours import opening_hours
from pulse.retrieval import Retriever, Document

ROOT = Path(__file__).resolve().parents[1]


class NoRequests:
    def complete(self, *args, **kwargs):
        raise AssertionError("Local schedule must not call a model")


class HoursTests(unittest.TestCase):
    def setUp(self):
        self.docs = Retriever(ROOT / "kb").documents

    def test_sunday_and_weekdays_do_not_mix(self):
        engine = Engine(ROOT, NoRequests())
        sunday = engine.handle("aaitabar thamel khulcha?", [])
        self.assertIn("07:00 - 19:00", sunday["reply"])
        self.assertNotIn("05:00", sunday["reply"])
        self.assertEqual(sunday["route"], "opening_hours")
        weekday = engine.handle("kati baje samma khulcha weekdays ma baluwatar?", [])
        self.assertIn("05:00 - 21:30", weekday["reply"])
        closed = engine.handle("आइतबार बालुवाटार शाखा खुल्छ?", [])
        self.assertIn("बन्द", closed["reply"])

    def test_times_follow_changed_kb(self):
        docs = [Document(d.id, d.text.replace("Sunday: 07:00 - 19:00", "Sunday: 08:15 - 18:45")) for d in self.docs]
        result = opening_hours("Thamel open Sunday?", "en", "Thamel", docs)
        self.assertIn("08:15 - 18:45", result["reply"])

    def test_general_hours_and_order_id_use_source_without_model(self):
        engine = Engine(ROOT, NoRequests())
        for message in ("What are your opening hours at Thamel?", "My order ID is 9841234567. What are your opening hours?"):
            result = engine.handle(message, [])
            self.assertEqual(result["status"], "answered")
            self.assertEqual(result["route"], "opening_hours")
            self.assertIn("05:00 - 21:30", result["reply"])
            self.assertIn("45 minutes", result["reply"])
            self.assertIsNone(result["lead_fields"]["phone"])
        self.assertIn("Baluwatar", result["reply"])
        self.assertIn("Sunday: closed", result["reply"])

    def test_general_schedule_is_parsed_and_localized(self):
        docs = [Document(d.id, d.text.replace("Sunday: 07:00 - 19:00", "Sunday: 08:15 - 18:45")) for d in self.docs]
        for mode in ("en", "ne_latin", "ne_deva"):
            result = opening_hours("Thamel opening hours?", mode, "Thamel", docs)
            self.assertIn("08:15 - 18:45", result["reply"])
            self.assertNotIn("07:00 - 19:00", result["reply"])
        self.assertIn("आइतबार", result["reply"])
        broken = [Document(d.id, d.text.replace("Sunday: 07:00 - 19:00", "Sunday: ask desk")) for d in self.docs]
        self.assertIsNone(opening_hours("Thamel opening hours?", "en", "Thamel", broken))

    def test_ambiguous_holiday_does_not_invent_a_date(self):
        result = Engine(ROOT, NoRequests()).handle("Dashain ma gym khulcha? पहिलो दिन बन्द हुन्छ भनेको सुनेको थिएँ", [])
        self.assertEqual(result["status"], "refused")
        self.assertEqual(result["route"], "holiday_clarification")
        self.assertIn("अस्पष्ट", result["reply"])

    def test_complex_schedule_questions_stay_with_general_route(self):
        for message in ("Thamel yoga Sunday opening hours?", "Thamel open Monday or Sunday?", "Thamel open Sunday and monthly price?"):
            self.assertIsNone(opening_hours(message, "en", "Thamel", self.docs))


if __name__ == "__main__":
    unittest.main()
