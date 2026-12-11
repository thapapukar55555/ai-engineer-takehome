# Evaluation report

Mode: **live**. Requested: 60 messages.

Successful paired messages: **5/60**. Full dataset size: 60; a pilot is not a full evaluation.

Mock runs measure local extraction/retrieval only. Model quality and simulated usage are not production results.

| Engine | Outputs | Errors | Calls/message | Tokens (known) | Cost USD | Mean / p95 seconds |
|---|---:|---:|---:|---:|---:|---|
| baseline | 60 | 0 | 4.633333333333334 | 150702 | None | 33.97808498333333 / 52.194716 |
| solution | 6 | 1 | 1.1666666666666667 | 4987 | None | 1.175906 / 3.189625 |

Full per-field metrics, language slices, original/audited labels, review coverage and step attribution are in `summary.json`.

Missing reviews are unscored. Citation validity is not semantic groundedness. A refusal can be grounded while failing to answer an answerable question.

Free models can have equal $0 bills: fewer calls/tokens are efficiency savings, not measured dollar savings.
