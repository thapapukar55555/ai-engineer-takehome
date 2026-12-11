"""Source-checked trainer availability and roster guidance; no invented staff."""
from .leads import words
from .policies import answer, render
from .retrieval import tokens


def trainer_reply(message, mode, documents):
    terms, raw = set(tokens(message)), set(words(message))
    if "trainer" not in terms or terms & {"price", "personal", "training", "booking", "class", "age", "health", "pregnant", "pool", "payment", "sauna", "hours", "refund", "freeze", "transfer"}:
        return None
    # Other trainer questions (qualifications, languages, etc.) need the general
    # route; roster guidance does not answer those questions.
    if raw & {"qualified", "qualification", "qualifications", "certified", "certification", "experience", "speak", "language", "languages"}:
        return None
    docs = {d.id: d for d in documents}
    roster = docs.get("10-class-schedule.md")
    female = docs.get("22-women-only-hours.md")
    male_query = bool(raw & {"male", "purush", "पुरुष"})
    female_query = bool(raw & {"female", "mahila", "महिला"})
    roster_known = roster and "Individual trainer rosters change weekly and are posted at the branch desk." in roster.text
    female_known = female and "Female trainers are available at all three branches." in female.text and "the roster changes weekly." in female.text
    if ("how many" in message.casefold() or raw & {"count", "number", "jana", "जना", "कतिजना"} or "kati" in raw) and roster_known:
        return {**answer(render(mode,
            "The supplied information does not give trainer counts or a male/female breakdown. Trainer rosters change weekly and are posted at the branch desk; please ask the desk for current numbers.",
            "उपलब्ध जानकारीमा प्रशिक्षकको संख्या वा महिला/पुरुषको छुट्टाछुट्टै संख्या दिइएको छैन। प्रशिक्षकको तालिका हरेक हप्ता बदलिन्छ र शाखाको डेस्कमा राखिन्छ; हालको संख्या डेस्कमा बुझ्नुहोस्।",
            "Upalabdha jankari ma trainer ko sankhya wa male/female ko chhuttachhuttai sankhya diyeko chhaina. Trainer ko roster harek hapta badlinchha ra branch desk ma rakhinchha; ahileko sankhya desk ma sodhnuhos."), [roster], "trainer_count"), "status": "refused"}
    if male_query and female_query:
        if female_known and roster_known:
            return answer(render(mode,
                "Female trainers are available at all three branches. The supplied information does not confirm male-trainer availability. Rosters change weekly; please ask the branch desk for the current roster.",
                "तीनवटै शाखामा महिला प्रशिक्षक उपलब्ध छन्। उपलब्ध जानकारीमा पुरुष प्रशिक्षकको उपलब्धता पुष्टि गरिएको छैन। तालिका हरेक हप्ता बदलिन्छ; हालको तालिका शाखाको डेस्कमा बुझ्नुहोस्।",
                "Tinai branch ma female trainer upalabdha chhan. Upalabdha jankari ma male trainer ko availability confirm gareko chhaina. Roster harek hapta badlinchha; ahileko roster branch desk ma sodhnuhos."), [female, roster], "trainer_availability")
        return None
    if male_query:
        # No positive or negative availability claim follows from KB silence.
        if roster and "Individual trainer rosters change weekly and are posted at the branch desk." in roster.text:
            text = render(mode,
                "If you mean male trainers, I can't confirm their availability from the supplied information. Trainer rosters change weekly and are posted at the branch desk; please ask the desk for the current roster.",
                "पुरुष प्रशिक्षकबारे सोध्नुभएको हो भने, उपलब्ध जानकारीबाट उनीहरूको उपलब्धता पुष्टि गर्न सक्दिनँ। प्रशिक्षकको तालिका हरेक हप्ता बदलिन्छ र शाखाको डेस्कमा राखिन्छ; हालको तालिका डेस्कमा बुझ्नुहोस्।",
                "Male trainer ko barema sodhnubhako ho bhane, upalabdha jankari bata uniharuko availability confirm garna sakdina. Trainer ko roster harek hapta badlinchha ra branch desk ma rakhinchha; ahileko roster desk ma sodhnuhos.")
            return {**answer(text, [roster], "trainer_availability"), "status": "refused"}
        return None
    if female_query:
        if female and "Female trainers are available at all three branches." in female.text and "the roster changes weekly." in female.text:
            return answer(render(mode,
                "Female trainers are available at all three branches. Their roster changes weekly; ask the desk which days they are on.",
                "तीनवटै शाखामा महिला प्रशिक्षक उपलब्ध छन्। उनीहरूको तालिका हरेक हप्ता बदलिन्छ; कुन दिन उपलब्ध हुन्छन् भनेर डेस्कमा बुझ्नुहोस्।",
                "Tinai branch ma female trainer upalabdha chhan. Uniharuko roster harek hapta badlinchha; kun din hunchhan bhanera desk ma sodhnuhos."), [female], "trainer_availability")
        return None
    if raw & {"who", "names", "name", "roster", "kun", "ko", "को", "कुन", "नाम"}:
        if roster and "Individual trainer rosters change weekly and are posted at the branch desk." in roster.text:
            return answer(render(mode,
                "Individual trainer names are not provided in the supplied information. Trainer rosters change weekly and are posted at the branch desk; please ask the desk for the current roster.",
                "उपलब्ध जानकारीमा प्रशिक्षकहरूको व्यक्तिगत नाम दिइएको छैन। प्रशिक्षकको तालिका हरेक हप्ता बदलिन्छ र शाखाको डेस्कमा राखिन्छ; हालको तालिका डेस्कमा बुझ्नुहोस्।",
                "Upalabdha jankari ma trainer haruko naam diyeko chhaina. Trainer ko roster harek hapta badlinchha ra branch desk ma rakhinchha; ahileko roster desk ma sodhnuhos."), [roster], "trainer_roster")
    return None
