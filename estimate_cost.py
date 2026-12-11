"""A labelled paid-tier counterfactual, never a claim about the actual free bill."""
from __future__ import annotations

import argparse
from collections import defaultdict
import json
from pathlib import Path

from evaluate import ROOT, read_jsonl, write_json


def estimate(rows: list[dict], pricing: dict) -> dict:
    groups = defaultdict(list)
    for row in rows:
        for step in row.get("steps", []):
            if step.get("model") != pricing["model"] or step.get("provider") != pricing["provider"] or step.get("simulated"):
                raise ValueError("Estimate only supports measured steps for the specified provider/model")
            groups[step["step"]].append(step)

    def total(steps):
        known = [s for s in steps if s.get("input_tokens") is not None and s.get("output_tokens") is not None]
        input_tokens = sum(s["input_tokens"] for s in known)
        output_tokens = sum(s["output_tokens"] for s in known)
        low = (input_tokens * pricing["cached_input_usd_per_million"] + output_tokens * pricing["output_usd_per_million"]) / 1_000_000
        high = (input_tokens * pricing["input_usd_per_million"] + output_tokens * pricing["output_usd_per_million"]) / 1_000_000
        complete = len(known) == len(steps)
        return {"requests": len(steps), "unknown_usage_requests": len(steps) - len(known),
                "known_input_tokens": input_tokens, "known_output_tokens": output_tokens,
                "known_subtotal_usd_all_input_cached": low,
                "known_subtotal_usd_no_input_cached": high,
                "total_usd_all_input_cached": low if complete else None,
                "total_usd_no_input_cached": high if complete else None,
                "no_cache_usd_per_message": high / len(rows) if complete and rows else None}

    steps = [s for group in groups.values() for s in group]
    return {"messages": len(rows), "total": total(steps),
            "by_step": {name: total(group) for name, group in sorted(groups.items())}}


def write_estimate(directory: Path) -> dict:
    model = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))["configuration"]["model"]
    card = "pricing_20b.json" if model == "openai/gpt-oss-20b" else "pricing.json"
    pricing = json.loads((ROOT / "eval" / card).read_text(encoding="utf-8"))
    result = {"kind": "hypothetical_paid_tier_estimate_not_actual_bill", "pricing": pricing, "engines": {}}
    for name in ("baseline", "solution"):
        rows = list({r["id"]: r for r in read_jsonl(directory / (name + ".jsonl"))}.values())
        result["engines"][name] = estimate(rows, pricing)
    write_json(directory / "production_cost_estimate.json", result)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    write_estimate(args.directory)
    print(f"Wrote {args.directory / 'production_cost_estimate.json'} (estimate, not actual billing).")
