# Evaluation report

Mode: **mock**. Requested: 60 messages.

Successful paired messages: **60/60**. Full dataset size: 60; a pilot is not a full evaluation.

Mock runs measure local extraction/retrieval only. Model quality and simulated usage are not production results.

| Engine | Outputs | Errors | Calls/message | Tokens (known) | Cost USD | Mean / p95 seconds |
|---|---:|---:|---:|---:|---:|---|
| baseline | 60 | 0 | 4.0 | 80543 | 0.0 | 0.0033563833333333333 / 0.003542 |
| solution | 60 | 0 | 0.8833333333333333 | 91256 | 0.0 | 0.0005708999999999999 / 0.000797 |

Full per-field metrics, language slices, original/audited labels, review coverage and step attribution are in `summary.json`.

Missing reviews are unscored. Citation validity is not semantic groundedness. A refusal can be grounded while failing to answer an answerable question.

Free models can have equal $0 bills: fewer calls/tokens are efficiency savings, not measured dollar savings.
