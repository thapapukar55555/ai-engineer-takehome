# Evaluation report

Mode: **live**. Requested: 2 messages.

Successful paired messages: **0/2**. Full dataset size: 60; a pilot is not a full evaluation.

Mock runs measure local extraction/retrieval only. Model quality and simulated usage are not production results.

| Engine | Outputs | Errors | Calls/message | Tokens (known) | Cost USD | Mean / p95 seconds |
|---|---:|---:|---:|---:|---:|---|
| baseline | 0 | 0 | None | 0 | 0 | None / None |
| solution | 2 | 0 | 1.0 | 4396 | None | 5.088860500000001 / 9.225352 |

Full per-field metrics, language slices, original/audited labels, review coverage and step attribution are in `summary.json`.

Missing reviews are unscored. Citation validity is not semantic groundedness. A refusal can be grounded while failing to answer an answerable question.

Free models can have equal $0 bills: fewer calls/tokens are efficiency savings, not measured dollar savings.
