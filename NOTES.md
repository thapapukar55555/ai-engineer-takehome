# Implementation notes

Completed December 11: all 60 messages have successful baseline and replacement
outputs. The authoritative results are in `results/groq_full/summary.json`.
No unreported cost or unvalidated answer-quality score is assumed.

## Decisions and evidence

Lead fields come from the current customer message only; bot history cannot become
a lead. Unicode digits, separators, number words and branch variants are normalized
locally. Phones are validated against tenant rules, business numbers are excluded,
and ambiguous numbers/branches stay empty. These tasks do not need a model.

Audited name, phone and branch precision/recall are 1.00 on this small development
set (7 names, 7 phones, 14 branches), not a generalization claim. Synthetic tests
cover new names/numbers, landlines, suffixes, identifiers and conflicting candidates.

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
Other replies use one schema-constrained request. Quotes allow only whitespace
changes; currency checks reject unseen amounts and invalid explicit addition.
These filters cannot prove entailment. Lead-only acknowledgments bypass the model.
Local refusal text and reply guards reject internal notes and action confirmations.

## Measured comparison and limits

The current run uses Groq `openai/gpt-oss-120b` for both engines. Source/data/model
hashes are frozen and old OpenRouter results remain separate. Successful records
are reused on resume; failed requests remain counted, with unknown usage unknown.

| Full Groq run (60 messages each) | Baseline | Replacement |
|---|---:|---:|
| Requests including failed attempts | 278 | 53 |
| Requests/message | 4.63 | 0.88 |
| Known input + output tokens | 150,702 | 99,279 |
| Requests missing token usage | 4 | 0 |
| Mean / p95 wall latency | 33.98 / 52.19 s | 14.98 / 41.98 s |
| Script heuristic | 75% | 100% |

The replacement uses 80.9% fewer requests. Four baseline attempts have unknown token
usage, so only known token subtotals are compared, not an invented exact total.
Audited phone precision/recall is 0.875/1.00 for the baseline and 1.00/1.00 for
the replacement; both have 1.00 name/branch precision/recall on this small set.
Groq does not expose billed cost in these responses. `production_cost_estimate.json`
separately applies published paid-tier token prices and a cache range; that is not
the actual free-account bill. Latency includes free-tier pacing; HTTP step latency
is separate. Earlier experiments and failures are retained.

The Groq account reports 1,000 requests/day but also limits tokens to 200,000/day;
quota pauses were resumed without discarding failed attempts. The continuation
schedule was removed after all 60 pairs completed. Use `python run_groq.py
--report-only` to regenerate reports without model requests.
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

The glossary, name patterns and price parser have finite coverage. Ambiguities
need clarification; unfamiliar romanization can defeat retrieval. Valid quotes can
accompany unsupported claims, and currency checks can reject correct totals.
Three answerable messages fell back to refusals (c019, c041, c047). The model may
still hallucinate. Nepali fluency and claim support need independent review; this
open development set supports no held-out or zero-error performance claim.

With another week: complete independent answer review; add unseen
multilingual paraphrases and ambiguities; compare local multilingual retrieval
against BM25 on that set; replace fragile table parsing with a reviewed structured
policy import; add only fallbacks justified by observed failures. No UI, database,
deployment or agent framework was built.
