"""Conservative extraction from the CURRENT customer message, never bot history."""
from __future__ import annotations

import re
import unicodedata

BRANCHES = {
    "Thamel": ("thamel", "thamal", "थमेल"),
    "Baluwatar": ("baluwatar", "baluwataar", "baluwater", "बालुवाटार", "बालुवातर"),
    "Jhamsikhel": ("jhamsikhel", "jhamsi khel", "jhamsikhael", "झम्सिखेल", "झम्सीखेल"),
}
NUMBER_WORDS = {
    "zero": "0", "sunya": "0", "shunya": "0", "शून्य": "0", "सुन्ना": "0",
    "one": "1", "ek": "1", "एक": "1", "two": "2", "dui": "2", "do": "2", "दुई": "2",
    "three": "3", "tin": "3", "teen": "3", "तीन": "3", "four": "4", "char": "4", "चार": "4",
    "five": "5", "panch": "5", "paanch": "5", "पाँच": "5", "पांच": "5",
    "six": "6", "chha": "6", "cha": "6", "छ": "6",
    "seven": "7", "sat": "7", "saat": "7", "सात": "7",
    "eight": "8", "aath": "8", "ath": "8", "आठ": "8",
    "nine": "9", "nau": "9", "नौ": "9",
}


def ascii_digits(text: str) -> str:
    return "".join(str(unicodedata.decimal(c)) if c.isdecimal() else c for c in text)


def words(text: str) -> list[str]:
    # Python's \w splits Devanagari combining marks; keep Unicode marks attached.
    cleaned = "".join(c if unicodedata.category(c)[0] in "LMN" else " " for c in text.casefold())
    return cleaned.split()


def branch_mentions(message: str) -> list[str]:
    text = unicodedata.normalize("NFC", message).casefold()
    return [branch for branch, aliases in BRANCHES.items()
            if any(re.search(r"(?<!\w)" + re.escape(a) +
                             (r"(?:मा|को|बाट|लाई|सँग)?(?![\w\u0900-\u097f])" if any("\u0900" <= c <= "\u097f" for c in a) else r"(?!\w)"), text)
                   for a in aliases)]


def valid_phone(number: str) -> bool:
    return bool(re.fullmatch(r"(?:9[78][0-9]{8}|01[0-9]{7})", number))


def extract_phone(message: str, business_numbers: list[str]) -> str | None:
    text = ascii_digits(message)
    excluded = {re.sub(r"\D", "", ascii_digits(n)) for n in business_numbers}
    candidates: set[str] = set()
    # Permit separators/emoji, but stop at letters. Do not glue across whole sentences.
    for match in re.finditer(r"(?<!\w)\+?\d(?:[\d\s().\-\u200b\u200d\U0001f000-\U0001ffff\ufe0f]*\d)?(?!\w)", text):
        prefix = text[max(0, match.start() - 45):match.start()].casefold()
        if re.search(r"(?:order|invoice|membership|member|account|ticket|otp|code|सदस्यता|अर्डर)\s*(?:id|number|no\.?|नम्बर)?\s*(?:is|ho|हो)?\s*[:#\-]?\s*$", prefix):
            continue
        if re.search(r"[a-z]{1,8}[-#]$", prefix):
            continue
        number = re.sub(r"\D", "", match.group())
        if len(number) in (12, 13) and number.startswith("977"):
            number = number[3:]
        if valid_phone(number) and number not in excluded:
            candidates.add(number)
    # A run of digit words must follow a contact cue. 'chha' alone is not a phone.
    cue = re.search(r"(?:number|phone|mobile|नम्बर|नंबर|नम्बर|फोन)\s*(?:is|ho|छ|हो)?\s*[:=]?", text, re.I)
    if cue:
        run = ""
        for word in words(text[cue.end():]):
            if word in NUMBER_WORDS:
                run += NUMBER_WORDS[word]
            else:
                if valid_phone(run) and run not in excluded:
                    candidates.add(run)
                run = ""
        if valid_phone(run) and run not in excluded:
            candidates.add(run)
    # Multiple plausible numbers require clarification, not an arbitrary first match.
    return next(iter(candidates)) if len(candidates) == 1 else None


def extract_name(message: str) -> str | None:
    explicit = re.search(r"(?:my\s+name\s+is|mero\s+naa?m|मेरो\s*नाम)\s+([^\n,।.!?]+)", message, re.I)
    implicit = re.search(r"\bI(?:['’]m|\s+am)\s+([A-Z][A-Za-z'’\-]*(?:\s+[A-Z][A-Za-z'’\-]*){0,3})\b", message)
    if explicit:
        value = re.split(r"\s+(?:and|ho|is|हो|छ|number|phone)(?=\s|$)", explicit.group(1), maxsplit=1, flags=re.I)[0].strip()
    elif implicit:
        value = implicit.group(1).strip()
    else:
        return None
    tokens = value.split()
    if not 1 <= len(tokens) <= 4 or len(value) > 80:
        return None
    if any(unicodedata.category(c)[0] not in "LM" and c not in " '-’" for c in value):
        return None
    if value.casefold() in {"looking", "moving", "interested", "pregnant", "joining", "sorry", "ready", "a", "not"}:
        return None
    return value


def extract_leads(message: str, profile: dict) -> dict:
    branches = branch_mentions(message)
    return {"name": extract_name(message),
            "phone": extract_phone(message, profile.get("business_contact_numbers", [])),
            "preferred_branch": branches[0] if len(branches) == 1 else None}


def language_mode(message: str) -> str:
    deva_letters = sum("\u0900" <= c <= "\u097f" and unicodedata.category(c).startswith("L") for c in message)
    latin_letters = sum(c.isascii() and c.isalpha() for c in message)
    if deva_letters > 0:
        return "ne_deva" if deva_letters >= latin_letters else "mixed"
    romanized = {"mero", "ma", "kati", "parcha", "parchha", "chha", "cha", "chhaina", "tapai", "khulcha", "bata", "garna", "milcha", "aaitabar", "malai", "dinus", "sanga", "garne", "bhaneko", "ani", "chai"}
    return "ne_latin" if set(words(message)) & romanized else "en"
