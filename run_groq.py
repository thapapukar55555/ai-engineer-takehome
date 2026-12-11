"""One-command Groq evaluation/resume plus explicitly labelled cost estimates."""
import argparse
import json
from pathlib import Path

from estimate_cost import write_estimate
from evaluate import ROOT, main as evaluate


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--max-requests", type=int, default=400)
    parser.add_argument("--retry-errors", action="store_true")
    parser.add_argument("--report-only", action="store_true")
    parser.add_argument("--out", type=Path, default=ROOT / "results" / "groq_language", help="Use a fresh directory after source changes")
    parser.add_argument("--judge", action="store_true", help="Calibrate a model judge before importing its estimated quality scores")
    args = parser.parse_args()
    directory = args.out.resolve()
    command = ["--provider", "groq", "--out", str(directory), "--recorded-baseline", str(ROOT / "results" / "groq_full"),
               "--resume", "--max-requests", str(args.max_requests)]
    if args.retry_errors:
        command.append("--retry-errors")
    if args.report_only:
        command.append("--report-only")
    status = evaluate(command)
    write_estimate(directory)
    if args.judge:
        if json.loads((directory / "summary.json").read_text(encoding="utf-8"))["complete_comparison"]:
            from judge_outputs import main as judge
            judge_status = judge(["--run", str(directory)])
            evaluate(["--provider", "groq", "--out", str(directory), "--recorded-baseline", str(ROOT / "results" / "groq_full"), "--resume", "--report-only"])
            if judge_status:
                status = judge_status
        else:
            print("Generation is incomplete; calibrated judging is deferred.")
    print("Provider billing is unreported. production_cost_estimate.json uses published token prices, not the actual bill.")
    return status


if __name__ == "__main__":
    raise SystemExit(main())
