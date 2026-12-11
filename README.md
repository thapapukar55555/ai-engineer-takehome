# Pulse Fitness Support Engine

A multilingual support assistant for the fictional Pulse Fitness Nepal business,
built for the Vrit Technologies AI Engineer assessment. It answers questions from
the supplied knowledge base and extracts customer names, phone numbers and
preferred branches. The browser chat, terminal client and evaluation harness use
the same Python engine.

## Features

- English, Devanagari Nepali and romanized Nepali replies.
- Local knowledge-base retrieval without an embedding API or external database.
- Source-checked replies for supported pricing, hours and policy questions.
- Short follow-up context for questions such as “And Saturday?” or “What documents do we need?”
- Current-message lead extraction, including Unicode digits and formatted phone numbers.
- Expandable sources, extracted fields, request counts, latency and token usage.
- A responsive chat interface with keyboard controls, loading feedback and conversation reset.

The assistant explains documented processes; it cannot access membership accounts,
book trials, transfer memberships or send enquiries to staff.

## Quick start

Use **Python 3.10 or newer**. The application and regression tests use the Python
standard library; no additional Python packages are required.

From the repository folder, create a local `.env` file:

```dotenv
GROQ_API_KEY=your_key_here
GROQ_MODEL=openai/gpt-oss-20b
```

Start the browser chat:

```powershell
python -X utf8 webui.py --provider groq --model openai/gpt-oss-20b
```

Open **[http://127.0.0.1:8765](http://127.0.0.1:8765)**. Keep the terminal running;
press **Ctrl+C** to stop the server.

For terminal chat:

```powershell
python -X utf8 chat.py --provider groq --interactive
```

To explore the interface without an API key:

```powershell
python -X utf8 webui.py --mock
```

Mock mode runs local policy routes but uses placeholders for model-generated
replies. It does not measure live model quality.

Live requests send questions and recent conversation context to Groq. API keys
stay on the server; `.env` is excluded from Git. The chat app keeps conversation
history in memory, clears it on refresh/reset, and does not write chat transcripts
to disk. Evaluation commands separately save their inputs and outputs.

## How it works

1. **Extract and classify.** Detect the current message's language and extract lead
   fields locally. Earlier messages never become newly extracted lead fields.
2. **Resolve and retrieve.** Resolve supported short follow-ups to topic and branch
   hints, then retrieve relevant Markdown documents with local BM25 search.
3. **Answer.** Recognized policy routes parse values and conditions from the KB.
   Other questions use one generation request with the retrieved context.
4. **Validate and display.** Check the model's JSON structure, evidence IDs,
   source text, currency amounts, clock times and obvious romanized-language drift.
   Attach the cited documents and request diagnostics to the result.

Local routes make **zero model requests**; the general route makes at most **one
generation request per message**. These validation checks are bounded safeguards,
not a general proof that every model-generated sentence is supported.

## Try it

| Message | Behavior to inspect |
|---|---|
| `What is the annual Premium price at Jhamsikhel, including all fees?` | Annual price and surcharge, registration waiver, pricing source |
| `What are Baluwatar's opening hours on Sunday?` followed by `And Saturday?` | Branch context and the correct day's hours |
| `Ma dui hapta bahira janchhu. Membership freeze garna milcha?` | Romanized reply with freeze limits and conditions |
| `म १५ वर्षको भएँ। जिम र समूह कक्षामा सहभागी हुन पाउँछु?` | Nepali script and age-related restrictions |
| `My name is Anish Shrestha. My phone is +977 984-123-4567. I prefer Baluwatar.` | Name, normalized phone and branch extraction |

Open **Sources & reply details** to inspect each response. Use **New conversation**
to clear context between independent scenarios.

## Interface

Desktop uses the full sidebar, tablet uses a narrower sidebar, and mobile uses a
full-width conversation. Example-question buttons, Enter-to-send, Shift+Enter for
newlines, source disclosures and loading states make the prototype interactive.
Hover transitions and smooth scrolling respect reduced-motion preferences.

The interface was inspected at **1280 × 900**, **820 × 1180** and **390 × 844**.
See [UI checks](docs/ui-checks.md) for breakpoints and the scope of verification.

## Tests and evaluation

Run the regression suite:

```powershell
python -X utf8 -m unittest discover -s tests -v
```

**117 tests pass** on the latest revision. Coverage includes retrieval, extraction,
source validation, source-data changes, policy exceptions, follow-up context,
language handling, provider errors, safe resumption and the local web server.

| Validation | Recorded coverage | Scope |
|---|---|---|
| Regression suite | 117 passing tests | Latest implementation; offline checks |
| [Original 120B comparison](results/groq_full/report.md) | 60/60 baseline/solution pairs | Earlier frozen revision |
| [Revised 120B comparison](results/groq_reviewed/report.md) | 60/60 baseline/solution pairs | Earlier frozen revision |
| [20B baseline](results/groq_20b_baseline/report.md) | 60/60 messages | Recorded baseline |
| [20B comparison](results/groq_20b/report.md) | 49/60 baseline/solution pairs | Earlier frozen revision; quota-limited |

Regression tests cover the latest fixes, and manual chat checks informed their
development. A full provider comparison for this revision and validated
answer-quality scoring are not recorded. Historical measurements apply to their
saved source snapshots.

To evaluate the current revision in a separate output directory:

```powershell
python -X utf8 run_groq.py --out results/groq_20b_latest --retry-errors
```

Repeat the same command to resume after quota is available. Regenerate its report
without model requests:

```powershell
python -X utf8 run_groq.py --out results/groq_20b_latest --report-only
```

The harness records lead precision/recall, requests, tokens, cost availability,
mean/p95 latency and review coverage. Failed attempts remain in the accounting.
Source and data checks prevent combining different revisions in one run.
Unreported billing remains unknown; paid-tier estimates are separate from bills.

## Repository guide

| Path | Purpose |
|---|---|
| `pulse/` | Retrieval, extraction, follow-ups, policy parsing and validation |
| `chat.py` | Terminal client |
| `webui.py`, `ui/` | Local browser chat |
| `evaluate.py`, `run_groq.py` | Baseline/solution evaluation and resumption |
| `tests/` | Regression suite |
| `kb/`, `business_profile.json` | Supplied business knowledge and configuration |
| `conversations.jsonl` | Supplied evaluation messages and labels |
| `eval/label_audit.jsonl` | Proposed label corrections; originals are preserved |
| `results/` | Saved runs, reports and source provenance |

[NOTES.md](NOTES.md) explains implementation choices and limitations.
[SOLUTION.md](SOLUTION.md) provides additional commands, and
[eval/README.md](eval/README.md) defines metrics and review provenance.
The assessment is preserved in [TASK.md](TASK.md) and the
[original assignment README](docs/assignment-readme.md).

## AI tool disclosure

I developed this project with AI assistance. I directed the work, tested chat
scenarios and used the results to guide corrections. OpenAI Codex assisted with
code generation, debugging, tests and documentation; Groq-hosted GPT-OSS supplies
model-generated replies. See [AI_USAGE.md](AI_USAGE.md) for contribution details
and review limitations.
