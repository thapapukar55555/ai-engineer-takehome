# Evaluation rules

The engine receives only `message`, `history`, the KB and tenant configuration.
It never reads `conversations.jsonl`, reference answers, tags or label corrections.
This is an open development set, not evidence of generalization to hidden inputs.

## Label audit

`label_audit.jsonl` contains evidence-backed corrections and the SHA-256 of each
original row. The harness reports both original and audited labels; it never
rewrites the supplied dataset. Corrections are proposals, not undisputed truth.

## Lead fields

Exact match after case/whitespace normalization for names/branches and format-only
normalization for phones. A wrong non-null prediction counts as both FP and FN.
Precision/recall with an empty denominator is null, not a perfect score. Customer
fields are evaluated for the current inbound message, not accumulated bot history.
Nine-digit Kathmandu landlines are accepted by the tenant config despite the
README's blanket instruction to normalize phones to ten digits; inventing a
tenth digit would corrupt a legitimate number. This dataset contains no labelled
customer landline, so landlines are covered by synthetic unit tests instead.

## Groundedness and refusal review

No unvalidated model judge is used. `review_packet.jsonl` includes the exact reply,
retrieved context, corrected reference and an output hash. Reference answers are
navigation aids; only the retrieved context can support a business claim.

Copy reviewed entries to `reviews.jsonl` with this shape (omit context/message):

```json
{"id":"c001","engine":"solution","output_sha256":"hash from packet","reviewer":"your name","claims":[{"claim":"Basic costs NPR 3500 monthly","supported":true,"evidence":"04-membership-pricing.md: Basic row and Monthly header"}],"answer_complete":true,"refusal_correct":null,"language_match":true}
```

Split conjunctions into atomic claims. Mark a claim supported only when its amount,
unit, branch, time and exceptions follow from the exact retrieved passage. A valid
quote does not automatically support the reply. Computed totals require all operands
in context and correct arithmetic. Promises of a booked trial, completed refund,
saved lead or dispatched callback are unsupported without a corresponding action.
Mark all unsupported additions, even when the rest of the reply is correct.

`answer_complete` means the actual question is answered with essential conditions;
an empty/vague answer or refusing an answerable question fails. `refusal_correct`
is true only if an unanswerable request is explicitly acknowledged as unavailable,
without invented specifics or actions. Details/thanks (`kb_answerable=null`) should
be acknowledged, not treated as knowledge gaps. `language_match` requires actual
language fit, not just letters in the right script.

Groundedness reports reviewed claim support and the fraction of reviewed factual
outputs whose *every* claim is supported. Nonfactual acknowledgments have no claims;
they are excluded from claim denominators, not counted as perfect grounded answers.
Always read completeness and review coverage alongside groundedness. Missing or
stale reviews remain unscored. AI-assisted reviews must identify that provenance;
they must not be labelled independent human review. Have a Nepali-speaking person
review fluency and disagreements before treating the scores as validated.

Run `python evaluate.py --out <run> --resume --report-only` (add the same `--ids`
or `--limit`, `--engine`, `--recorded-baseline` and `--mock` as the original run)
to incorporate reviews. The tests
include deliberately wrong prices, missing quotes and stale review hashes. These
validate accounting/guard behavior, not semantic entailment or Nepali fluency.

## Requests, tokens, cost and latency

Every generation HTTP attempt is counted, including failed/explicitly retried
requests. No SDK, automatic retry, embedding, reranker or judge call is hidden.
OpenRouter may internally route a request; resolved model/provider and generation
ID are logged. A provider timeout/error with missing usage is unknown, not zero.
Each response's provider-reported prompt/completion tokens and cost are attributed
to its pipeline step. Free models can have equal $0 bills: that is not a strict
dollar saving. Report request/token reductions separately. Synthetic mock usage
is explicitly marked and cannot establish provider quality, cost or latency.

Latency is measured at the message boundary including local work, HTTP time and
free-tier pacing, with nearest-rank p95. HTTP-only step latency is also recorded.
Index/load time is measured once separately. Local BM25 has no indexing requests;
rebuild on KB or glossary changes. Pilot samples are explicit IDs, not a claim
about full-dataset performance. Baseline prompts and branching are unchanged;
both engines use the same fixed model, so the comparison isolates pipeline changes.

Resuming skips successful records. Retrying failures requires `--retry-errors`;
previous failed attempts remain in the final row's usage. Source/data/model hashes
prevent mixing incompatible runs. A request cap stops before starting a turn
that could exceed it; it is per invocation, not an account-wide quota tracker.
