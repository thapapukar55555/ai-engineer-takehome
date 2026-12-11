# Recorded run complete — December 11, 2026

All 60 messages have successful final outputs from both engines. The scheduled
continuation was deleted; no further automatic inference is required.

- Model: Groq `openai/gpt-oss-120b` for both engines.
- Requests including retained failures: baseline 278; replacement 53.
- Replacement average: 0.88 requests/message, within the <=2 budget.
- Known tokens: baseline 150,702; replacement 99,279.
- 4 baseline attempts have missing token usage; those are not treated as zero total usage.
- Actual billing: not exposed by the provider. Published-price estimates are
  labelled counterfactuals in `production_cost_estimate.json`, not an invoice.
- Replacement validation fallbacks: c019, c041, c047.

Independent claim-level and Nepali-language review remains outstanding. The
composite model-judge calibration failed its language gate; no main-run quality
scores were imported. Completion of generation is not a zero-error guarantee or
submission approval. No repository push or assignment submission was performed.
