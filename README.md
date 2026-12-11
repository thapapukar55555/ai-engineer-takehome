# Pulse Fitness Support Engine

A customer-support engine for the supplied Pulse Fitness knowledge base. It
handles English, Nepali in Devanagari, and romanized Nepali, and extracts customer
names, phone numbers, and preferred branches from incoming messages.

The implementation uses local retrieval, deterministic lead extraction and
source-checked FAQ routes. Other questions use one model request, followed by
JSON, evidence, currency and language checks. The browser UI and terminal chat
use the same engine.

## Run locally

Python 3.10 or newer. The solution and evaluation harness use the standard library.

Add your Groq key to the local `.env` file:

```dotenv
GROQ_API_KEY=your_key_here
```

Start the browser chat:

```powershell
python -X utf8 webui.py --provider groq --model openai/gpt-oss-20b
```

Open [localhost:8765](http://127.0.0.1:8765). Keep the terminal running and press
Ctrl+C to stop. Each reply has expandable sources, extracted fields and request
details. Keys stay on the Python side; `.env` is excluded from Git.

For terminal chat:

```powershell
python -X utf8 chat.py --provider groq --interactive
```

The terminal command uses the model configured in `.env`. Add
`GROQ_MODEL=openai/gpt-oss-20b` there to select the same model as the browser command.

## Interface

The local browser prototype has responsive layouts for mobile, tablet and desktop.
It includes example-question buttons, keyboard submission, expandable source
panels, loading feedback and conversation reset. Hover/focus transitions and
smooth chat scrolling provide interaction feedback; reduced-motion preferences
are respected. See [UI checks](docs/ui-checks.md) for breakpoints and verification.

## Evaluation

Run the 20B baseline and solution comparison in a new output directory:

```powershell
python -X utf8 run_groq.py --out results/groq_20b_hours --retry-errors
```

Regenerate the saved report without model requests:

```powershell
python -X utf8 run_groq.py --report-only
```

Run the regression tests:

```powershell
python -X utf8 -m unittest discover -s tests -v
```

The harness records lead precision/recall, request counts, usage, latency,
retrieved context and review coverage. It retains failed attempts and binds each
run to its source, data and model. Existing successful rows are reused on resume.

### Recorded results

The current 20B baseline covers all 60 messages. The paired comparison currently
covers **49/60 messages**; the remaining messages await free provider quota.
That saved run predates the latest opening-hours and follow-up fixes; it does not measure this
revision. Source checks prevent combining outputs from different revisions.
Full answer-quality scoring is not yet complete. These results should not be
presented as a finished 60-message comparison.

- [20B comparison](results/groq_20b/report.md)
- [Implementation decisions and limitations](NOTES.md)
- [Evaluation definitions and review provenance](eval/README.md)

Earlier runs are retained under `results/`, with their own source snapshots.
Their measurements apply to those revisions. Paid-tier cost estimates are
separate from provider billing; unreported usage or cost remains unknown.

## Project files

| Path | Purpose |
|---|---|
| `pulse/` | Retrieval, extraction, policy routes and response validation |
| `chat.py` | Terminal chat |
| `webui.py`, `ui/` | Local browser chat |
| `evaluate.py`, `run_groq.py` | Baseline/solution evaluation and resumption |
| `tests/` | Regression tests |
| `kb/`, `business_profile.json` | Supplied business knowledge and configuration |
| `conversations.jsonl` | Supplied evaluation messages and labels |
| `eval/label_audit.jsonl` | Proposed label corrections; originals are preserved |

See [SOLUTION.md](SOLUTION.md) for additional commands,
[TASK.md](TASK.md) for the assessment requirements, and the
[original assignment README](docs/assignment-readme.md) for the dataset format.

## AI tool disclosure

OpenAI Codex assisted with implementation, tests, debugging and documentation.
See [AI_USAGE.md](AI_USAGE.md) for the scope of assistance and review limitations.
