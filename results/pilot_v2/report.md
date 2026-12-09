# Evaluation report

Mode: **live**. Requested: 5 messages.

Mock runs measure local extraction/retrieval only. Model quality and simulated usage are not production results.

| Engine | Outputs | Errors | Calls/message | Tokens (known) | Cost USD | Mean / p95 seconds |
|---|---:|---:|---:|---:|---:|---|
| baseline | 5 | 0 | 4.4 | 10639 | 0 | 21.2118392 / 42.973508 |
| solution | 5 | 0 | 1.0 | 9814 | 0 | 4.7162616 / 6.257175 |

Full per-field metrics, language slices, original/audited labels, review coverage and step attribution are in `summary.json`.

Missing reviews are unscored. Citation validity is not semantic groundedness. A refusal can be grounded while failing to answer an answerable question.

Free models can have equal $0 bills: fewer calls/tokens are efficiency savings, not measured dollar savings.
