# Evaluation report

Mode: **live**. Requested: 60 messages.

Successful paired messages: **49/60**. Full dataset size: 60; a pilot is not a full evaluation.

Mock runs measure local extraction/retrieval only. Model quality and simulated usage are not production results.

| Engine | Outputs | Errors | Calls/message | Tokens (known) | Cost USD | Mean / p95 seconds |
|---|---:|---:|---:|---:|---:|---|
| baseline | 60 | 0 | 4.316666666666666 | 131795 | None | 21.54450395 / 52.7934 |
| solution | 50 | 1 | 0.5 | 36231 | None | 4.0243884 / 33.002264 |

Full per-field metrics, language slices, original/audited labels, review coverage and step attribution are in `summary.json`.

Missing reviews are unscored. Citation validity is not semantic groundedness. A refusal can be grounded while failing to answer an answerable question.

Free models can have equal $0 bills: fewer calls/tokens are efficiency savings, not measured dollar savings.

## Answer quality

Review scores are estimates with the provenance below, not guarantees. Missing reviews remain unscored.

| Engine | Reviewed | All claims supported | Claim support | Correct refusal | Complete answer | Language fit | Script heuristic |
|---|---:|---:|---:|---:|---:|---:|---:|
| baseline | 0/60 | None | None | None | None | None | 0.7166666666666667 |
| solution | 0/50 | None | None | None | None | None | 0.98 |

## Lead capture (audited labels)

| Engine | Field | Precision | Recall |
|---|---|---:|---:|
| baseline | name | 0.7 | 1.0 |
| baseline | phone | 0.6363636363636364 | 1.0 |
| baseline | preferred_branch | 0.9333333333333333 | 1.0 |
| solution | name | 1.0 | 1.0 |
| solution | phone | 1.0 | 1.0 |
| solution | preferred_branch | 1.0 | 0.9230769230769231 |
