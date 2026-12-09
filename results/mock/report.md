# Evaluation report

Mode: **mock**. Requested: 60 messages.

Mock runs measure local extraction/retrieval only. Model quality and simulated usage are not production results.

| Engine | Outputs | Errors | Calls/message | Tokens (known) | Cost USD | Mean / p95 seconds |
|---|---:|---:|---:|---:|---:|---|
| baseline | 60 | 0 | 4.0 | 80543 | 0.0 | 0.00390245 / 0.005263 |
| solution | 60 | 0 | 1.0 | 118967 | 0.0 | 0.00055315 / 0.000746 |

Full per-field metrics, language slices, original/audited labels, review coverage and step attribution are in `summary.json`.

Missing reviews are unscored. Citation validity is not semantic groundedness. A refusal can be grounded while failing to answer an answerable question.

Free models can have equal $0 bills: fewer calls/tokens are efficiency savings, not measured dollar savings.
