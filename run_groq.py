"""One-command free 20B baseline/solution comparison, with safe resumption."""
import argparse
import json
from pathlib import Path

from estimate_cost import write_estimate
from evaluate import ROOT, main as evaluate, read_jsonl

MODEL = "openai/gpt-oss-20b"


def request_count(path):
    latest = {r["id"]: r for r in read_jsonl(path)}
    return sum(len(r.get("steps", [])) for r in latest.values())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--max-requests", type=int, default=400)
    parser.add_argument("--retry-errors", action="store_true")
    parser.add_argument("--report-only", action="store_true")
    parser.add_argument("--out", type=Path, default=ROOT / "results" / "groq_20b")
    args = parser.parse_args()
    directory = args.out.resolve()
    baseline_dir = ROOT / "results" / "groq_20b_baseline"
    available = args.max_requests
    if not args.report_only:
        expected = {r["id"] for r in read_jsonl(ROOT / "conversations.jsonl")}
        complete = {r["id"] for r in read_jsonl(baseline_dir / "baseline.jsonl") if not r.get("error")}
        if complete != expected:
            before = request_count(baseline_dir / "baseline.jsonl")
            command = ["--provider", "groq", "--model", MODEL, "--engine", "baseline", "--out", str(baseline_dir), "--resume", "--max-requests", str(available)]
            if args.retry_errors:
                command.append("--retry-errors")
            status = evaluate(command)
            if status:
                return status
            available -= request_count(baseline_dir / "baseline.jsonl") - before
            complete = {r["id"] for r in read_jsonl(baseline_dir / "baseline.jsonl") if not r.get("error")}
            if complete != expected or available < 1:
                print("Baseline progress saved; resume this command when quota is available.")
                return 2
    command = ["--provider", "groq", "--model", MODEL, "--out", str(directory), "--recorded-baseline", str(baseline_dir), "--resume", "--max-requests", str(available)]
    if args.retry_errors:
        command.append("--retry-errors")
    if args.report_only:
        command.append("--report-only")
    status = evaluate(command)
    write_estimate(directory)
    print("Billing is unreported; production_cost_estimate.json is a paid-tier estimate, not an invoice.")
    return status


if __name__ == "__main__":
    raise SystemExit(main())
