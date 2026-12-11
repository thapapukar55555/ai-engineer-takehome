"""Complete this saved free evaluation, waiting for explicit provider retry hints.

Runs in the current task, never purchases credits or changes model. Ctrl+C stops.
Quota idle time is logged separately from the harness's active-message latency.
"""
import json
import sys
import time
from datetime import datetime, timezone

from evaluate import ROOT, append_jsonl, read_jsonl, write_json
from fill_local import fill
from pulse.provider import Client, ProviderError
from webui import provider_failure
import run_groq


def main():
    directory = ROOT / "results/groq_20b"
    log = directory / "continuation.jsonl"
    original = Client.complete
    last_error = {}
    def observed(client, *args, **kwargs):
        try:
            return original(client, *args, **kwargs)
        except ProviderError as exc:
            last_error.clear()
            last_error.update(provider_failure(exc, client))
            append_jsonl(directory / "provider_diagnostics.jsonl", {"at_utc": datetime.now(timezone.utc).isoformat(), **last_error})
            raise
    Client.complete = observed
    try:
        while True:
            last_error.clear()
            fill(directory)
            summary = json.loads((directory / "summary.json").read_text(encoding="utf-8"))
            done = len(summary["successful_paired_ids"])
            print(f"Saved comparison progress: {done}/60", flush=True)
            if summary["complete_comparison"]:
                write_json(directory / "continuation_complete.json", {"at_utc": datetime.now(timezone.utc).isoformat(), "note": "Quota idle intervals are in continuation.jsonl and excluded from active-message latency."})
                return 0
            sys.argv = ["run_groq.py", "--retry-errors"]
            status = run_groq.main()
            if status == 0:
                continue
            latest = {r["id"]: r for r in read_jsonl(directory / "solution.jsonl")}
            if any("Interrupted" in str(r.get("error", "")) for r in latest.values()):
                return 2
            if last_error.get("code") not in {"provider_rate_limit", "provider_unavailable"}:
                print("Stopped: this error needs investigation, not a timed retry.", flush=True)
                return status
            wait = max(60, (last_error.get("retry_after_s") or 60) + 15)
            append_jsonl(log, {"at_utc": datetime.now(timezone.utc).isoformat(), "wait_seconds": wait, "reason": last_error["code"]})
            print(f"Saved progress; waiting {wait}s for free quota/connection recovery.", flush=True)
            until = time.monotonic() + wait
            while time.monotonic() < until:
                time.sleep(min(30, until - time.monotonic()))
    except KeyboardInterrupt:
        print("Stopped. Progress remains saved.", flush=True)
        return 2
    finally:
        Client.complete = original


if __name__ == "__main__":
    raise SystemExit(main())
