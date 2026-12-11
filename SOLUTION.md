# Running the solution

Python 3.10 or newer. The replacement engine, evaluation harness and local UI
use the standard library; no dependency installation is needed for these commands.
Run from the repository root. The supplied baseline, dataset and KB are preserved.

## Browser chat

Keep your existing `GROQ_API_KEY` in `.env` (never commit or paste it).

```powershell
python -X utf8 webui.py --provider groq --model openai/gpt-oss-20b
```

If the 120B model's free quota is exhausted, select the supported 20B model
explicitly for UI testing with the same key:

```powershell
python -X utf8 webui.py --provider groq --model openai/gpt-oss-20b
```

Stop the existing server with Ctrl+C before restarting and refresh the page.
This override applies to the UI process; it does not edit `.env` or change the
120B evaluation configuration. Expand Reply details to see the configured model.
Selected smoke checks are recorded in `results/ui_models/`. An initial 20B
reply drifted into English for a romanized question. Current source adds an
explicit instruction for each language mode, Latin branch spellings for romanized
replies and a local check for obvious English/script drift. A rejected language
draft returns a romanized formatting-error message, without another model call.
The check is a finite heuristic, not proof of Nepali fluency. Policy omissions
such as the Premium-only sauna condition still need separate review. Free-plan
quotas apply and no model fallback is automatic.

Open **http://127.0.0.1:8765** in your browser. Keep the terminal running;
press Ctrl+C to stop. If that port is occupied, add `--port 8766` and open the
printed address. The interface uses `pulse.engine.Engine`, exactly like `chat.py`.

Type in English, Nepali or romanized Nepali, or use an example question. Replies
have expandable sources, current-message lead fields, request counts and latency.
New conversation clears the tab's history. There is no account lookup, booking,
CRM write, database or transcript persistence. Live questions, recent history and
retrieved KB context are sent to the selected provider. Keys stay in Python. Provider errors distinguish rate limits, key/access
problems and incomplete replies. Rate-limit messages include the provider retry
estimate when available; quota recovery may only allow a few requests.

Offline preview (AI routes return placeholders, not real model answers):

```powershell
python -X utf8 webui.py --mock
```

The server binds to loopback only. It serves an explicit asset allowlist, checks
Host/Origin and a per-process request token, limits inputs, serializes provider
requests for pacing, and does not serve `.env`. This is a local demonstration,
not a deployed multi-user service.

## Terminal chat

```powershell
python -X utf8 chat.py --provider groq --interactive
```

Type `/exit` to stop. Add `--json` for diagnostic JSON, or `--mock` for offline
placeholders. Both interfaces use the same engine and current-message extraction.

## Evaluation

One command runs/resumes the final comparison and writes cost estimates:

```powershell
python -X utf8 run_groq.py --retry-errors
```

It runs/resumes the 20B baseline in `results/groq_20b_baseline/`, then the solution
comparison in `results/groq_20b/`. Baseline provider/model/data and adapter identity
are verified before reuse. Both engines use `openai/gpt-oss-20b`.
This saves new baseline inference; original requests, failures and usage remain
in accounting. The fixed model is `openai/gpt-oss-20b` for this run. There is
no automatic model/provider fallback. Keep using your free-plan account; the
program does not purchase credits or enable billing.

To rebuild only the saved report without inference:

```powershell
python -X utf8 run_groq.py --report-only
```

Offline harness and regression checks:

```powershell
python -X utf8 evaluate.py --provider groq --mock --out results/local_ui --resume
python -X utf8 -m unittest discover -s tests -v
```

A manifest binds each run to its source/data/model hashes and saves source
snapshots. Use a **new output directory** after engine/data/model changes.
Resuming skips successful rows. Explicit retries retain failed attempts in usage;
provider errors stop the run. Unknown usage and billed cost stay unknown. Wall
latency includes quota pacing and is not a controlled HTTP latency benchmark.
`production_cost_estimate.json` is a hypothetical paid-tier estimate using the
recorded price card, not the actual free-account bill.

## Results and review

- `results/groq_20b/`: current 20B comparison, 49/60 pairs complete.
- `results/groq_20b_baseline/`: complete new 20B baseline; earlier failed attempts retained.
- `results/groq_final/`: preserved earlier document-ID revision, incomplete due to
  free quota. It predates the language fix; current source must not be mixed into it.
- `results/groq_full/`: preserved first complete 60-message comparison.
- `results/groq_reviewed/`: intermediate quote-validation revision, preserved with
  its own source snapshot; do not attribute its results to the final source.
- `results/answer_review/`: AI-assisted source review of the original and final
  solution replies, with record hashes and explicit limitations.
- Other result directories: earlier pilots, offline runs and judge experiments.
  Mock usage is simulated; pilots are selected examples, not overall quality scores.

The final evidence schema asks the model to select retrieved document IDs. Python
attaches the original document text. This prevents invented or paraphrased quote
strings; it does **not** prove that every claim follows from a cited document.
Local monthly-price and schedule routes read values from the KB. Unknown policy
shapes fall back to the general route. The Dashain wording is surfaced as ambiguous.

Groundedness, correct-refusal and fluency need independent validation. AI-assisted
review is identified as such and is not imported as validated quality scoring.
The earlier judge failed its calibration gate and remains unused. See
[NOTES.md](NOTES.md) and [evaluation rules](eval/README.md) for limitations and label
audits. The optional UI is additional demonstration work, not a task requirement.
