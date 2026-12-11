# Alternative UI model checks

December 11, 2026. These are selected smoke tests, not a full evaluation or an
independent assessment of Nepali fluency. Requests use the existing approved
Groq destination/key; no billing settings or evaluation defaults were changed.

`groq_20b_pilot.json` records six examples: four real model requests and two local
routes. All completed without a provider or validation error. Source checks:

- Pool: correct explicit negative in English.
- Sauna: correct locations in Nepali, but omits the Premium-only restriction.
- eSewa: correct acceptance, but replies in English rather than romanized Nepali.
- Remaining membership days: correctly refuses account-specific information.
- Name/phone/branch: correct deterministic extraction, zero provider requests.
- Romanized monthly overview: correct local prices, surcharge and registration.

`groq_qwen_pilot.json` preserves one failed attempt (HTTP 400); it was not selected.
Usage and provider errors are preserved. A real citation or valid JSON does not
prove that every claim is supported. Do not import these examples as final
120B results or claim equal quality between models.

Groq's documentation checked today lists 20B on the Free Plan and both GPT-OSS
models as supporting strict structured output. Actual account quotas may differ:
https://console.groq.com/docs/rate-limits
https://console.groq.com/docs/structured-outputs

## Romanized language revision

`romanized_fix_pilot.json`: eight real 20B requests with current source hashes.
Six romanized questions returned romanized answers, including the eSewa question
following English history. English and Devanagari control questions retained
those languages. All eight completed without provider or validation errors.
This is selected regression coverage, not a full quality score or fluency claim.
The online-class reply is repetitive; policy omissions remain a separate issue.

`romanized_fix_pilot_v1.json` preserves the exploratory run. The model already
returned Nepali for eSewa, but the initial guard wrongly rejected the verb
'garcha'. The final guard and unit regression accept that valid construction.
The first history case also carried an unrelated pool topic into a payment
answer; the final prompt explicitly limits history to dependent follow-ups.

The engine now gives a clear per-mode instruction, uses Latin branch spellings
for romanized replies, and checks for obvious English/Devanagari drift. The
check uses finite language cues and can still misclassify unusual phrasing.
If a draft fails, the user gets a romanized formatting-error message rather than
an English answer or a fabricated fact. No translation or automatic retry request
is added. Both UI and terminal use the same changed engine. Earlier measurements
stay bound to their original source; a new full run uses results/groq_language/.
