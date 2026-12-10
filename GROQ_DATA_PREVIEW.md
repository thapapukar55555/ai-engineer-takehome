# Proposed Groq evaluation

The authenticated, read-only model catalog confirmed that the local key works
and `openai/gpt-oss-120b` is available. On December 10, 2026, the user explicitly
approved sending the assignment KB and messages, including its name/phone examples,
for the pilot and full comparison. The approval resolved the initial automatic
review block. Pilot outputs are recorded and the full run is authorized.

The planned destination is `https://api.groq.com/openai/v1/chat/completions`.
The exact three pilot requests are saved locally in
`results/groq_payload_preview.jsonl`; they contain no API key. Each entry contains
the system instruction and the same user JSON that the engine would transmit.

Pilot messages:

1. `c005`: Is there a steam room or cold plunge?
2. `c025`: सौना कुन शाखामा छ?
3. `c048`: personal trainer ko charge kati parchha ek session?

Those messages contain no customer names or phone numbers. Their context is
selected text from the supplied fictional gym knowledge base, plus its business
name and local extraction results (all three fields are null for these pilots).
Expected labels, reference answers and evaluation tags are not sent to the model.

After the pilot, the proposed full run sends all 60 assignment messages one at a
time to both the baseline and replacement, using the same fixed Groq model. That
includes the task's name and phone-number examples, short conversation history,
and retrieved KB passages. The exercise describes the business as fabricated;
the source files are `conversations.jsonl`, `business_profile.json` and `kb/`.

Keys are used only in the destination API's Authorization header. `.env` is
ignored by Git and is never included in a prompt, saved payload, or report. No
credits are purchased and no billing settings are changed. Use a Groq Free Plan
account; requests stop on quota or provider errors. Provider-reported token usage
is recorded. If Groq does not return billed cost, cost remains unknown.

New outputs go to `results/groq_language_pilot/` and `results/groq_full/`.
Existing OpenRouter records remain separate. Its daily automation has been
deleted while this alternative is prepared. The old frozen OpenRouter run is
preserved; current code changes intentionally prevent resuming it in place.
