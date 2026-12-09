# Evaluation report

Mode: **live**. Requested: 3 messages.

Successful paired messages: **3/3**. Full dataset size: 60; a pilot is not a full evaluation.

Mock runs measure local extraction/retrieval only. Model quality and simulated usage are not production results.

| Engine | Outputs | Errors | Calls/message | Tokens (known) | Cost USD | Mean / p95 seconds |
|---|---:|---:|---:|---:|---:|---|
| baseline | 3 | 0 | 4.666666666666667 | 6845 | 0 | 15.215579333333334 / 19.007421 |
| solution | 3 | 0 | 0.3333333333333333 | 2339 | 0 | 1.5318283333333333 / 4.591476 |

Full per-field metrics, language slices, original/audited labels, review coverage and step attribution are in `summary.json`.

Missing reviews are unscored. Citation validity is not semantic groundedness. A refusal can be grounded while failing to answer an answerable question.

Free models can have equal $0 bills: fewer calls/tokens are efficiency savings, not measured dollar savings.
