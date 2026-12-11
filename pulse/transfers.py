"""Explain complete transfer conditions without claiming account eligibility."""
import re

from .policies import answer, render
from .retrieval import tokens


def transfer_reply(message, mode, documents):
    terms = set(tokens(message))
    if "transfer" not in terms or terms & {"refund", "cancel", "payment", "freeze", "trial", "class", "corporate"}:
        return None
    doc = next((d for d in documents if d.id == "18-membership-transfer.md"), None)
    if not doc:
        return None
    plans = re.search(r"only on (\d+)-month and (\d+)-month\s+plans", doc.text)
    remaining = re.search(r"At least (\d+) full months must remain", doc.text)
    fee = re.search(r"Transfer fee: NPR ([0-9,]+), paid by either party", doc.text)
    required = ("transferred to another person once", "Monthly memberships cannot be transferred",
                "fresh health declaration and pays no registration fee", "Both people must come to the branch desk in person with photo ID",
                "transfers over the phone, email or chat", "does not qualify for the same discount", "Included Premium PT sessions do not transfer")
    if not all((plans, remaining, fee)) or not all(s in doc.text for s in required):
        return None
    first, second, months, amount = plans[1], plans[2], remaining[1], fee[1]
    return answer(render(mode,
        f"A {first}- or {second}-month membership can be transferred once only if at least {months} full months remain; monthly memberships cannot be transferred. The fee is NPR {amount}, paid by either person. Both people must visit the branch desk with photo ID; the recipient completes a fresh health declaration and pays no registration fee. The recipient must qualify for any existing discount. Included Premium PT sessions are forfeited. Transfers cannot be processed by phone, email or chat.",
        f"{first} वा {second} महिनाको सदस्यता कम्तीमा {months} पूरा महिना बाँकी हुँदा मात्र एक पटक हस्तान्तरण गर्न मिल्छ; मासिक सदस्यता हस्तान्तरण हुँदैन। शुल्क रु. {amount} दुवैमध्ये जोसुकैले तिर्न सक्छ। दुवै जना फोटो ID सहित शाखाको डेस्कमा आउनुपर्छ; नयाँ सदस्यले नयाँ स्वास्थ्य घोषणा भर्नुपर्छ र दर्ता शुल्क तिर्नुपर्दैन। पुरानो छुटका लागि नयाँ सदस्य पनि योग्य हुनुपर्छ। समावेश Premium PT सत्र सर्दैनन्। फोन, इमेल वा च्याटबाट हस्तान्तरण हुँदैन।",
        f"{first} wa {second} mahina ko membership kamtima {months} pura mahina baki huda matra ek patak transfer garna milchha; monthly membership transfer hudaina. NPR {amount} fee dui madhye jasle tire pani hunchha. Dubai jana photo ID sahit branch desk ma aaunuparchha; naya member le naya health declaration bharnuparchha ra registration fee tirnu pardaina. Purano discount ko lagi naya member pani yogya hunuparchha. Included Premium PT session sardainan. Phone, email wa chat bata transfer hudaina."), [doc], "membership_transfer_rules")
