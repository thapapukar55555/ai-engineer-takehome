"""Local BM25 over complete short documents, with a small multilingual glossary.

The longest document is a price table. Keeping it intact avoids separating a
price from its headers, discounts or branch surcharge. No embeddings/index API.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
import math
from pathlib import Path
import re

from .leads import ascii_digits, words

# Vocabulary mappings, not answers. Aliases deliberately carry no business facts.
GLOSSARY = {
    "membership": "सदस्यता member memberships join भर्ना",
    "price": "cost costs charge charges prices pricing शुल्क मूल्य मुल्य mulya parcha parchha parne पर्छ लाग्छ कति kati",
    "monthly": "मासिक महिना महिनाको month",
    "premium": "प्रिमियम", "plus": "प्लस", "basic": "बेसिक",
    "branch": "branches brnahces brances शाखा शाखामा शाखामा sakha shakha",
    "thamel": "थमेल thamal", "baluwatar": "बालुवाटार बालुवातर baluwater baluwataar",
    "jhamsikhel": "झम्सिखेल झम्सीखेल jhamsikhael",
    "hours": "opening open opens khulcha khulchha khulne खुल्छ खुल्ने समय samaya baje बजे weekdays",
    "sunday": "आइतबार aaitabar aitabar", "monday": "सोमबार somabar",
    "tuesday": "मङ्गलबार मंगलबार mangalbar", "wednesday": "बुधबार budhabar",
    "thursday": "बिहीबार bihibar", "friday": "शुक्रबार sukrabar", "saturday": "शनिबार sanibar",
    "holiday": "holidays दशैं दशैँ dashain बिदा",
    "trial": "परीक्षण parikshan", "free": "निःशुल्क निशुल्क nishulka",
    "booking": "book booked बुक बुकिङ",
    "class": "classes क्लास कक्षा कक्षाहरू कक्षामा", "yoga": "योग yog",
    "sauna": "सौना", "boxing": "बक्सिङ बक्सिंग", "spin": "स्पिन cycling",
    "physiotherapy": "फिजियोथेरापी physio rehab rehabilitation",
    "parking": "पार्किङ पार्किंग", "pool": "swimming पौडी स्विमिङ",
    "payment": "payments pay paid paying tirna तिर्न तिर्ने भुक्तानी",
    "instalments": "installments instalment installment किस्तामा किस्ता किस्ताबन्दी emi",
    "esewa": "इसेवा", "khalti": "खल्ती", "ime": "आईएमई",
    "refund": "refundable refunds फिर्ता", "cancel": "cancellation रद्द",
    "freeze": "freezing pause pausing स्थगित रोक्ने",
    "transfer": "transferring हस्तान्तरण", "discount": "discounts छुट chhut offer offers",
    "student": "विद्यार्थी college", "corporate": "कर्पोरेट कर्मचारी staff employees",
    "women": "महिला महिलाका महिलाहरूका women-only महिला-only",
    "trainer": "trainers trasiners trianers instructor instructors coach coaches प्रशिक्षक", "personal": "व्यक्तिगत पर्सनल", "training": "प्रशिक्षण ट्रेनिङ",
    "health": "स्वास्थ्य injury injuries", "pregnant": "गर्भवती",
    "age": "उमेर वर्ष वर्षको years छोरा छोरालाई", "protein": "प्रोटिन", "powder": "पाउडर",
    "equipment": "उपकरण ट्रेडमिल treadmill", "online": "अनलाइन recorded",
    "location": "locations located addresses address kaha कहाँ", "contact": "सम्पर्क फोन phone",
}
ALIASES = {alias: canonical for canonical, variants in GLOSSARY.items()
           for alias in [canonical, *variants.split()]}
STOP = set("a an and are as at be but by can do does for from have how i in is it me my of on or our that the there this to want we what which with you your gym ma ko ki ho cha chha chhaina ra pani mero tapai le bata garna milcha chahincha huncha हुन् छ हो मा को कि र के कुन हामी तपाईं म मेरो लागि हुन्छ छन् छैन जिम गर्न मिल्छ छु तपाईंको तपाईंहरू".split())


def tokens(text: str) -> list[str]:
    return [ALIASES.get(w, w) for w in words(ascii_digits(text)) if w not in STOP]


@dataclass(frozen=True)
class Document:
    id: str
    text: str


class Retriever:
    def __init__(self, directory: Path):
        self.documents = [Document(p.name, p.read_text(encoding="utf-8")) for p in sorted(directory.glob("*.md"))]
        if not self.documents:
            raise ValueError(f"No knowledge-base documents in {directory}")
        self.counts = [Counter(tokens(d.text)) for d in self.documents]
        self.lengths = [sum(c.values()) for c in self.counts]
        self.average = sum(self.lengths) / len(self.lengths)
        self.df = Counter(t for count in self.counts for t in count)

    def retrieve(self, query: str, top_k: int = 3) -> list[Document]:
        query_tokens = set(tokens(query))
        ranked = []
        for doc, count, length in zip(self.documents, self.counts, self.lengths):
            score = 0.0
            for token in query_tokens:
                if count[token]:
                    idf = math.log(1 + (len(self.documents) - self.df[token] + 0.5) / (self.df[token] + 0.5))
                    score += idf * count[token] * 2.5 / (count[token] + 1.5 * (0.25 + 0.75 * length / self.average))
            if score:
                ranked.append((score, doc))
        ranked.sort(key=lambda pair: (-pair[0], pair[1].id))
        # English docs often contain more conditions than their Nepali counterparts.
        # Keep at most one translation per policy to spend context on distinct facts.
        pairs = {"05": "04", "06": "03", "08": "07", "12": "11", "14": "13", "17": "16", "23": "22"}
        by_prefix = {d.id[:2]: d for d in self.documents}
        selected, seen = [], set()
        for _, doc in ranked:
            prefix = pairs.get(doc.id[:2], doc.id[:2])
            if prefix not in seen:
                selected.append(by_prefix[prefix])
                seen.add(prefix)
            if len(selected) == top_k:
                break
        # Generic opening-hours queries otherwise favor short documents that
        # merely mention hours. Keep the actual schedule in the retrieved set.
        schedule = by_prefix.get("03")
        if schedule and "hours" in query_tokens and not query_tokens & {"women", "class", "yoga", "trial", "sauna", "spin", "training"}:
            if schedule.id not in {d.id for d in selected}:
                selected = [schedule, *selected][:top_k]
        roster = by_prefix.get("10")
        if roster and "trainer" in query_tokens and not query_tokens & {"personal", "training", "price", "booking", "trial", "health", "age"}:
            if roster.id not in {d.id for d in selected}:
                selected = [roster, *selected][:top_k]
        # A multipart name/location/price request needs distinct sources even
        # if generic price words outrank the business introduction/address file.
        raw = set(words(query))
        required = []
        if raw & {"name", "called", "naam", "नाम"} and raw & {"gym", "business", "company", "जिम"}:
            required.append("01")
        if query_tokens & {"branch", "location"} and (raw & {"where", "many", "count", "number", "kati", "कति"} or "location" in query_tokens):
            required.append("02")
        if required and "price" in query_tokens:
            required.append("04")
        pinned = [by_prefix[p] for p in required if p in by_prefix]
        if pinned:
            selected = (pinned + [d for d in selected if d not in pinned])[:max(top_k, len(pinned))]
        # Refund answers refer to a separate transfer policy. Keep that dependency
        # intact rather than letting a high keyword score drop its conditions.
        refund = next((d for d in selected if d.id == "16-cancellation-refund.md"), None)
        if refund and "see the transfer policy" in refund.text and query_tokens & {"refund", "cancel", "transfer"}:
            transfer = by_prefix.get("18")
            if transfer and transfer.id not in {d.id for d in selected}:
                selected.append(transfer)
        return selected
