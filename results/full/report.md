# Evaluation report

Mode: **live**. Requested: 60 messages.

Successful paired messages: **11/60**. Full dataset size: 60; a pilot is not a full evaluation.

Mock runs measure local extraction/retrieval only. Model quality and simulated usage are not production results.

| Engine | Outputs | Errors | Calls/message | Tokens (known) | Cost USD | Mean / p95 seconds |
|---|---:|---:|---:|---:|---:|---|
| baseline | 13 | 0 | 3.8461538461538463 | 23177 | 0 | 12.920668076923077 / 25.781521 |
| solution | 11 | 0 | 0.8181818181818182 | 15065 | 0 | 4.091548 / 7.454441 |

Full per-field metrics, language slices, original/audited labels, review coverage and step attribution are in `summary.json`.

Missing reviews are unscored. Citation validity is not semantic groundedness. A refusal can be grounded while failing to answer an answerable question.

Free models can have equal $0 bills: fewer calls/tokens are efficiency savings, not measured dollar savings.
