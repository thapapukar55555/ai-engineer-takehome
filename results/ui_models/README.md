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
