"""Read simple branch/day opening hours directly from the supplied KB table.

Ambiguous holiday wording is surfaced, not resolved using outside knowledge.
Complex questions stay on the general route. No business times live in code.
"""
import re

from .leads import BRANCHES, words
from .retrieval import tokens


def opening_hours(message, mode, branch, documents):
    query = set(tokens(message))
    doc = next((d for d in documents if d.id == "03-opening-hours.md"), None)
    if not doc or not ({"hours", "holiday"} & query):
        return None
    if query & {"trial", "class", "yoga", "women", "sauna", "spin", "training", "discount", "payment", "refund"}:
        return None
    if "holiday" in query:
        # Fail back to generation for other holiday questions / changed wording.
        if not any(w in words(message) for w in ("dashain", "दशैं", "दशैँ")):
            return None
        if "first day of Dashain (Ghatasthapana is a normal" not in doc.text:
            return None
        text = {
            "en": "The KB says branches close on the first day of Dashain, but also says Ghatasthapana is a normal day. The wording is ambiguous, so I can't confirm the closure date. Please check with support@pulsefitness.com.np; other public holidays use Sunday hours unless listed as closures.",
            "ne_latin": "KB ma Dashain ko pahilo din banda ra Ghatasthapana samanya din bhaneko chha. Yo aspashta bhayekale banda hune miti confirm garna sakdina. Kripaya support@pulsefitness.com.np ma sodhnuhos; banda bhanera suchikrit nabhayeka aru sarbajanik bida ma Sunday ko samaya lagu hunchha.",
            "ne_deva": "जानकारीमा दशैंको पहिलो दिन बन्द तर घटस्थापना सामान्य दिन भनिएको छ। यो अस्पष्ट भएकाले बन्द हुने मिति पुष्टि गर्न सक्दिनँ। कृपया support@pulsefitness.com.np मा बुझ्नुहोस्। बन्द भनेर तोकिएका बाहेक अन्य सार्वजनिक बिदामा आइतबारको समय लागू हुन्छ।",
        }.get(mode)
        return {"status": "refused", "reply": text or "The holiday wording is ambiguous. Please contact support@pulsefitness.com.np.",
                "evidence": [{"doc_id": doc.id, "quote": doc.text}], "route": "holiday_clarification",
                "validation_error": None, "rejected_response": None}
    if not branch or branch not in BRANCHES:
        return None
    days = query & {"monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"}
    if len(days) > 1:
        return None
    day = next(iter(days), None)
    weekday = bool({"weekdays", "weekday"} & set(words(message)))
    if weekday and day:
        return None
    if not day and not weekday:
        return None
    # Only a short schedule query; other policies still need the general engine.
    if query & {"monthly", "membership", "parking", "booking", "discount", "health", "age"} or set(words(message)) & {"price", "cost", "charge"}:
        return None
    section = re.search(rf"^## {re.escape(branch)}\n(.*?)(?=\n## |\nLast entry|\Z)", doc.text, re.M | re.S)
    if not section:
        return None
    names = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    chosen = None
    for label, value in re.findall(r"^- ([A-Za-z ]+): (closed|[0-9:]+ - [0-9:]+)$", section[1], re.M):
        parts = label.split(" to ")
        if any(p not in names for p in parts):
            return None
        covered = names[names.index(parts[0]):names.index(parts[-1]) + 1]
        if (day and day.title() in covered) or (weekday and all(d in covered for d in names[:5])):
            chosen = value
            break
    if chosen is None:
        return None
    label = day.title() if day else "Monday to Friday"
    ne_days = dict(zip(names, ["सोमबार", "मङ्गलबार", "बुधबार", "बिहीबार", "शुक्रबार", "शनिबार", "आइतबार"]))
    ne_branch = next(a for a in BRANCHES[branch] if any("\u0900" <= c <= "\u097f" for c in a))
    if mode == "ne_deva":
        when = ne_days.get(label, "सोमबारदेखि शुक्रबार")
        text = f"{ne_branch} शाखा {when} बन्द हुन्छ।" if chosen == "closed" else f"{ne_branch} शाखा {when} {chosen} सम्म खुल्छ।"
    elif mode == "ne_latin":
        text = f"{branch} branch {label} banda hunchha." if chosen == "closed" else f"{branch} branch {label} {chosen} samma khulchha."
    else:
        text = f"{branch} is closed on {label}." if chosen == "closed" else f"{branch} opens {chosen} on {label}."
    return {"status": "answered", "reply": text, "evidence": [{"doc_id": doc.id, "quote": doc.text}],
            "route": "opening_hours", "validation_error": None, "rejected_response": None}
