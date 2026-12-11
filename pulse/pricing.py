"""A narrow zero-call route for simple monthly prices, parsed from the KB.

Complex questions, discounts and multi-part requests stay with the general engine.
If the expected table/policy shape changes, fail closed to the general engine.
"""
from __future__ import annotations

import re

from .leads import ascii_digits, words
from .retrieval import Document, tokens


def annual_price(message, mode, branch, documents):
    """Read the 12-month column and its annual surcharge, not 12 monthly fees."""
    raw, query = set(words(message)), set(tokens(message))
    annual = bool(raw & {"annual", "annually", "yearly"}) or bool(re.search(r"\b12[ -]*months?\b", message, re.I))
    if not annual or not ("price" in query or {"how", "much"} <= raw):
        return None
    if query & {"discount", "refund", "cancel", "freeze", "transfer", "class", "personal", "payment", "corporate", "trial", "sauna", "location", "hours", "parking", "health", "age", "online"}:
        return None
    if raw & {"locker", "lockers", "addon", "add", "access", "negotiate", "name", "where"} or {"all", "branch"} <= query:
        return None
    selected = query & {"basic", "plus", "premium"}
    if len(selected) != 1:
        return None
    plan = next(iter(selected)).title()
    doc = next((d for d in documents if d.id == "04-membership-pricing.md"), None)
    if not doc or not re.search(r"\|\s*Monthly\s*\|\s*3 months\s*\|\s*6 months\s*\|\s*12 months\s*\|", doc.text):
        return None
    if "Waived on 12-month plans." not in doc.text or "include VAT" not in doc.text:
        return None
    rows = [[c.strip() for c in line.strip("|").split("|")] for line in doc.text.splitlines() if line.startswith("|")]
    value = next((r[-1] for r in rows if len(r) == 6 and r[0] == plan), "")
    if not re.fullmatch(r"[0-9,]+", value):
        return None
    surcharge = re.search(r"Premium membership at \*\*([^*]+)\*\* costs an extra \*\*NPR [0-9,]+ per month\*\* \(NPR ([0-9,]+) extra\s+on a 12-month plan\)", doc.text)
    if not surcharge or "Basic and Plus have no branch\nsurcharge anywhere" not in doc.text:
        return None
    if plan == "Premium" and not branch:
        return None
    base = int(value.replace(",", ""))
    extra = int(surcharge[2].replace(",", "")) if plan == "Premium" and branch == surcharge[1] else 0
    place = branch or "all branches"
    if mode == "ne_deva":
        places = {"Thamel": "थमेल", "Baluwatar": "बालुवाटार", "Jhamsikhel": "झम्सिखेल", "all branches": "सबै शाखा"}
        text = f"{places[place]}मा {plan} को १२ महिनाको शुल्क रु. {base:,}"
        text += f" + {extra:,} = {base + extra:,} हुन्छ (सदस्यता र शाखा शुल्क)।" if extra else " हुन्छ।"
        text += " १२ महिनाको योजनामा दर्ता शुल्क छुट छ। मूल्यमा VAT समावेश छ।"
        text = text.translate(str.maketrans("0123456789", "०१२३४५६७८९"))
    elif mode == "ne_latin":
        text = f"{place} ma {plan} ko 12 mahina ko NPR {base:,}"
        text += f" + {extra:,} = {base + extra:,} parchha (membership ra branch surcharge)." if extra else " parchha."
        text += " 12 mahina ko plan ma registration fee chhut chha. Price ma VAT samabesh chha."
    else:
        text = f"{plan} at {place} for 12 months: NPR {base:,}"
        text += f" + {extra:,} = {base + extra:,} (membership and branch surcharge)." if extra else "."
        text += " Registration is waived on 12-month plans. Prices include VAT."
    return {"status": "answered", "reply": text, "evidence": [{"doc_id": doc.id, "quote": doc.text}],
            "route": "annual_price", "validation_error": None, "rejected_response": None}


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
