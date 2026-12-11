# Running the solution

## Current Groq integration

The Groq key has been verified through its read-only model catalog. The fixed
candidate is `openai/gpt-oss-120b`, which supports strict JSON schema. Both engines
use the same model in a NEW run; no OpenRouter outputs are mixed into Groq results.
The exact proposed prompts are in `results/groq_payload_preview.jsonl`, described
in [GROQ_DATA_PREVIEW.md](GROQ_DATA_PREVIEW.md). The user explicitly approved that
data transfer on December 10, 2026. All 60 paired outputs completed on December 11.
The continuation schedule was removed. `python run_groq.py --report-only`
regenerates the recorded reports without inference requests.

Local commands that do not send assignment data to a provider:

```powershell
python evaluate.py --provider groq --mock --out results/local_groq_final --resume
python -m unittest discover -s tests -v
```

To try your own messages in a readable terminal chat:

```powershell
python -X utf8 chat.py --provider groq --interactive
```

Type `/exit` to stop. Each reply shows current-message lead fields, cited sources
and the number of API requests. This is live unless `--mock` is supplied. Add
`--json` for the original diagnostic output. The chat is not saved as a transcript;
live requests send the message, recent history and retrieved context to Groq.

The approved one-command live run is `python run_groq.py --retry-errors`. It runs
the Groq comparison and writes a separately labelled cost estimate. Requests stop
on provider/quota errors, saved records can be resumed, and Groq rate-limit
headers guide token pacing. Output is capped at 2,048 completion tokens for both
engines. GPT-OSS uses low reasoning effort; reasoning text is not displayed.
Reported completion-token usage still includes reasoning when the provider does.

Use a Groq Free Plan account. This program neither enables billing nor purchases
credits. The documented free-plan models are explicitly allowed; no automatic
model/provider fallback is configured. Groq's completion response may not expose
billed cost: that stays **unknown**, rather than being reported as measured $0.

## Previous OpenRouter workflow (archived)

The commands below describe the previous provider workflow. Its completed records
remain in `results/full/`; that daily automation has been deleted. Because source
hashes are frozen, current source must not be mixed into that historical run.

Python 3.10+; the new engine/harness use only the standard library. No pip install
is needed for these commands. Run from the repository root in PowerShell or a shell.

```powershell
# Safe local evaluation of all 60 inputs; generation is mocked.
python evaluate.py --provider groq --mock --out results/local_groq_final --resume
python -m unittest discover -s tests -v
```

The supplied baseline and dataset are unchanged. For real requests, copy
`.env.example` to `.env` if `.env` does not already exist. Fill `OPENROUTER_API_KEY`
locally. The loader reads `.env` automatically; environment variables take
precedence. Never commit the key. The default fixed free model is
`nvidia/nemotron-3.5-super-vl:free`, verified available on 2026-12-09. This is a
working candidate, not a claim that it is the best multilingual model.

```powershell
python check_provider.py
python -X utf8 chat.py "What is the monthly price of Premium at Jhamsikhel?"

# One command for the full comparison. Stops at the invocation request cap.
python evaluate.py --out results/full --max-requests 45 --resume
```

For daily free-only continuation, use `python resume_free.py`. It checks the key's
reported free allowance first, reserves two requests, caps each invocation at 45,
and stops without inference when fewer than five requests can be reserved.
It resumes `results/full/` and reuses three verified recorded baseline outputs.
`python resume_free.py --prepare` initializes the run locally without an API call.
The user selected free-only runs across days; the full comparison will likely
take about a week and can exceed the employer's two-day deadline.

Check quota before each live run. OpenRouter currently gives accounts with less
than $10 purchased credits 50 free requests/day and 20/minute. The baseline alone
needs multiple requests per message. Re-running the full command resumes saved
records; it does not reset account quota. No paid models or paid/random model
fallbacks are allowed. Errors stop the run; explicit `--retry-errors` retains the
earlier failed attempts in accounting. [OpenRouter limits](https://openrouter.ai/docs/api/reference/limits).

For an explicit small sample:

```powershell
python evaluate.py --ids c002,c028,c041 --out results/new_pilot --max-requests 18
```

Use a fresh output directory after source, data or model changes. A manifest binds
each run to file hashes; new runs also save source snapshots. Individual step usage,
resolved model/provider, generation IDs and exact retrieved context are in JSONL.

## Recorded results

- `results/comparison/`: final three-message comparison; recorded baseline from
  `results/final_pilot/`, verified identical baseline/provider/adapter/data/model.
  Two solution price replies use no model; the romanized reply uses one request.
  Timing comes from separate batches, not a controlled latency benchmark.
- `results/local_v2/`: latest full offline run. Only local lead/retrieval measurements
  are real; model replies, token estimates and call telemetry are simulated.
- `results/pilot/`, `solution_probe/`, `pilot_v2/`, `final_pilot/`: exploratory live
  runs, including rate limits, truncation and overly strict guard failures. Earlier
  exploratory runs have hashes but no source snapshots; later ones have snapshots.
- `results/baseline_initial_mock.jsonl`: original baseline smoke run, recorded
  before implementation. Earlier offline development runs are retained under
  `mock/`, `offline/` and `local/`; they are not the current offline results.
- `results/lead_refusal_pilot/`: two additional live checks. Lead extraction passed,
  but the lead-only reply falsely claimed recording and exposed evidence notes.
  The subsequent local acknowledgment route and reply-format guards address that
  observed failure. These fixes are tested locally, not presented as new live scores.

The final live pilot reduced requests **14 → 1** and measured tokens **6,845 →
2,339**. Both bills were **$0**. These are selected pricing examples, not a random
sample or proof that all 60 answers improved. Full live evaluation and independent
claim review remain outstanding. Read [NOTES.md](NOTES.md) first.

To reproduce the final pilot using its recorded baseline:

```powershell
python evaluate.py --ids c002,c028,c041 --out results/repeated_comparison --recorded-baseline results/final_pilot --max-requests 1
```

This makes one NEW free request for the romanized reply; output may differ. The
baseline's original requests/tokens/timing are retained, not counted as new traffic.

## Layout and evaluation

`pulse/leads.py` handles current-message fields; `retrieval.py` implements local
BM25 plus a small glossary. `pricing.py` parses the KB table for narrow monthly
queries and uses the general route on unfamiliar shapes. `engine.py` generates and
validates JSON, checks quotes with whitespace normalization and checks currency
amounts/explicit arithmetic. Refusals and acknowledgments use local text.

`evaluate.py` runs both engines with the same fixed free model. Its baseline adapter
preserves original prompts, temperatures, retrieval and branching while adding step
telemetry and using the shared OpenRouter transport (1,600 output-token cap,
reasoning disabled, retries disabled). Direct OpenAI/Anthropic baseline execution
remains available with the original `requirements.txt` SDKs; those SDKs are optional
for this solution.

[Evaluation rules](eval/README.md) define metrics and claim review.
`eval/label_audit.jsonl` proposes four corrections without changing original labels.
Both original and audited metrics are reported. Review packets bind judgments to
output/context hashes; missing reviews remain null, not perfect. Quote/number
validation cannot prove semantic entailment; script detection cannot establish
Nepali fluency. Read the limitations before using the engine.
