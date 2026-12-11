# Implementation notes

Current push checkpoint: the free 20B baseline is complete (60/60), but only
49/60 baseline/solution pairs are complete in `results/groq_20b/`. The run was
stopped at the user's request to prepare a stable push. Groq's daily token quota
is the remaining inference constraint for that recorded revision.
Quality scoring is unfinished: the saved baseline source audit is a draft, not a
completed 120-output review. Do not claim full evaluation or zero-error quality.

Subsequent UI testing found false refusals for generic opening-hours questions.
The latest code retrieves the schedule explicitly and parses complete regular
hours locally when no day is specified. Regression tests cover branch hours,
all-branch hours with an order ID, and changed source times. The saved 49/60 run
predates this fix; source checks prevent resuming it with changed code. A new
output directory is required to evaluate the latest revision.

Follow-up fixes use the last eight conversation messages to resolve topic and
branch hints from customer turns. Earlier bot claims are not retrieval evidence
or lead fields. The reported weekly-hours and trainer/female/male sequence is
covered by offline regression tests, including romanized and Devanagari replies.
Trainer availability/roster guidance is source-checked locally; absent male
availability is described as unknown. Model clock times must occur in the cited
source, and refusal contacts are read from the contact document and cited.
These checks do not establish general semantic entailment for every model reply;
the full quality review is still required.
Additional regression cases separate trainer counts from gender availability,
prevent existential "there" from carrying a previous price topic into branch
questions, and compose basic name/address/monthly-price replies with each source.
Later UI checks added full freeze-policy parsing, the half-now/half-next-month
instalment paraphrase, Nepali age suffixes, and an absence guard for an unlisted
weight-loss package. Missing documentation must remain unknown, not a denial.
Annual pricing reads the 12-month table and annual surcharge, with registration
waived; transfer replies retain all conditions. Trial-booking prompts reuse
recent customer-provided fields without reporting them as newly extracted leads.

Older complete 120B runs remain in `results/groq_full/` and `results/groq_reviewed/`.
Their historical measurements below do not describe the current 20B revision.

## Decisions and evidence

Current-message name, phone and branch extraction, language/script detection,
BM25 retrieval and indexing are local. Unicode digits, separators, number words,
branch variants and business-number exclusions need no model. Ambiguous numbers
and branches stay empty. Audited lead precision/recall is 1.00 on the complete
60-message development runs: just 7 names, 7 phones and 14 branches, not a claim
about new inputs. The baseline phone precision/recall is 0.875/1.00.

Retrieval preserves complete short documents and deduplicates translations in
favour of the fuller English policy. Top-3 supporting-document overlap is 40/40
for the solution versus 30/40 for the baseline. This does not establish answer
correctness or context completeness. There are no indexing provider requests.

Simple monthly prices and branch/day hours are parsed from the KB. Tests mutate
a price or opening time and verify the answer changes; business prices/times are
not hardcoded. Monthly overviews include registration and the branch surcharge.
Dashain's ambiguous wording is acknowledged rather than resolved using outside
knowledge. Complex queries and changed policy shapes use the general route.
Lead acknowledgments also use zero requests; all remaining replies use at most one.

The final model schema selects retrieved document IDs. Python attaches original
source text, avoiding invented/paraphrased quotes and arbitrary quote-length
failures (the exact bullet `- eSewa` is seven characters). Legacy quotes can still
be replayed and checked. Currency checks validate known amounts and explicit
addition; a customer's proposed price can only be repeated in a narrow denial,
never treated as evidence for an offered price. Source selection and numeric
checks cannot prove semantic entailment. Explicit per-mode language instructions
and a local check block obvious English/script drift on romanized questions.
No translation/retry call is added; finite language cues are not fluency validation.

## Measurements and answer review

Both engines use Groq `openai/gpt-oss-120b`. The unchanged recorded baseline is
reused only after provider/model/data/source and adapter verification. Each run
has source snapshots and hashes. Failures stay counted on retries; unknown usage
and actual billed cost remain unknown.

| Complete intermediate run, 60 messages each | Baseline | Replacement |
|---|---:|---:|
| Requests, including failed attempts | 278 | 47 |
| Requests/message | 4.63 | 0.78 |
| Known input + output tokens | 150,702 | 97,118 |
| Requests missing token usage | 4 | 0 |
| Mean / p95 wall latency | 33.98 / 52.19 s | 11.40 / 35.23 s |
| Script heuristic | 75% | 100% |

This revision used 83.1% fewer requests. Token values are known subtotals, not an
invented exact baseline total. Latency includes free-tier pacing across separate
batches. Paid-equivalent estimates are hypothetical, not free-account invoices.

All 60 original and 60 intermediate solution replies were reviewed against the
KB, with record hashes and AI-assisted provenance in `results/answer_review/`.
Findings include wrong Sunday hours, a false Dashain assertion, false refusals,
missing trial/health conditions and callback phrasing without an action backend.
The three initial refusal cases pass live intermediate checks and current-source
offline replay. Final document-ID replies still need full live review; residual
trial conditions, health forms and callback wording need attention. These reviews
are not independent human validation and are not imported as official quality
scores. The separate model judge failed its predeclared language gate (18/20,
required 19/20); groundedness/refusal/completeness metrics remain unscored.

## Data, limits and next work

Four hashed label corrections are proposed without modifying original records:
c009 mislabels an order ID as a phone, c030 invents 42 account-specific remaining
days, c041 gives Plus as 4,500 instead of 5,200, and c059 invents five closure days.
Both original and audited metrics are reported. Tenant rules allow nine-digit
Kathmandu landlines despite the README's blanket ten-digit normalization; padding
an invented digit would corrupt them.

Finite glossary/name patterns and table parsers can miss unseen inputs. Script
matching is not fluency. No account actions, bookings or CRM writes are performed.
A small optional local browser UI was added at the user's request after the
initial implementation; it uses the same engine, keeps keys in Python and saves
no transcript. It is not a required deliverable or a production service.

With another week: complete the final live run and independent Nepali/claim review,
resolve the recorded omissions, add held-out multilingual paraphrases, compare
retrieval on them, and replace fragile table parsing with a reviewed structured
policy import. No independent quality improvement or actual dollar saving is
claimed until the remaining measurements support it.
