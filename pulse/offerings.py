"""An unlisted offering is unknown, never an explicit negative business fact."""
import re

from .policies import answer, render
from .leads import words


def unlisted_package(message, mode, documents, contact_doc, email):
    raw = set(words(message))
    if not {"weight", "loss"} <= raw or not raw & {"package", "packages"}:
        return None
    # If documentation is added, let retrieval/generation interpret it. This
    # guard never overrides an explicit positive OR negative source policy.
    if any(re.search(r"weight[\s-]+loss", doc.text, re.I) for doc in documents):
        return None
    text = render(mode,
        "I can't confirm whether a special weight-loss package is available from the supplied information.",
        "उपलब्ध जानकारीबाट विशेष तौल घटाउने प्याकेज उपलब्ध छ कि छैन भनेर पुष्टि गर्न सक्दिनँ।",
        "Upalabdha jankari bata special weight-loss package chha ki chhaina bhanera confirm garna sakdina.")
    if email:
        text += " " + render(mode, f"Please contact {email}.", f"कृपया {email} मा सम्पर्क गर्नुहोस्।", f"Kripaya {email} ma samparka garnuhos.")
    else:
        text += " " + render(mode, "Please ask the branch desk.", "कृपया शाखाको डेस्कमा बुझ्नुहोस्।", "Kripaya branch desk ma sodhnuhos.")
    return {**answer(text, [contact_doc] if email else [], "unlisted_offering"), "status": "refused"}
