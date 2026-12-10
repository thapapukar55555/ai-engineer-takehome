# Implementation notes

Checkpoint, December 10: the approved Groq run has 52/60 successful message pairs.
The remaining eight are saved for continuation after the free token allowance
refills. The authoritative current results are in `results/groq_full/summary.json`.
No unreported cost or unvalidated answer-quality score is assumed.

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

The current run uses Groq `openai/gpt-oss-120b` for both engines. Source/data/model
hashes are frozen and old OpenRouter results remain separate. Successful records
are reused on resume; failed requests remain counted, with unknown usage unknown.

| Partial Groq checkpoint | Baseline | Replacement |
|---|---:|---:|
| Successful outputs | 52 | 52 |
| Current failed turn | c053 | none |
| Requests including failed attempts | 239 | 46 |
| Known input + output tokens | 127,783 | 85,491 |
| Requests missing token usage | 4 | 0 |

These are checkpoint totals, not a completed 60-message comparison. Baseline
totals include the unfinished turn, so no final percentage improvement is claimed.
Groq does not expose billed cost in these responses. `production_cost_estimate.json`
separately applies published paid-tier token prices and a cache range; that is not
the actual free-account bill. Latency includes free-tier pacing; HTTP step latency
is separate. Earlier experiments and failures are retained.

The Groq account reports 1,000 requests/day but also limits tokens to 200,000/day;
the latter paused the run. Resume with `python run_groq.py --retry-errors`.
A separate model judge was tested before use: factual support 20/20, refusal 4/4,
language 18/20. It failed the predeclared language gate (at least 19/20), so no
main-run judge scores were imported. Calibration and provider-format failures
are recorded separately. Independent claim review remains outstanding; packets
bind reviews to reply/context hashes. Missing judgments stay unscored. Completeness
is separate so blanket refusal cannot obtain a misleading quality score.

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
