# Evaluation report

Mode: **live**. Requested: 60 messages.

Successful paired messages: **52/60**. Full dataset size: 60; a pilot is not a full evaluation.

Mock runs measure local extraction/retrieval only. Model quality and simulated usage are not production results.

| Engine | Outputs | Errors | Calls/message | Tokens (known) | Cost USD | Mean / p95 seconds |
|---|---:|---:|---:|---:|---:|---|
| baseline | 53 | 1 | 4.509433962264151 | 127783 | None | 36.131669528301884 / 53.330676 |
| solution | 52 | 0 | 0.8846153846153846 | 85491 | None | 14.488960653846153 / 42.80794 |

Full per-field metrics, language slices, original/audited labels, review coverage and step attribution are in `summary.json`.

Missing reviews are unscored. Citation validity is not semantic groundedness. A refusal can be grounded while failing to answer an answerable question.

Free models can have equal $0 bills: fewer calls/tokens are efficiency savings, not measured dollar savings.
