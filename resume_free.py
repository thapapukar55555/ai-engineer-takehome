"""Resume the full run within the existing OpenRouter FREE request allowance."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import urllib.error
import urllib.request

from evaluate import ROOT, append_jsonl, main as evaluate, read_jsonl, recorded_baseline
from pulse.provider import load_env

RUN = ROOT / "results" / "full"


def quota_remaining() -> int:
    key = os.environ.get("OPENROUTER_API_KEY")
    if not key:
        raise ValueError("OPENROUTER_API_KEY is missing; no request made")
    request = urllib.request.Request("https://openrouter.ai/api/v1/key", headers={"Authorization": "Bearer " + key})
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            quota = json.load(response)["data"]["free_model_daily_requests"]
        remaining = quota["remaining"]
        if not isinstance(remaining, int) or isinstance(remaining, bool) or remaining < 0:
            raise ValueError("Invalid free quota")
        return remaining
    except urllib.error.HTTPError as exc:
        raise ValueError(f"Cannot check quota: HTTP {exc.code}; no inference attempted") from None
    except (urllib.error.URLError, TimeoutError, KeyError, json.JSONDecodeError):
        raise ValueError("Cannot verify remaining free quota; no inference attempted") from None


def prepare() -> None:
    # --report-only validates an existing run without any completion request.
    if (RUN / "manifest.json").exists():
        evaluate(["--out", str(RUN), "--resume", "--report-only"])
        return
    # A fresh run starts with a baseline turn requiring a five-request reservation.
    # The cap of one therefore creates a manifest/snapshot and makes ZERO requests.
    evaluate(["--out", str(RUN), "--resume", "--max-requests", "1"])
    manifest = json.loads((RUN / "manifest.json").read_text(encoding="utf-8"))["configuration"]
    prior = ROOT / "results" / "final_pilot"
    if (prior / "baseline.jsonl").exists():
        ids = {r["id"] for r in read_jsonl(prior / "baseline.jsonl") if not r.get("error")}
        records = [r for r in read_jsonl(ROOT / "conversations.jsonl") if r["id"] in ids]
        rows, provenance = recorded_baseline(prior, records, manifest)
        for row in rows:
            append_jsonl(RUN / "baseline.jsonl", {**row, "reused_from": provenance})
        print(f"Reused {len(rows)} verified baseline records; no new provider requests.")
        evaluate(["--out", str(RUN), "--resume", "--report-only"])


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prepare", action="store_true", help="Initialize local run without checking quota or calling a model")
    args = parser.parse_args(argv)
    load_env(ROOT / ".env")
    model = os.environ.get("OPENROUTER_MODEL", "nvidia/nemotron-3.5-super-vl:free")
    if not model.endswith(":free"):
        parser.error("Only a fixed :free model is allowed")
    prepare()
    if args.prepare:
        return 0
    report = json.loads((RUN / "summary.json").read_text(encoding="utf-8"))
    if report["complete_comparison"]:
        print("All 60 paired outputs are complete. No further model requests; independent claim review remains separate.")
        return 0
    try:
        remaining = quota_remaining()
    except ValueError as exc:
        print(str(exc))
        return 1
    cap = min(45, max(0, remaining - 2))
    print(f"Free quota remaining: {remaining}; this invocation cap: {cap}; no paid fallback.")
    if cap < 5:
        print("Waiting for the next quota window. Saved outputs are unchanged.")
        return 0
    # Pacing never falls below the documented 20 free requests/minute.
    os.environ["REQUEST_INTERVAL_SECONDS"] = str(max(3.2, float(os.environ.get("REQUEST_INTERVAL_SECONDS", "3.2"))))
    return evaluate(["--out", str(RUN), "--resume", "--retry-errors", "--max-requests", str(cap)])


if __name__ == "__main__":
    raise SystemExit(main())
