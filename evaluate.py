"""Compare the unchanged baseline and the replacement through one harness.

python evaluate.py --mock
python evaluate.py --ids c002,c009,c028,c041,c060 --out results/pilot
python evaluate.py --out results/full --max-requests 45 --resume
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
import math
import os
from pathlib import Path
import re
import statistics
import sys
import time
from datetime import datetime, timezone

import baseline
from pulse.engine import Engine
from pulse.leads import ascii_digits
from pulse.provider import Client, ProviderError, load_env

ROOT = Path(__file__).resolve().parent


def digest(value) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()


def read_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    # A damaged/incomplete line should fail loudly, never silently drop a sample.
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def append_jsonl(path: Path, row: dict) -> None:
    with path.open("a", encoding="utf-8", newline="\n") as stream:
        stream.write(json.dumps(row, ensure_ascii=False, allow_nan=False) + "\n")
        stream.flush()


def write_json(path: Path, value) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")


class BaselineAdapter:
    """Preserve original prompts, temperatures, retrieval and branching; add telemetry."""
    def __init__(self, client: Client):
        self.client = client

    def complete(self, prompt: str, usage: baseline.Usage, temperature: float = 0.7) -> str:
        prefixes = ((baseline.EXTRACT_PROMPT.split("%s")[0], "extraction"),
                    (baseline.LANGUAGE_PROMPT.split("%s")[0], "language"),
                    (baseline.REPLY_PROMPT.split("%s")[0], "generation"),
                    ("Rewrite the reply", "shorten"), ("Translate the reply", "translate"))
        step = next((name for prefix, name in prefixes if prompt.startswith(prefix)), "unknown")
        reply = self.client.complete([{"role": "user", "content": prompt}], step, temperature)
        record = self.client.steps[-1]
        usage.add((record.input_tokens or 0) + (record.output_tokens or 0))
        return reply


def baseline_result(client: Client, kb, message: str, history: list[dict]) -> dict:
    conversation = baseline.Conversation(history=list(history))
    result = baseline.handle_message(BaselineAdapter(client), kb, conversation, message)
    # Reproduce exactly the chunks used by the baseline, for later evidence review.
    context = baseline.retrieve(message, kb)
    result["context"] = [{"doc_id": c.split("\n", 1)[0].strip("[]"), "text": c.split("\n", 1)[1]} for c in context]
    result["retrieved"] = [c["doc_id"].split("#")[0] for c in result["context"]]
    return result


def canonical(field: str, value):
    if value is None or value == "":
        return None
    if not isinstance(value, str):
        return "<invalid-type>"
    if field == "phone":
        # Format normalization only, not validation: never repair a wrong extraction.
        number = re.sub(r"\D", "", ascii_digits(value))
        return number[3:] if len(number) in (12, 13) and number.startswith("977") else number
    return " ".join(value.casefold().split())


def field_scores(rows: list[dict], labels: dict[str, dict]) -> dict:
    scores = {}
    for field in ("name", "phone", "preferred_branch"):
        tp = fp = fn = 0
        for row in rows:
            expected = canonical(field, labels[row["id"]]["expected_lead_fields"].get(field))
            actual = canonical(field, row.get("lead_fields", {}).get(field))
            tp += expected is not None and actual == expected
            fp += actual is not None and actual != expected
            fn += expected is not None and actual != expected
        scores[field] = {"tp": tp, "fp": fp, "fn": fn,
                         "precision": tp / (tp + fp) if tp + fp else None,
                         "recall": tp / (tp + fn) if tp + fn else None}
    return scores


def script_match(reply: str, expected: str) -> bool:
    if expected == "either":
        return bool(reply.strip())
    # Strip emails/URLs before checking letter scripts. Digits are not language evidence.
    text = re.sub(r"\S+@\S+|https?://\S+", "", reply)
    deva = sum("\u0900" <= c <= "\u097f" and c.isalpha() for c in text)
    latin = sum(c.isascii() and c.isalpha() for c in text)
    return deva > 0 and deva >= latin if expected == "devanagari" else latin > 0 and deva == 0


def response_hash(row: dict) -> str:
    # Bind reviews to exact reply AND retrieved evidence, not just conversation ID.
    return digest({k: row.get(k) for k in ("id", "reply", "context", "lead_fields")})


def latency_summary(values: list[float]) -> dict:
    ordered = sorted(values)
    return {"mean": statistics.mean(ordered) if ordered else None,
            "p95": ordered[max(0, math.ceil(0.95 * len(ordered)) - 1)] if ordered else None}


def audit_labels(records: list[dict]) -> tuple[list[dict], list[dict]]:
    corrected = json.loads(json.dumps(records, ensure_ascii=False))
    corrections = read_jsonl(ROOT / "eval" / "label_audit.jsonl")
    applicable = []
    by_id = {r["id"]: r for r in corrected}
    for correction in corrections:
        if correction["id"] not in by_id:
            continue
        original = next(r for r in records if r["id"] == correction["id"])
        if digest(original) != correction["original_sha256"]:
            raise ValueError("Label audit is stale for " + correction["id"])
        for key, value in correction["updates"].items():
            by_id[correction["id"]][key] = value
        applicable.append(correction)
    return corrected, applicable


def summarize(rows: list[dict], labels: list[dict], reviews: list[dict], mock: bool) -> dict:
    lookup = {r["id"]: r for r in labels}
    reviewed = {r["id"]: r for r in reviews if r.get("output_sha256") == response_hash(next((x for x in rows if x["id"] == r["id"]), {}))}
    steps = [s for r in rows for s in r.get("steps", [])]
    costs = [s.get("cost_usd") for s in steps]
    inputs = [s.get("input_tokens") for s in steps]
    outputs = [s.get("output_tokens") for s in steps]
    by_step = {}
    for name in sorted({s["step"] for s in steps}):
        group = [s for s in steps if s["step"] == name]
        by_step[name] = {"requests": len(group), "errors": sum(bool(s.get("error")) for s in group),
                         "known_input_tokens": sum(s.get("input_tokens") or 0 for s in group),
                         "known_output_tokens": sum(s.get("output_tokens") or 0 for s in group),
                         "known_cost_usd": sum(s.get("cost_usd") or 0 for s in group),
                         "latency_s": latency_summary([s["latency_s"] for s in group])}
    answerable = [r for r in rows if lookup[r["id"]]["kb_answerable"] is True]
    target = [r for r in answerable if lookup[r["id"]].get("kb_doc_ids")]
    unanswerable = [r for r in rows if lookup[r["id"]]["kb_answerable"] is False]
    audited_gaps = [reviewed[r["id"]] for r in unanswerable if r["id"] in reviewed]
    audited = list(reviewed.values())
    claims = [c for a in audited for c in a.get("claims", [])]
    n = len(rows)
    return {
        "messages": n, "errors": sum(bool(r.get("error")) for r in rows),
        "lead_fields": field_scores(rows, lookup),
        "provider_requests": len(steps), "requests_per_message": len(steps) / n if n else None,
        "within_call_budget": len(steps) / n <= 2 if n else None,
        "tokens": {"input": sum(inputs) if all(v is not None for v in inputs) else None,
                   "output": sum(outputs) if all(v is not None for v in outputs) else None,
                   "known_total": sum(v or 0 for v in inputs + outputs),
                   "known_per_message": sum(v or 0 for v in inputs + outputs) / n if n else None,
                   "requests_missing_usage": sum(s.get("input_tokens") is None or s.get("output_tokens") is None for s in steps),
                   "simulated": mock},
        "cost_usd": {"total": sum(costs) if all(v is not None for v in costs) else None,
                     "per_message": sum(costs) / n if n and all(v is not None for v in costs) else None,
                     "known_subtotal": sum(v or 0 for v in costs),
                     "requests_missing_cost": sum(v is None for v in costs), "simulated": mock},
        "latency_s": {**latency_summary([r["latency_s"] for r in rows]), "simulated": mock,
                      "includes_rate_limit_pacing": True, "p95_method": "nearest rank"},
        "by_step": by_step,
        "retrieval_any_supporting_doc_hit": {"passed": sum(bool(set(r.get("retrieved", [])) & set(lookup[r["id"]]["kb_doc_ids"])) for r in target),
                                              "total": len(target), "note": "Document overlap, not answer correctness or context completeness."},
        "script_match": {"rate": None if mock or not n else sum(script_match(r.get("reply", ""), lookup[r["id"]]["expected_reply_script"]) for r in rows) / n,
                         "note": "Script heuristic only; does not establish fluent Nepali or romanized Nepali."},
        "groundedness": {"claim_support_rate": sum(c["supported"] for c in claims) / len(claims) if claims and not mock else None,
                         "all_claims_supported_rate": sum(all(c["supported"] for c in a["claims"]) for a in audited if a["claims"]) / sum(bool(a["claims"]) for a in audited) if any(a["claims"] for a in audited) and not mock else None,
                         "reviewed_outputs": len(audited), "total_outputs": n,
                         "method": "Claim-by-claim review against the exact retrieved context; absent reviews remain unscored."},
        "correct_refusal": {"rate_on_reviewed": sum(a["refusal_correct"] is True for a in audited_gaps) / len(audited_gaps) if audited_gaps and not mock else None,
                            "reviewed": len(audited_gaps), "total_unanswerable": len(unanswerable)},
        "answer_completeness": {"rate_on_reviewed": sum(a["answer_complete"] is True for a in audited if lookup[a["id"]]["kb_answerable"] is True) / sum(lookup[a["id"]]["kb_answerable"] is True for a in audited) if any(lookup[a["id"]]["kb_answerable"] is True for a in audited) and not mock else None},
        "reviewed_language_match": {"rate": sum(a.get("language_match") is True for a in audited) / len(audited) if audited and not mock else None,
                                    "reviewed": len(audited), "note": "Review-based language fit, distinct from the script-only heuristic."},
        "review_provenance": sorted({a.get("reviewer", "unspecified") for a in audited}),
    }


def build_report(directory: Path, records: list[dict], mock: bool) -> dict:
    corrected, changes = audit_labels(records)
    all_reviews = read_jsonl(directory / "reviews.jsonl")
    validation_path = directory / "review_validation.json"
    validation = json.loads(validation_path.read_text(encoding="utf-8")) if validation_path.exists() else None
    if any(r.get("review_method") == "codex_source_audit" for r in all_reviews):
        if not validation or not validation.get("calibration", {}).get("passed") or validation.get("reviews_sha256") != hashlib.sha256((directory / "reviews.jsonl").read_bytes()).hexdigest():
            raise ValueError("AI-assisted reviews need matching calibration/validation evidence; run review_checks.py")
    saved = {name: {r["id"]: r for r in read_jsonl(directory / (name + ".jsonl"))} for name in ("baseline", "solution")}
    paired = [r["id"] for r in records if all(r["id"] in saved[name] and not saved[name][r["id"]].get("error") for name in saved)]
    report = {"mode": "mock" if mock else "live", "requested_messages": len(records),
              "successful_paired_ids": paired, "complete_comparison": len(paired) == len(records),
              "label_corrections": changes, "indexing": {"provider_requests": 0, "cost_usd": 0,
                "refresh": "Rebuild local BM25 in memory when KB/glossary changes; included in startup metadata."},
              "quality_review_validation": validation, "engines": {}}
    for name in ("baseline", "solution"):
        # Last row wins when explicitly retrying an error; cumulative attempts are in steps.
        latest = {r["id"]: r for r in read_jsonl(directory / (name + ".jsonl"))}
        rows = [latest[r["id"]] for r in records if r["id"] in latest]
        reviews = [r for r in all_reviews if r.get("engine") == name]
        slices = {}
        for lang in ("en", "ne_deva", "ne_latin", "mixed"):
            subset = [r for r in rows if next(x for x in records if x["id"] == r["id"])["lang_mode"] == lang]
            slices[lang] = {"messages": len(subset), "lead_fields": field_scores(subset, {r["id"]: r for r in corrected})}
        report["engines"][name] = {"original_labels": summarize(rows, records, reviews, mock),
                                    "audited_labels": summarize(rows, corrected, reviews, mock), "language_slices": slices}
    write_json(directory / "summary.json", report)
    lines = ["# Evaluation report", "", f"Mode: **{report['mode']}**. Requested: {len(records)} messages.", "",
             f"Successful paired messages: **{len(paired)}/{len(records)}**. Full dataset size: 60; a pilot is not a full evaluation.", "",
             "Mock runs measure local extraction/retrieval only. Model quality and simulated usage are not production results.", "",
             "| Engine | Outputs | Errors | Calls/message | Tokens (known) | Cost USD | Mean / p95 seconds |", "|---|---:|---:|---:|---:|---:|---|"]
    for name, engine in report["engines"].items():
        s = engine["audited_labels"]
        lines.append(f"| {name} | {s['messages']} | {s['errors']} | {s['requests_per_message']} | {s['tokens']['known_total']} | {s['cost_usd']['total']} | {s['latency_s']['mean']} / {s['latency_s']['p95']} |")
    lines += ["", "Full per-field metrics, language slices, original/audited labels, review coverage and step attribution are in `summary.json`.", "",
              "Missing reviews are unscored. Citation validity is not semantic groundedness. A refusal can be grounded while failing to answer an answerable question.", "",
              "Free models can have equal $0 bills: fewer calls/tokens are efficiency savings, not measured dollar savings."]
    lines += ["", "## Answer quality", "", "Review scores are estimates with the provenance below, not guarantees. Missing reviews remain unscored.", "",
              "| Engine | Reviewed | All claims supported | Claim support | Correct refusal | Complete answer | Language fit | Script heuristic |",
              "|---|---:|---:|---:|---:|---:|---:|---:|"]
    for name, engine in report["engines"].items():
        m = engine["audited_labels"]
        lines.append(f"| {name} | {m['groundedness']['reviewed_outputs']}/{m['messages']} | {m['groundedness']['all_claims_supported_rate']} | {m['groundedness']['claim_support_rate']} | {m['correct_refusal']['rate_on_reviewed']} | {m['answer_completeness']['rate_on_reviewed']} | {m['reviewed_language_match']['rate']} | {m['script_match']['rate']} |")
    lines += ["", "## Lead capture (audited labels)", "", "| Engine | Field | Precision | Recall |", "|---|---|---:|---:|"]
    for name, engine in report["engines"].items():
        for field, score in engine["audited_labels"]["lead_fields"].items():
            lines.append(f"| {name} | {field} | {score['precision']} | {score['recall']} |")
    if validation:
        lines += ["", "Review method: " + validation.get("method", "See review_validation.json"),
                  "", "Calibration, exact evidence references and limitations are recorded in `review_validation.json` and `reviews.jsonl`."]
    (directory / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    # Self-contained review packet. It is separate from anything passed to the engine.
    packet = []
    for name in ("baseline", "solution"):
        latest = {r["id"]: r for r in read_jsonl(directory / (name + ".jsonl"))}
        for label in corrected:
            if label["id"] in latest:
                row = latest[label["id"]]
                packet.append({"id": row["id"], "engine": name, "output_sha256": response_hash(row),
                               "message": label["message"], "reply": row.get("reply"), "context": row.get("context", []),
                               "kb_answerable": label["kb_answerable"], "reference_answer": label.get("reference_answer"),
                               "expected_reply_script": label["expected_reply_script"],
                               "reviewer": None, "claims": [], "answer_complete": None,
                               "refusal_correct": None, "language_match": None})
    (directory / "review_packet.jsonl").write_text("".join(json.dumps(p, ensure_ascii=False) + "\n" for p in packet), encoding="utf-8")
    return report


def recorded_baseline(directory: Path, records: list[dict], manifest: dict) -> tuple[list[dict], dict]:
    """Reuse measured outputs, not simulated calls; verify data and baseline code."""
    prior = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))["configuration"]
    if prior["mode"] != manifest["mode"] or prior["model"] != manifest["model"] or prior.get("provider", "openrouter") != manifest.get("provider", "openrouter"):
        raise ValueError("Recorded baseline mode/model does not match")
    for key, value in manifest["files"].items():
        if key in {"baseline.py", "pulse/provider.py", "conversations.jsonl", "business_profile.json"} or key.startswith("kb/"):
            if prior["files"].get(key) != value:
                raise ValueError("Recorded baseline source/data changed: " + key)
    def adapter_tree(text):
        return [ast.dump(n, include_attributes=False) for n in ast.parse(text).body
                if isinstance(n, (ast.ClassDef, ast.FunctionDef)) and n.name in {"BaselineAdapter", "baseline_result"}]
    historical_source = (directory / "source" / "evaluate.py").read_text(encoding="utf-8")
    if adapter_tree(historical_source) != adapter_tree((ROOT / "evaluate.py").read_text(encoding="utf-8")):
        raise ValueError("Recorded baseline adapter changed")
    rows = {r["id"]: r for r in read_jsonl(directory / "baseline.jsonl")}
    if any(r["id"] not in rows or rows[r["id"]].get("error") for r in records):
        raise ValueError("Recorded baseline lacks a successful output for a requested ID")
    provenance = {"manifest_sha256": hashlib.sha256((directory / "manifest.json").read_bytes()).hexdigest(),
                  "outputs_sha256": hashlib.sha256((directory / "baseline.jsonl").read_bytes()).hexdigest(),
                  "directory": str(directory.relative_to(ROOT)) if directory.is_relative_to(ROOT) else directory.name}
    return [rows[r["id"]] for r in records], provenance


def compatible_baseline_resume(directory: Path, prior: dict, current: dict) -> bool:
    """Solution-only edits cannot change a baseline-only run's behavior.

    Keep data, transport, model and baseline logic exact. Harness revisions may
    only be reused when the adapter AST is identical; record that provenance.
    """
    if prior.get("engine") != "baseline" or current.get("engine") != "baseline":
        return False
    if {k: v for k, v in prior.items() if k != "files"} != {k: v for k, v in current.items() if k != "files"}:
        return False
    def relevant(files):
        return {k: v for k, v in files.items() if k in {"baseline.py", "pulse/provider.py", "conversations.jsonl", "business_profile.json"} or k.startswith("kb/")}
    if relevant(prior["files"]) != relevant(current["files"]):
        return False
    def adapter(source):
        return [ast.dump(n, include_attributes=False) for n in ast.parse(source).body
                if isinstance(n, (ast.ClassDef, ast.FunctionDef)) and n.name in {"BaselineAdapter", "baseline_result"}]
    return adapter((directory / "source/evaluate.py").read_text(encoding="utf-8")) == adapter(Path(__file__).read_text(encoding="utf-8"))


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mock", action="store_true")
    parser.add_argument("--provider", choices=("openrouter", "groq"), default="openrouter")
    parser.add_argument("--model", help="Fixed model override; provider free-model restrictions still apply")
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--ids", help="Explicit comma-separated pilot IDs, never silently sampled")
    parser.add_argument("--out", type=Path)
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--retry-errors", action="store_true")
    parser.add_argument("--max-requests", type=int, default=45, help="Per invocation cap, not an account quota reset")
    parser.add_argument("--report-only", action="store_true")
    parser.add_argument("--engine", choices=("both", "baseline", "solution"), default="both")
    parser.add_argument("--recorded-baseline", type=Path, help="Reuse a measured baseline with identical data/model/provider/adapter")
    args = parser.parse_args(argv)
    load_env(ROOT / ".env")
    records = read_jsonl(ROOT / "conversations.jsonl")
    if args.ids:
        ids = args.ids.split(",")
        if len(ids) != len(set(ids)) or set(ids) - {r["id"] for r in records}:
            parser.error("--ids contains a duplicate or unknown conversation ID")
        records = [r for r in records if r["id"] in ids]
    if args.limit < 0 or args.max_requests < 1:
        parser.error("--limit must be nonnegative and --max-requests positive")
    if args.limit:
        records = records[:args.limit]
    directory = (args.out or ROOT / "results" / ("mock" if args.mock else "groq_full" if args.provider == "groq" else "full")).resolve()
    directory.mkdir(parents=True, exist_ok=True)
    source_paths = [ROOT / "baseline.py", ROOT / "evaluate.py", *sorted((ROOT / "pulse").glob("*.py"))]
    data_paths = [ROOT / "conversations.jsonl", ROOT / "business_profile.json", *sorted((ROOT / "kb").glob("*.md"))]
    manifest = {"mode": "mock" if args.mock else "live", "ids": [r["id"] for r in records], "engine": args.engine,
                "provider": args.provider,
                "model": "mock" if args.mock else args.model or (os.environ.get("GROQ_MODEL", "openai/gpt-oss-120b") if args.provider == "groq" else os.environ.get("OPENROUTER_MODEL", "nvidia/nemotron-3.5-super-vl:free")),
                "files": {str(p.relative_to(ROOT)).replace("\\", "/"): hashlib.sha256(p.read_bytes()).hexdigest() for p in source_paths + data_paths}}
    reused = []
    if args.recorded_baseline:
        if args.engine != "both":
            parser.error("--recorded-baseline requires --engine both")
        try:
            reused, provenance = recorded_baseline(args.recorded_baseline.resolve(), records, manifest)
        except (OSError, ValueError, KeyError) as exc:
            parser.error(str(exc))
        manifest["recorded_baseline"] = provenance
    existing_path = directory / "manifest.json"
    if existing_path.exists():
        existing = json.loads(existing_path.read_text(encoding="utf-8"))
        if existing["configuration"] != manifest:
            if compatible_baseline_resume(directory, existing["configuration"], manifest):
                append_jsonl(directory / "baseline_resume_provenance.jsonl", {
                    "at_utc": datetime.now(timezone.utc).isoformat(), "current_files": manifest["files"],
                    "reason": "baseline-only resume; identical baseline/data/transport/model and adapter AST; solution files are unused"})
                manifest = existing["configuration"]
            else:
                parser.error("Run configuration/source/data changed. Use a new --out directory; do not mix runs.")
        if not args.resume and not args.report_only:
            parser.error("Run exists. Use --resume, --report-only, or a new --out directory.")
    elif args.report_only:
        parser.error("No existing run to report")
    else:
        write_json(existing_path, {"created_at_utc": datetime.now(timezone.utc).isoformat(), "configuration": manifest})
        # Keep the actual source bytes, not only hashes, for historical comparisons.
        for source in source_paths:
            snapshot = directory / "source" / source.relative_to(ROOT)
            snapshot.parent.mkdir(parents=True, exist_ok=True)
            snapshot.write_bytes(source.read_bytes())
        for row in reused:
            append_jsonl(directory / "baseline.jsonl", {**row, "reused_from": manifest["recorded_baseline"]})
    if args.report_only:
        build_report(directory, records, args.mock)
        print(f"Updated {directory / 'summary.json'}")
        return 0
    try:
        client = Client(mock=args.mock, provider=args.provider, model=args.model)
    except ValueError as exc:
        parser.error(str(exc))
    startup = time.perf_counter()
    engine, kb = Engine(ROOT, client), baseline.load_kb()
    if not (directory / "startup.json").exists():
        write_json(directory / "startup.json", {"load_and_index_s": time.perf_counter() - startup, "indexing_provider_calls": 0})
    stopped = False
    try:
        # Paired order makes a quota-limited pilot comparable on exactly the same inputs.
        for record in records:
            for name in (("baseline", "solution") if args.engine == "both" else (args.engine,)):
                path = directory / (name + ".jsonl")
                previous = {r["id"]: r for r in read_jsonl(path)}.get(record["id"])
                if previous and (not previous.get("error") or not args.retry_errors):
                    continue
                # Reserve the baseline's maximum five requests before starting it.
                reserve = 5 if name == "baseline" else 1
                if not args.mock and len(client.steps) + reserve > args.max_requests:
                    print("Stopped at the request cap. Resume this same run after quota is available.")
                    stopped = True
                    break
                before = len(client.steps)
                started = time.perf_counter()
                try:
                    if name == "baseline":
                        result = baseline_result(client, kb, record["message"], record.get("history", []))
                    else:
                        result = engine.handle(record["message"], record.get("history", []))
                except ProviderError as exc:
                    result = {"error": str(exc), "reply": "", "lead_fields": {}, "context": [], "retrieved": []}
                    stopped = True
                except KeyboardInterrupt:
                    result = {"error": "Interrupted during turn; request usage may be unknown", "reply": "", "lead_fields": {}, "context": [], "retrieved": []}
                    stopped = True
                result["latency_s"] = round(time.perf_counter() - started, 6) + (previous.get("latency_s", 0) if previous else 0)
                result.update({"id": record["id"], "engine": name, "mode": manifest["mode"],
                               "steps": (previous.get("steps", []) if previous else []) + client.records(before)})
                append_jsonl(path, result)
                print(f"{name:8} {record['id']} calls={len(result['steps'])} error={bool(result.get('error'))}", flush=True)
                if stopped:
                    break
            if stopped:
                break
    except KeyboardInterrupt:
        # A partially processed turn is not silently considered complete.
        print("Interrupted. Only completed records are saved; unfinished turn must be rerun.")
        stopped = True
    finally:
        report = build_report(directory, records, args.mock)
        print(f"Wrote {directory / 'report.md'}")
    return 2 if stopped else 0


if __name__ == "__main__":
    sys.exit(main())
