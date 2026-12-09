import unittest

from pulse.leads import branch_mentions, extract_leads, extract_name, extract_phone, language_mode

BUSINESS = ["01-4512300", "9801122334"]


class PhoneTests(unittest.TestCase):
    def test_formats(self):
        cases = {"Call me: +977 985 234 9876": "9852349876", "९७६१२३४५६७": "9761234567",
                 "Phone 98📞51-23 45 67": "9851234567", "number is 01-4234567": "014234567",
                 "mero number nau aath paanch ek dui tin char paanch chha sat ho": "9851234567",
                 "मेरो नम्बर नौ आठ पाँच एक दुई तीन चार पाँच छ सात हो": "9851234567"}
        for message, expected in cases.items():
            with self.subTest(message=message):
                self.assertEqual(extract_phone(message, BUSINESS), expected)

    def test_non_leads(self):
        for message in ("call 9801122334", "01-4512300", "Order id 9841234567", "PF-9841234567",
                        "1234567890", "984123456", "984123456789", "otp 9851234567",
                        "98 51 23 45 67 or 97 61 23 45 67", "6 month plan costs 9850",
                        "sauna chha ki chhaina?", "price 9801122334"):
            with self.subTest(message=message):
                self.assertIsNone(extract_phone(message, BUSINESS))

    def test_business_numbers_in_devanagari(self):
        self.assertIsNone(extract_phone("फोन ९८०११२२३३४", BUSINESS))


class NameBranchTests(unittest.TestCase):
    def test_names(self):
        for message, expected in (("My name is Maya Tamang and I want a trial", "Maya Tamang"),
                                  ("I'm Nirmal. Call later.", "Nirmal"),
                                  ("mero naam Sunita Lama ho, phone pachi dinchu", "Sunita Lama"),
                                  ("मेरो नाम निर्मला तामाङ हो।", "निर्मला तामाङ")):
            self.assertEqual(extract_name(message), expected)

    def test_non_names(self):
        for message in ("I'm looking for a gym", "I'm moving next week", "I am Pregnant", "My name is 98765"):
            self.assertIsNone(extract_name(message))

    def test_branch_suffixes_and_ambiguity(self):
        self.assertEqual(branch_mentions("झम्सिखेलमा जान्छु"), ["Jhamsikhel"])
        self.assertEqual(branch_mentions("baluwataar ko time?"), ["Baluwatar"])
        self.assertEqual(branch_mentions("notthamelville"), [])
        self.assertIsNone(extract_leads("Thamel or Baluwatar?", {"business_contact_numbers": BUSINESS})["preferred_branch"])

    def test_script_is_not_determined_by_digits(self):
        self.assertEqual(language_mode("Call ९८५१२३४५६७ please"), "en")
        self.assertEqual(language_mode("मासिक शुल्क कति हो?"), "ne_deva")
        self.assertEqual(language_mode("yo branch kati baje khulcha?"), "ne_latin")


if __name__ == "__main__":
    unittest.main()
