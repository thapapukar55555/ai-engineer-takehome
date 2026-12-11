# Answer review and observed fixes

Reviewed December 11, 2026 by Codex. These are **AI-assisted source checks**, not
independent human review, a calibrated judge, or validated quality percentages.
No reviews were imported into the harness's official quality metrics.

- `original_review.jsonl`: all 60 original solution replies. Nineteen findings
  include omissions, unsupported assertions, language fit and false refusals.
- `intermediate_review.jsonl`: all 60 replies from the complete intermediate run.
  Eleven residual findings are documented; these counts are not quality scores.
- `final_partial_review.jsonl`: the 5 successful replies currently available from final source; the rest remain unreviewed.
- `fix_replay.json`: five observed cases replayed against current source, with
  zero new provider requests. Replayed provider text is identified and hashed.

Each JSONL finding binds to a canonical hash of its exact recorded result. A
review of one reply must not be applied to a later regenerated reply.

| Case | Observed problem | Change and verification |
|---|---|---|
| c019 | Repeated proposed NPR 60,000 was treated as an offered price | Only explicit denials may repeat a number present in the customer's message. Offered prices still require KB support. Live intermediate reply quotes 75,000 and registration waiver. |
| c041 | Correct 9,000 total lacked the guard's required arithmetic | General monthly overviews read the KB table, show the surcharge addition, and include registration in three language modes. Live and current local checks pass. |
| c047 | Exact seven-character eSewa bullet was deemed too short | Validate actual source membership, not an arbitrary character threshold; final schema selects source IDs and copies text locally. Live intermediate and legacy-response replay pass. |
| c044 | Sunday response used weekday times | Narrow KB-parsed schedule route returns Thamel Sunday 07:00-19:00; mutation test confirms times come from the KB. |
| c059 | Invented equivalence between first day of Dashain and Ghatasthapana | Surface the KB ambiguity and request confirmation, without inventing a calendar date or normal hours for other holidays. |

The intermediate prompt revision still produced paraphrased-evidence refusals on
c016 and c017. The final schema removes model-written quotes. It does not remove
the possibility of an unsupported answer with a real citation. The full final
live rerun is pending free token quota; successful rows and failed attempts are
retained in `results/groq_final/`. Run `python -X utf8 run_groq.py --retry-errors`
when quota is available. Do not present intermediate results as final-source results.

Remaining review priorities: callback wording without an action integration,
complete trial booking conditions, PAR-Q requirements, transfer conditions,
registration fees on multi-part queries and natural Nepali. These are explicitly
recorded rather than hidden behind passing unit tests or source citations.

UI checks: desktop and narrow browser layouts; local pricing response; lead
extraction; expandable sources; New conversation reset; live mode configuration;
romanized local overview; provider quota error with the question retained for
retry. Unit coverage includes Origin/Host/token checks, static file allowlist,
input limits, per-tab history boundaries and redaction of upstream errors.
