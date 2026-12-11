"""A narrow zero-call route for simple monthly prices, parsed from the KB.

Complex questions, discounts and multi-part requests stay with the general engine.
If the expected table/policy shape changes, fail closed to the general engine.
"""
from __future__ import annotations

import re

from .leads import ascii_digits, words
from .retrieval import Document, tokens


def monthly_price(message: str, mode: str, branch: str | None, documents: list[Document]) -> dict | None:
    query = set(tokens(message))
    raw_words = set(words(message))
    # For an unspecified period, explicitly label the returned rates monthly.
    # Never infer a month from day-pass, annual, numeric or opening-time requests.
    if ("monthly" not in query and branch and raw_words & {"price", "prices", "pricing", "cost", "fee", "fees"}
            and not re.search(r"\d", ascii_digits(message))
            and not raw_words & {"annual", "year", "yearly", "years", "months", "day", "days", "pass", "week", "weekly"}
            and not query & {"hours", "trial", "class", "personal", "payment"}):
        query.add("monthly")
    if "monthly" not in query or not ("price" in query or {"how", "much"} <= raw_words):
        return None
    selected = query & {"premium", "plus", "basic"}
    class_query = "class" in query and len(selected) == 1 and not query & {"yoga", "spin", "booking", "hours"}
    if raw_words & {"or", "वा"} or (raw_words & {"and", "including", "include", "includes", "र", "ra"} and not class_query):
        return None
    if query & {"discount", "refund", "cancel", "freeze", "sauna", "personal", "transfer", "payment", "corporate"} or ("class" in query and not class_query):
        return None
    if len(selected) > 1:
        return None
    plan = selected.pop().title() if selected else None
    doc = next((d for d in documents if d.id == "04-membership-pricing.md"), None)
    if not doc:
        return None
    # This parser supports the supplied policy shape, not arbitrary prose tables.
    if "Prices are the same at all three branches" not in doc.text or "Basic and Plus have no branch" not in doc.text:
        return None
    table = {}
    benefits = {}
    for line in doc.text.splitlines():
        if line.startswith("|"):
            cells = [c.strip() for c in line.strip("|").split("|")]
            if len(cells) == 6 and cells[0] in {"Basic", "Plus", "Premium"}:
                table[cells[0]] = int(cells[2].replace(",", "")) if re.fullmatch(r"[0-9,]+", cells[2]) else None
                benefits[cells[0]] = cells[1]
    fee = re.search(r"\| Registration fee\s*\|\s*([0-9,]+)\s*\| One time, per member\. Waived on 12-month plans\.", doc.text)
    surcharge = re.search(r"Premium membership at \*\*([^*]+)\*\* costs an extra \*\*NPR ([0-9,]+) per month\*\*", doc.text)
    if any(not table.get(p) for p in ("Basic", "Plus", "Premium")) or not fee or not surcharge:
        return None
    if class_query and not (re.search(r"unlimited (?:group )?classes", benefits[plan], re.I) or "No group classes" in benefits[plan]):
        return None
    if plan is None:
        amounts = ", ".join(f"{p} NPR {table[p]:,}" for p in ("Basic", "Plus", "Premium"))
        extra = int(surcharge[2].replace(",", ""))
        registration = int(fee[1].replace(",", ""))
        if mode == "ne_latin":
            text = f"Monthly membership: {amounts}. {surcharge[1]} ma Premium ko NPR {table['Premium']:,} + {extra:,} = {table['Premium'] + extra:,} parchha. Monthly plan ma ek patak NPR {registration:,} registration fee lagchha."
        elif mode == "ne_deva":
            text = f"मासिक सदस्यता: बेसिक रु. {table['Basic']:,}, प्लस रु. {table['Plus']:,}, प्रिमियम रु. {table['Premium']:,}। झम्सिखेलमा प्रिमियमको रु. {table['Premium']:,} + {extra:,} = {table['Premium'] + extra:,} हुन्छ। मासिक योजनामा एक पटक रु. {registration:,} दर्ता शुल्क लाग्छ।"
            text = text.translate(str.maketrans("0123456789", "०१२३४५६७८९"))
        else:
            text = f"Monthly membership: {amounts}. Premium at {surcharge[1]} costs NPR {table['Premium']:,} + {extra:,} = {table['Premium'] + extra:,} per month. A one-time NPR {registration:,} registration fee applies to monthly plans."
        return {"status": "answered", "reply": text, "evidence": [{"doc_id": doc.id, "quote": doc.text}],
                "route": "monthly_price_overview", "validation_error": None, "rejected_response": None}
    # A branch is needed if the selected plan has a branch-dependent rate.
    if plan == "Premium" and not branch:
        return None
    base = table[plan]
    extra = int(surcharge[2].replace(",", "")) if plan == "Premium" and branch == surcharge[1] else 0
    registration = int(fee[1].replace(",", ""))
    place = branch or "all branches"
    if mode == "ne_deva":
        places = {"Thamel": "थमेल", "Baluwatar": "बालुवाटार", "Jhamsikhel": "झम्सिखेल", "all branches": "सबै शाखा"}
        plans = {"Basic": "बेसिक", "Plus": "प्लस", "Premium": "प्रिमियम"}
        text = f"{places[place]}मा {plans[plan]}को मासिक शुल्क रु. {base:,}"
        text += f" र थप शाखा शुल्क रु. {extra:,} गरी जम्मा रु. {base + extra:,} हुन्छ।" if extra else " हुन्छ।"
        text += f" मासिक योजनामा एक पटक दर्ता शुल्क रु. {registration:,} लाग्छ।"
        text = text.translate(str.maketrans("0123456789", "०१२३४५६७८९"))
    elif mode == "ne_latin":
        text = f"{place} ma {plan} ko monthly NPR {base:,}"
        text += f" + NPR {extra:,} branch surcharge = NPR {base + extra:,} parchha." if extra else " parchha."
        text += f" Monthly plan ma ek patak NPR {registration:,} registration fee lagchha."
    else:
        text = f"{plan} at {place}: NPR {base:,}"
        text += f" + NPR {extra:,} branch surcharge = NPR {base + extra:,} per month." if extra else " per month."
        text += f" A one-time registration fee of NPR {registration:,} applies to monthly plans."
    if class_query:
        included = bool(re.search(r"unlimited (?:group )?classes", benefits[plan], re.I))
        if mode == "ne_deva":
            text += " असीमित समूह कक्षाहरू समावेश छन्।" if included else " समूह कक्षाहरू समावेश छैनन्।"
        elif mode == "ne_latin":
            text += " Unlimited group class haru samabesh chhan." if included else " Group class haru samabesh chhainan."
        else:
            text += " Unlimited group classes are included." if included else " Group classes are not included."
    return {"status": "answered", "reply": text, "evidence": [{"doc_id": doc.id, "quote": doc.text}],
            "route": "monthly_price", "validation_error": None, "rejected_response": None}
