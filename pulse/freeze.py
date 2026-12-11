"""Parse the complete general freeze policy, including limits and exceptions."""
import re

from .leads import words
from .policies import answer, render
from .retrieval import tokens


def freeze_reply(message, mode, documents):
    terms, raw = set(tokens(message)), set(words(message))
    if "freeze" not in terms or terms & {"refund", "cancel", "transfer", "payment", "trial", "class", "sauna"}:
        return None
    if raw & {"already", "remaining", "used", "baki", "बाँकी", "account"}:
        return None
    doc = next((d for d in documents if d.id == "15-freeze-policy.md"), None)
    if not doc:
        return None
    total = re.search(r"up to (\d+) days in total per membership year", doc.text)
    free = re.search(r"On (\d+)-month and (\d+)-month plans, freezing is free", doc.text)
    fee = re.search(r"On monthly plans, each freeze costs NPR ([0-9,]+)", doc.text)
    limits = re.search(r"Minimum freeze length is (\d+) days\. Maximum single freeze is (\d+) days", doc.text)
    notice = re.search(r"at least (\d+) days before the start date", doc.text)
    medical = re.search(r"Medical freezes longer than (\d+) days are considered case by case with a doctor's letter", doc.text)
    required = ("at the desk or in the app", "We cannot backdate a freeze", "Frozen days are added to the end of your membership",
                "A frozen membership cannot be used at any branch, including for day passes")
    if not all((total, free, fee, limits, notice, medical)) or not all(t in doc.text for t in required):
        return None
    year, first, second, cost, minimum, maximum, advance, exception = total[1], free[1], free[2], fee[1], limits[1], limits[2], notice[1], medical[1]
    return answer(render(mode,
        f"Membership freezing is allowed for {minimum}-{maximum} days per freeze, up to {year} days total per membership year. It is free on {first}- and {second}-month plans; each freeze on a monthly plan costs NPR {cost}. Request it at the desk or in the app at least {advance} days before the start; it cannot be backdated. Frozen days extend your membership, but you cannot use any branch or day passes while frozen. Medical freezes longer than {exception} days require a doctor's letter and are considered case by case.",
        f"सदस्यता एक पटकमा {minimum}-{maximum} दिन र सदस्यता वर्षमा जम्मा {year} दिनसम्म स्थगित गर्न मिल्छ। {first} र {second} महिनाका योजनामा निःशुल्क छ; मासिक योजनामा प्रत्येक पटक रु. {cost} लाग्छ। सुरु हुनुभन्दा कम्तीमा {advance} दिनअघि डेस्क वा एपमा अनुरोध गर्नुहोस्; बितेको मितिबाट लागू हुँदैन। स्थगित दिन सदस्यताको अन्त्यमा थपिन्छन्, तर स्थगित हुँदा कुनै शाखा वा डे पास प्रयोग गर्न मिल्दैन। {exception} दिनभन्दा लामो स्वास्थ्यसम्बन्धी स्थगनका लागि चिकित्सकको पत्र चाहिन्छ र छुट्टाछुट्टै विचार गरिन्छ।",
        f"Membership ek patak ma {minimum}-{maximum} din ra membership barsa ma jamma {year} din samma freeze garna milchha. {first} ra {second} mahina ko plan ma nishulka chha; monthly plan ma harek freeze ko NPR {cost} lagchha. Suru hunubhanda kamtima {advance} din agadi desk wa app ma request garnuhos; bitisakeko miti bata lagu garna mildaina. Freeze bhayeka din membership ko antim ma thapinchhan, tara freeze huda kunai branch wa day pass chalauna mildaina. {exception} din bhanda lamo medical freeze ko lagi doctor ko letter chahinchha ra case anusar bichar garinchha."), [doc], "freeze_policy")
