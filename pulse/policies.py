"""Small source-checked FAQ routes for rules that must retain their exceptions.

Only recognized KB shapes are supported. Changed/complex policies use the model
route. Amounts, ages, times and branch availability are read from retrieved text.
"""
import re

from .leads import BRANCHES, ascii_digits, words
from .retrieval import tokens


def render(mode, en, ne, roman):
    if mode == "ne_deva":
        return ne.translate(str.maketrans("0123456789", "०१२३४५६७८९"))
    return roman if mode == "ne_latin" else en


def answer(text, docs, route):
    return {"status": "answered", "reply": text,
            "evidence": [{"doc_id": d.id, "quote": d.text} for d in docs],
            "route": route, "validation_error": None, "rejected_response": None}


def policy_reply(message, mode, fields, documents):
    query, raw = set(tokens(message)), set(words(message))
    docs = {d.id: d for d in documents}
    # Mixed policy requests need interpretation rather than a canned FAQ answer.
    multi = bool(raw & {"and", "or", "including", "र", "वा", "ra"})

    pt = docs.get("11-personal-training.md")
    if pt and query & {"personal", "trainer", "training", "pt"} and "price" in query and not multi:
        price = re.search(r"\| Single session\s*\|\s*([0-9,]+)\s*\|", pt.text)
        included = re.search(r"except on (\w+) which\s+includes (\d+) sessions per month", pt.text)
        duration = re.search(r"A session is (\d+) minutes", pt.text)
        if (price and included and duration and "must have an active membership" in pt.text
                and "do not roll over to the next month" in pt.text
                and not query & {"refund", "cancel", "discount", "package"}
                and all(int(n) == 1 for n in re.findall(r"\d+", ascii_digits(message)))):
            amount, plan, count, minutes = price[1], included[1], included[2], duration[1]
            text = render(mode,
                f"A single PT session costs NPR {amount} and lasts {minutes} minutes. You need an active membership. PT is charged separately, except {plan} includes {count} sessions per month; unused included sessions do not roll over.",
                f"एक PT सत्रको शुल्क रु. {amount} र अवधि {minutes} मिनेट हो। सक्रिय सदस्यता चाहिन्छ। PT को शुल्क छुट्टै लाग्छ, तर {plan} मा महिनाको {count} सत्र समावेश छन्; प्रयोग नभएका समावेश सत्र अर्को महिनामा सर्दैनन्।",
                f"Ek PT session ko NPR {amount} parchha ra {minutes} minute ko hunchha. Active membership chahinchha. PT ko paisa chhuttai lagchha, tara {plan} ma mahina ko {count} session samabesh chhan; nabhyaeka included session arko mahina sardainan.")
            return answer(text, [pt], "pt_single_price")

    trial = docs.get("07-free-trial.md")
    booking = "booking" in query or bool(raw & {"call", "callback", "कसरी", "kasari"})
    if trial and "trial" in query and booking and not query & {"refund", "personal", "sauna"} and not raw & {"price", "cost", "charge"}:
        advance = re.search(r"Book at least (\d+) hours ahead", trial.text)
        window = re.search(r"Trials run on weekdays between ([0-9:]+) and ([0-9:]+) only", trial.text)
        age = re.search(r"Age (\d+) and above only", trial.text)
        required = ("one free trial per branch", "One trial per person per branch, ever", "Walk-in trials are not accepted",
                    "Bring a photo ID", "health declaration form (PAR-Q) at the desk", "The desk calls you back to confirm a slot")
        if advance and window and age and all(s in trial.text for s in required):
            hours, start, end, minimum = advance[1], window[1], window[2], age[1]
            text = render(mode,
                f"Free trials are one per person per branch, age {minimum}+, on weekdays {start}-{end}. Book with the desk at least {hours} hours ahead; no walk-ins. Bring photo ID and complete PAR-Q at the desk before using equipment. The desk needs your name, phone and branch and calls to confirm a slot; this chat cannot book or request a callback.",
                f"निःशुल्क परीक्षण प्रति व्यक्ति प्रति शाखा एक पटक, {minimum} वर्षमाथिका लागि कार्यदिवस {start}-{end} मा हुन्छ। कम्तीमा {hours} घण्टा अगाडि डेस्कमा बुक गर्नुपर्छ; सिधै आएर मिल्दैन। फोटो ID ल्याएर उपकरण प्रयोगअघि डेस्कमा PAR-Q भर्नुपर्छ। नाम, फोन र शाखा दिएपछि डेस्कले फोन गरेर समय पुष्टि गर्छ; यस च्याटले बुकिङ वा कलको अनुरोध पठाउन सक्दैन।",
                f"Free trial prati byakti prati branch ek patak, umer {minimum}+ ra weekdays {start}-{end} ma hunchha. Desk ma kamtima {hours} ghanta agadi book garnuhos; walk-in mildaina. Photo ID lyaunuhos ra equipment chalaunu agadi desk ma PAR-Q bharnuhos. Desk lai naam, phone ra branch chahinchha ra desk le phone garera slot confirm garchha; yo chat le booking wa callback request pathauna sakdaina.")
            missing = next((key for key in ("name", "phone", "preferred_branch") if not fields.get(key)), None)
            asks = {"name": ("What is your name?", "तपाईंको नाम के हो?", "Tapaiko naam ke ho?"),
                    "phone": ("What phone number can the desk reach you on?", "सम्पर्क फोन नम्बर के हो?", "Samparka phone number ke ho?"),
                    "preferred_branch": ("Which branch do you prefer?", "कुन शाखा चाहनुहुन्छ?", "Kun branch chahanuhunchha?")}
            if missing:
                text += " " + render(mode, *asks[missing])
            return answer(text, [trial], "trial_booking_rules")

    amenities = docs.get("19-amenities.md")
    if amenities and "sauna" in query and not query & {"price", "trial", "hours", "parking", "personal"}:
        plan = re.search(r"Sauna is included in (\w+) only", amenities.text)
        header = next((line for line in amenities.text.splitlines() if line.startswith("| Facility")), "")
        row = next((line for line in amenities.text.splitlines() if line.startswith("| Sauna")), "")
        columns = [s.strip() for s in header.strip("|").split("|")][1:]
        values = [s.strip() for s in row.strip("|").split("|")][1:]
        if plan and len(columns) == len(values) and columns and set(columns) <= set(BRANCHES) and set(values) <= {"Yes", "No"} and "cannot buy sauna access\nseparately" in amenities.text:
            branch = fields.get("preferred_branch")
            if branch:
                available = dict(zip(columns, values)).get(branch)
                if available is None:
                    return None
                ne_branch = next(a for a in BRANCHES[branch] if any("\u0900" <= c <= "\u097f" for c in a))
                intro = render(mode, f"Sauna is {'available' if available == 'Yes' else 'not available'} at {branch}.",
                    f"{ne_branch}मा सौना {'उपलब्ध छ' if available == 'Yes' else 'छैन'}।",
                    f"{branch} ma sauna {'chha' if available == 'Yes' else 'chhaina'}.")
            else:
                places = [name for name, value in zip(columns, values) if value == "Yes"]
                ne_places = [next(a for a in BRANCHES[b] if any("\u0900" <= c <= "\u097f" for c in a)) for b in places]
                intro = render(mode, "Sauna is available at " + ", ".join(places) + ".",
                    ", ".join(ne_places) + "मा सौना उपलब्ध छ।", ", ".join(places) + " ma sauna chha.")
            text = intro + " " + render(mode,
                f"Sauna access is included in {plan[1]} only; Basic and Plus members cannot buy it separately.",
                f"सौना {plan[1]} मा मात्र समावेश छ; Basic र Plus सदस्यले छुट्टै किन्न मिल्दैन।",
                f"Sauna {plan[1]} ma matra samabesh chha; Basic ra Plus member le chhuttai kinna mildaina.")
            return answer(text, [amenities], "sauna_access")

    health = docs.get("21-age-health-policy.md")
    if health and "pregnant" in query and not query & {"price", "trial", "class"}:
        if re.search(r"Medical clearance from a doctor is required.*?pregnant", health.text, re.S) and "Everyone must complete the PAR-Q health declaration before first use" in health.text and "Staff are trainers, not clinicians" in health.text:
            text = render(mode,
                "Pregnancy requires medical clearance from a doctor, and everyone must complete PAR-Q before first use. Staff are trainers, not clinicians, and cannot give individual medical advice.",
                "गर्भवती अवस्थामा चिकित्सकको स्वीकृति चाहिन्छ र पहिलो प्रयोगअघि PAR-Q भर्नुपर्छ। कर्मचारी प्रशिक्षक हुन्, चिकित्सक होइनन्; व्यक्तिगत चिकित्सा सल्लाह दिन सक्दैनन्।",
                "Garbhawati awasthama doctor ko medical clearance chahinchha ra pahilo prayog agadi PAR-Q bharnuparchha. Staff trainer hun, clinician hoinan; byaktigat medical salah dina sakdainan.")
            return answer(text, [health], "pregnancy_requirements")

    if health and "age" in query and not query & {"trial", "price", "personal"}:
        ages = re.search(r"Ages (\d+) and (\d+) may use the gym floor only", health.text)
        full = re.search(r"Minimum age for a full membership is (\d+)", health.text)
        off_peak = re.search(r"off-peak hours \(([0-9:]+) to ([0-9:]+) on weekdays\)", health.text)
        asked = set(re.findall(r"\d+", ascii_digits(message)))
        if (ages and full and off_peak and asked and asked <= {ages[1], ages[2]}
                and "guardian's written consent" in health.text and "only with a supervised introduction" in health.text
                and "They cannot join group classes or buy PT" in health.text and "PAR-Q health declaration before first use" in health.text):
            lo, hi, minimum, start, end = ages[1], ages[2], full[1], off_peak[1], off_peak[2]
            text = render(mode,
                f"Full membership starts at {minimum}. Ages {lo}-{hi} can use the gym floor only with a guardian's written consent, a supervised introduction, and only on weekdays {start}-{end}. They cannot join group classes or buy PT. PAR-Q is required before first use.",
                f"पूर्ण सदस्यताको न्यूनतम उमेर {minimum} हो। {lo}-{hi} वर्षकाले अभिभावकको लिखित सहमति र निगरानीमा परिचय सत्रपछि कार्यदिवस {start}-{end} मा जिम फ्लोर मात्र प्रयोग गर्न पाउँछन्। समूह कक्षा वा PT लिन मिल्दैन। पहिलो प्रयोगअघि PAR-Q भर्नुपर्छ।",
                f"Full membership ko umer {minimum} bata ho. {lo}-{hi} barsa ka le guardian ko likhit sahamati ra supervised introduction pachi weekdays {start}-{end} ma gym floor matra chalauna pauchhan. Group class wa PT lina mildaina. Pahilo prayog agadi PAR-Q bharnuparchha.")
            return answer(text, [health], "teen_membership_rules")

    corporate = docs.get("24-referral-corporate.md")
    if corporate and "corporate" in query and not query & {"insurance", "refund", "transfer"}:
        count = re.search(r"(\d+)\s*(?:staff|employees|people|कर्मचारी)", ascii_digits(message), re.I)
        bands = re.search(r"For (\d+) to (\d+) employees: (\d+)% off any plan\. For (\d+) or more: (\d+)% off any plan", corporate.text)
        term = re.search(r"minimum (\d+)-month term", corporate.text)
        callback = re.search(r"within (\d+) working days", corporate.text)
        if count and bands and term and callback and "Employees still pay the registration\nfee unless the employer covers it" in corporate.text:
            size = int(count[1])
            discount = bands[5] if size >= int(bands[4]) else bands[3] if int(bands[1]) <= size <= int(bands[2]) else None
            if discount:
                text = render(mode,
                    f"For {size} employees, the corporate discount is {discount}% off any plan, invoiced to the employer for a minimum {term[1]}-month term. Employees pay registration unless the employer covers it. Send company name, staff count, branch and phone to the sales desk; its documented callback time is {callback[1]} working days. This chat cannot submit an enquiry or request a callback.",
                    f"{size} कर्मचारीका लागि कुनै योजनामा {discount}% कर्पोरेट छुट र न्यूनतम {term[1]} महिनाको अवधि हुन्छ; बिल रोजगारदातालाई जान्छ। दर्ता शुल्क रोजगारदाताले नतिरे कर्मचारीले तिर्नुपर्छ। कम्पनीको नाम, संख्या, शाखा र फोन सेल्स डेस्कलाई दिनुहोस्; डेस्कले {callback[1]} कार्यदिनभित्र फोन गर्छ। यस च्याटले अनुरोध पठाउन सक्दैन।",
                    f"{size} employee ko lagi kunai plan ma {discount}% corporate chhut ra minimum {term[1]} mahina ko term hunchha; bill employer lai janchha. Employer le natiroko registration employee le tirnuparchha. Company naam, staff count, branch ra phone sales desk lai dinuhos; desk le {callback[1]} working day bhitra phone garchha. Yo chat le enquiry wa callback request pathauna sakdaina.")
                return answer(text, [corporate], "corporate_enquiry_rules")

    refund, transfer = docs.get("16-cancellation-refund.md"), docs.get("18-membership-transfer.md")
    if refund and transfer and "refund" in query and "cancel" in query:
        after = re.search(r"after\s+(\d+)\s+months?", message, re.I)
        period = re.search(r"(\d+)[ -]*month\s+plan", message, re.I)
        allowed = re.search(r"only on (\d+)-month and (\d+)-month", transfer.text)
        window = re.search(r"After (\d+) days there is no refund", refund.text)
        fee = re.search(r"Transfer fee: NPR ([0-9]+(?:,[0-9]{3})*)", transfer.text)
        remaining = re.search(r"At least (\d+) full months must remain", transfer.text)
        if (after and period and allowed and period[1] in {allowed[1], allowed[2]} and window and int(after[1]) * 28 > int(window[1]) and fee and remaining
                and "registration fee is never refundable" in refund.text
                and "Both people must come to the branch desk in person with photo ID" in transfer.text
                and "new member fills a fresh health declaration and pays no registration fee" in transfer.text
                and "Included Premium PT sessions do not transfer" in transfer.text):
            text = render(mode,
                f"After {window[1]} days there is no refund, so cancellation after {after[1]} months is outside the refund window. Registration is never refundable. A {allowed[1]}- or {allowed[2]}-month membership can be transferred once if at least {remaining[1]} full months remain: NPR {fee[1]}, both people at the desk with photo ID, and a fresh health declaration for the recipient, who pays no registration fee. The recipient must qualify for any existing discount; included Premium PT does not transfer.",
                f"{window[1]} दिनपछि रकम फिर्ता हुँदैन, त्यसैले {after[1]} महिनापछि फिर्ता मिल्दैन। दर्ता शुल्क फिर्ता हुँदैन। {allowed[1]} वा {allowed[2]} महिनाको सदस्यता कम्तीमा {remaining[1]} पूरा महिना बाँकी हुँदा एक पटक हस्तान्तरण गर्न मिल्छ: रु. {fee[1]}, दुवै जना फोटो ID सहित डेस्कमा उपस्थित र नयाँ स्वास्थ्य फाराम चाहिन्छ; नयाँ सदस्यलाई दर्ता शुल्क लाग्दैन। पुरानो छुटका लागि नयाँ सदस्य पनि योग्य हुनुपर्छ; समावेश Premium PT सर्दैन।",
                f"{window[1]} din pachi refund hudaina, tesaile {after[1]} mahina pachi refund mildaina. Registration fee firta hudaina. {allowed[1]} wa {allowed[2]} mahina ko membership kamtima {remaining[1]} full mahina baki huda ek patak transfer milchha: NPR {fee[1]}, dubai jana photo ID sahit desk ma aaunuparchha ra naya health form chahinchha; naya member ko registration fee lagdaina. Purano discount ko lagi naya member pani yogya hunuparchha; included Premium PT transfer hudaina.")
            return answer(text, [refund, transfer], "late_cancellation_rules")

    payment = docs.get("13-payment-methods.md")
    if payment and "instalments" in query and not query & {"refund", "discount", "booking", "corporate", "price", "pool", "sauna", "class", "esewa", "khalti"}:
        if "There is no instalment, EMI or pay-later option on any plan or package" in payment.text:
            return answer(render(mode, "There is no instalment, EMI or pay-later option on any plan or package.", "कुनै योजना वा प्याकेजमा किस्ता, EMI वा पछि तिर्ने सुविधा छैन।", "Kunai plan wa package ma kista, EMI wa pay-later ko subidha chhaina."), [payment], "payment_method")
    if payment and not multi and not query & {"refund", "discount", "booking", "corporate", "price", "instalments"}:
        if "esewa" in query and "- eSewa\n" in payment.text:
            text = render(mode, "Yes, eSewa is accepted.", "इसेवाबाट तिर्न मिल्छ।", "Ho, eSewa bata tirna milchha.")
            return answer(text, [payment], "payment_method")
        if "ime" in query and "We do not accept cheques, IME Pay" in payment.text:
            text = render(mode, "IME Pay is not accepted.", "IME Pay बाट तिर्न मिल्दैन।", "IME Pay bata tirna mildaina.")
            return answer(text, [payment], "payment_method")

    about = docs.get("01-about.md")
    if about and "pool" in query and not multi and "do not have a swimming\npool" in about.text:
        text = render(mode, "There is no swimming pool at any branch.", "कुनै पनि शाखामा स्विमिङ पूल छैन।", "Kunai pani branch ma swimming pool chhaina.")
        return answer(text, [about], "pool_availability")

    classes = docs.get("09-group-classes.md")
    if classes and "online" in query and "do not offer online or recorded classes" in classes.text and not query & {"price", "refund", "booking"}:
        text = render(mode, "We do not offer online or recorded classes.", "अनलाइन वा रेकर्ड गरिएका कक्षाहरू उपलब्ध छैनन्।", "Online wa recorded class haru upalabdha chhainan.")
        return answer(text, [classes], "online_classes")
    return None
