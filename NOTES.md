# Implementation notes

## Decisions and evidence

Lead fields come from the current customer message only; bot history cannot become
a lead. Unicode digits, separators, number words and branch variants are normalized
locally. Phones are validated against tenant rules, business numbers are excluded,
and ambiguous numbers/branches stay empty. These tasks do not need a model.

The final offline run covers all 60 records. Audited name, phone and branch
precision/recall are each 1.00 (7 names, 7 phones, 14 branches). These are small
development-set counts, not a generalization claim. The mock baseline's empty
extractions are placeholders, so its lead scores are not a real quality comparison.
Independent synthetic tests cover new names/numbers, landlines, suffixes,
identifiers and conflicting candidates.

Retrieval uses local BM25, Unicode-aware tokens and an English/Devanagari/romanized
glossary. Complete short documents retain table headers and later surcharges.
Translations are deduplicated in favour of the more complete English policy.
Top-3 retrieval hits at least one labelled supporting document on 40/40 answerable
records with document labels; the unchanged baseline hits 30/40. Document overlap
does not establish complete context or answer correctness. No embedding, reranking,
language-detection or indexing provider calls are made.

Simple single-plan monthly-price queries parse the KB table, registration rule and
surcharge. Prices are not copied into code; tests change the KB price and check the
new total. Complex questions and unfamiliar table shapes use the general route.
Other replies use one schema-constrained request. Quotes are checked ignoring only
whitespace changes; currency checks reject unseen amounts and invalid explicit
addition. These filters cannot prove entailment. Refusals/acknowledgments are
rendered locally to prevent invented activation or booking promises. A later live
lead-only check still claimed recording; lead-only declarations now bypass the
model, and reply guards reject internal evidence notes and action confirmations.

## Measured comparison and limits

`results/comparison/` contains three selected pricing examples: English c002,
Devanagari c028 and romanized c041. The baseline was already measured in
`results/final_pilot/`; the harness checks unchanged baseline code, provider,
adapter, dataset and model before reusing it. Both use
`nvidia/nemotron-3.5-super-vl:free`; there is no paid fallback.

| Pilot metric | Baseline | Replacement |
|---|---:|---:|
| Requests, total / message | 14 / 4.67 | 1 / 0.33 |
| Actual input + output tokens | 6,845 | 2,339 |
| Reported cost | $0 | $0 |
| Mean / p95 latency | 15.22 / 19.01 s | 1.53 / 4.59 s |
| Script heuristic | 2/3 | 3/3 |

The local price route removes two calls in this sample. Request reduction is
92.9%; token reduction is 65.8%. Both bills are zero: strict dollar-cost improvement
is not established. Timing includes pacing and comes from different batches, not
a controlled benchmark. The examples are not random. Earlier live experiments,
rate limits, truncation and guard failures are retained.

The key's free allowance is 50 requests/day. A full 60-message live baseline
comparison cannot fit that allowance. Free-only continuation across days was
selected; `resume_free.py` checks quota and resumes `results/full/`. Full live evaluation, all-claim review and
a trustworthy refusal-rate estimate remain outstanding. The harness generates
review packets and coverage counts; missing judgments remain unscored. No
unvalidated automatic LLM judge score is reported. The rubric checks each claim
against exact retrieved context. Completeness is separate so blanket refusal
cannot obtain a misleading quality score.

## Data audit and remaining work

Four hashed corrections are proposed in `eval/label_audit.jsonl`: c009 labels an
order ID starting 77 as a phone; c030 invents 42 remaining membership days without
account data; c041 gives Plus as 4,500 rather than the KB's 5,200; c059 invents five
Dashain closure days. The KB's first-day/Ghatasthapana wording is itself ambiguous;
the audit preserves that uncertainty. Original records are unchanged and both
label views are reported. Tenant rules also allow nine-digit Kathmandu landlines
despite the README's blanket ten-digit normalization instruction; padding another
digit would corrupt the number.

The glossary, name patterns and price parser have finite coverage. Multiple
branches/numbers need clarification. Lexical retrieval can miss unfamiliar
romanization. Valid quotes can accompany unsupported claims. Currency checks
cannot establish the correct plan/unit/scope and can reject correct paraphrased
totals. The model route may still hallucinate; no zero-error or production-readiness
claim is made. Nepali fluency and the claim rubric need independent human review.
This open dataset informed development; there is no held-out performance claim.

With another week: finish full measurement and independent review; add unseen
multilingual paraphrases and ambiguities; compare local multilingual retrieval
against BM25 on that set; replace fragile table parsing with a reviewed structured
policy import; add only fallbacks justified by observed failures. No UI, database,
deployment or agent framework was built.
