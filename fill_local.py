"""Finish pending deterministic rows even while provider quota is exhausted.

Never substitutes a mock reply. A client that raises before any HTTP request
proves that each saved result came entirely from the frozen local engine.
"""
import argparse
import hashlib
import time
from pathlib import Path

from evaluate import ROOT, append_jsonl, build_report, read_jsonl
from pulse.engine import Engine


class NeedsProvider(Exception):
    pass


class NoRequests:
    def complete(self, *args, **kwargs):
        raise NeedsProvider()


def fill(directory):
    import json
    configuration = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))["configuration"]
    if configuration["mode"] != "live":
        raise ValueError("Only a real evaluation can receive measured local rows")
    for name, expected in configuration["files"].items():
        if hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != expected:
            raise ValueError("Frozen source/data changed: " + name)
    latest = {r["id"]: r for r in read_jsonl(directory / "solution.jsonl")}
    records = [r for r in read_jsonl(ROOT / "conversations.jsonl") if r["id"] in configuration["ids"]]
    engine = Engine(ROOT, NoRequests())
    completed = 0
    for record in records:
        previous = latest.get(record["id"])
        if previous and not previous.get("error"):
            continue
        started = time.perf_counter()
        try:
            result = engine.handle(record["message"], record.get("history", []))
        except NeedsProvider:
            continue
        if not result.get("route"):
            raise ValueError("Local completion did not identify a deterministic route")
        result.update({"id": record["id"], "engine": "solution", "mode": "live",
                       "steps": previous.get("steps", []) if previous else [],
                       "latency_s": round(time.perf_counter() - started, 6) + (previous.get("latency_s", 0) if previous else 0),
                       "execution": "frozen engine with a no-HTTP guard"})
        append_jsonl(directory / "solution.jsonl", result)
        append_jsonl(directory / "local_completion_provenance.jsonl", {
            "id": record["id"], "route": result["route"], "provider_requests": 0,
            "runner_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            "verified_files": configuration["files"]})
        completed += 1
    build_report(directory, records, False)
    return completed


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, default=ROOT / "results/groq_20b")
    args = parser.parse_args()
    print(f"Completed {fill(args.run.resolve())} real local rows; no provider requests.")
