# Evaluation report

Mode: **mock**. Requested: 3 messages.

Successful paired messages: **3/3**. Full dataset size: 60; a pilot is not a full evaluation.

Mock runs measure local extraction/retrieval only. Model quality and simulated usage are not production results.

| Engine | Outputs | Errors | Calls/message | Tokens (known) | Cost USD | Mean / p95 seconds |
|---|---:|---:|---:|---:|---:|---|
| baseline | 3 | 0 | 4.0 | 3974 | 0.0 | 0.003346333333333333 / 0.003436 |
| solution | 3 | 0 | 1.0 | 5129 | 0.0 | 0.0013656666666666667 / 0.003245 |

Full per-field metrics, language slices, original/audited labels, review coverage and step attribution are in `summary.json`.

Missing reviews are unscored. Citation validity is not semantic groundedness. A refusal can be grounded while failing to answer an answerable question.

Free models can have equal $0 bills: fewer calls/tokens are efficiency savings, not measured dollar savings.
