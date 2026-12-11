"""Compose basic business information and monthly prices from their own sources."""
import re

from .leads import words
from .policies import answer, render
from .pricing import monthly_price
from .retrieval import tokens


def business_reply(message, mode, branch, documents):
    terms, raw = set(tokens(message)), set(words(message))
    count = "branch" in terms and ("how many" in message.casefold() or raw & {"count", "number", "kati", "कति"})
    name = bool(raw & {"name", "called", "naam", "नाम"} and raw & {"gym", "business", "company", "जिम"})
    location = "location" in terms or "where" in raw and "branch" in terms
    if not (count or name or location):
        return None
    supported = {"branch", "location", "price", "monthly", "basic", "plus", "premium", "membership",
                 "thamel", "baluwatar", "jhamsikhel", "name", "called", "naam", "नाम", "gym", "business",
                 "company", "जिम", "where", "many", "count", "number", "please", "tell", "about", "they", "located"}
    if terms - supported:
        return None
    # These are composition routes, not a fallback for arbitrary policy parts.
    if terms & {"trainer", "hours", "trial", "class", "sauna", "personal", "training", "payment", "refund", "cancel", "freeze", "transfer", "discount", "corporate", "age", "health", "pool"}:
        return None
    if raw & {"pokhara", "chitwan", "biratnagar", "planned", "new", "outside", "near", "nearest", "distance"}:
        return None
    docs = {d.id: d for d in documents}
    about, places = docs.get("01-about.md"), docs.get("02-locations.md")
    pieces, sources = [], []
    if name:
        title = re.search(r"^# About (.+)$", about.text, re.M) if about else None
        if not title:
            return None
        pieces.append(render(mode, f"The gym is called {title[1]}.", f"जिमको नाम {title[1]} हो।", f"Gym ko naam {title[1]} ho."))
        sources.append(about)
    if count or location:
        addresses = re.findall(r"^## ([^\n]+)\n+([^\n]+)", places.text, re.M) if places else []
        if not addresses:
            return None
        names = ", ".join(place for place, _ in addresses)
        english = f"There is 1 branch: {names}." if len(addresses) == 1 else f"There are {len(addresses)} branches: {names}."
        pieces.append(render(mode, english, f"{len(addresses)} वटा शाखा छन्: {names}।", f"{len(addresses)} ota branch chhan: {names}."))
        if location:
            selected = addresses if raw & {"they", "all", "branches", "locations"} or not branch else [(p, a) for p, a in addresses if p == branch]
            if not selected:
                return None
            pieces.extend(f"{p}: {address}" for p, address in selected)
        sources.append(places)
    if "price" in terms:
        # Preserve longer-term/discount/day-pass requests for the general route.
        if raw & {"annual", "year", "yearly", "months", "day", "pass", "week", "weekly"} or re.search(r"\d", message):
            return None
        plans = " ".join(sorted(terms & {"basic", "plus", "premium"}))
        price = monthly_price(f"monthly membership price {plans}", mode, branch, documents)
        if not price:
            return None
        pieces.append(price["reply"])
        sources.extend(docs[e["doc_id"]] for e in price["evidence"])
    return answer("\n".join(pieces), list({d.id: d for d in sources}.values()), "business_information")
