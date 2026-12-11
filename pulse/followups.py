"""Resolve short follow-ups to topic labels, never to business facts from history."""
import re

from .leads import extract_leads, words
from .retrieval import tokens


def topic(text):
    terms = set(tokens(text))
    if "trainer" in terms:
        return "trainer"
    if "hours" in terms and not terms & {"class", "yoga", "women", "trial", "sauna", "training"}:
        return "hours"
    for label in ("price", "freeze", "refund", "transfer", "payment", "sauna", "trial", "class", "branch", "location"):
        if label in terms:
            return label
    return None


def resolve(message, history, profile):
    """Return retrieval/routing wording and an answer branch, not extracted leads."""
    terms, raw = set(tokens(message)), set(words(message))
    hint = topic(message)
    # A common schedule paraphrase that contains neither 'open' nor 'hours'.
    weekly = bool(raw & {"week", "weekly"} and {"gym", "time"} <= raw
                  and not raw & {"should", "recommend", "recommended", "exercise", "workout", "train"}
                  and not terms & {"class", "trainer", "training", "price", "trial", "freeze", "refund"})
    if weekly:
        hint = "hours"
    dependent = bool(re.match(r"\s*(?:what about|how about|and\b|also\b|ani\b|अनि)", message, re.I))
    # 'There' in 'how many branches are there' is existential, not a reference
    # to the last topic. Do not use it alone as a follow-up signal.
    dependent |= len(raw) <= 10 and bool(raw & {"it", "that", "tyo", "tesko", "त्यो"})
    dependent |= len(raw) <= 4 and bool(raw & {"male", "female", "purush", "mahila", "पुरुष", "महिला"}) and not raw & {"member", "members", "membership"}
    dependent |= len(raw) <= 10 and not hint and bool(raw & {"documents", "paperwork", "conditions", "requirements", "कागजात"})
    branch = extract_leads(message, profile)["preferred_branch"]
    # Stop at the most recent independent customer topic. Bot replies never
    # provide facts, names, numbers or a branch for the resolved question.
    previous = None
    for turn in reversed(history[-8:]):
        if turn.get("role") != "customer":
            continue
        text = str(turn.get("text", ""))
        prior_topic = topic(text)
        if prior_topic:
            previous = (text, prior_topic)
            break
        if not re.match(r"\s*(?:what about|how about|and\b|also\b|ani\b|अनि)", text, re.I):
            break
    if previous and (dependent or weekly):
        text, prior_topic = previous
        if not hint:
            hint = prior_topic
        if hint == prior_topic:
            branch = branch or extract_leads(text, profile)["preferred_branch"]
            # Carry plan selection for a dependent price question, not amounts.
            plans = set(tokens(text)) & {"basic", "plus", "premium"} if hint == "price" else set()
        else:
            plans = set()
    else:
        plans = set()
    query = message
    # 'Half now, half next month' is an instalment enquiry, not a price
    # calculation. Keep this compound interpretation out of the word glossary.
    if "payment" in terms and "half" in raw and raw & {"now", "next", "later"}:
        query += " instalments"
    if hint and hint not in terms:
        query += " " + hint
    if branch and branch.casefold() not in query.casefold():
        query += " " + branch
    if not terms & {"basic", "plus", "premium"}:
        query += "".join(" " + p for p in sorted(plans))
    return query, branch
