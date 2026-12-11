"""Validate saved source-review annotations and their finite calibration evidence.

This script does not judge new prose or call a model. The committed annotations
are AI-assisted estimates; reproducing a new run requires reviewing its replies.
"""
import argparse
import hashlib
import json
from pathlib import Path

from evaluate import ROOT, audit_labels, digest, read_jsonl, response_hash, write_json


def calibration():
    cases = read_jsonl(ROOT / "eval/judge_calibration.jsonl")
    annotations = read_jsonl(ROOT / "eval/codex_calibration_reviews.jsonl")
    by_id = {a["id"]: a for a in annotations}
    if len(by_id) != len(cases) or len(annotations) != len(cases):
        raise ValueError("Calibration coverage is incomplete or duplicated")
    correct = language = missed = refusal = refusal_total = 0
    for case in cases:
        row = by_id[case["id"]]
        if row["case_sha256"] != digest(case):
            raise ValueError("Stale calibration: " + case["id"])
        correct += row["grounded"] == case["expected_grounded"]
        missed += row["grounded"] and not case["expected_grounded"]
        language += row["language_match"] == case["expected_language_match"]
        if case["kb_answerable"] is False:
            refusal_total += 1
            refusal += row["refusal_correct"] == case["expected_refusal"]
    return {"cases": len(cases), "groundedness_correct": correct, "unsupported_cases_missed": missed,
            "language_correct": language, "refusal_correct": refusal, "refusal_cases": refusal_total,
            "passed": correct >= len(cases) - 1 and missed == 0 and language >= len(cases) - 1 and refusal == refusal_total,
            "threshold": "Original predeclared gate: at most one factual/language error; zero unsupported cases accepted; all refusal cases correct",
            "blind": False, "independent": False,
            "limitation": "Known synthetic fixtures, not a blind held-out sample. The implementing assistant also performed source review; scores are estimates, not independent human validation."}


def validate(directory):
    calibrated = calibration()
    if not calibrated["passed"]:
        raise ValueError("Source-review calibration failed")
    labels, _ = audit_labels(read_jsonl(ROOT / "conversations.jsonl"))
    lookup = {r["id"]: r for r in labels}
    saved = {name: {r["id"]: r for r in read_jsonl(directory / (name + ".jsonl"))}
             for name in ("baseline", "solution")}
    reviews = read_jsonl(directory / "reviews.jsonl")
    expected = {(name, identity) for name in saved for identity in lookup}
    identities = [(r["engine"], r["id"]) for r in reviews]
    if set(identities) != expected or len(identities) != len(expected):
        raise ValueError("All 120 baseline/solution outputs need exactly one review")
    claim_count = 0
    for review in reviews:
        row = saved[review["engine"]].get(review["id"])
        if not row or row.get("error") or review["output_sha256"] != response_hash(row):
            raise ValueError("Missing/failed/stale reviewed result: " + review["id"])
        if review.get("review_method") != "codex_source_audit" or not isinstance(review.get("language_match"), bool):
            raise ValueError("Review provenance or language verdict missing")
        label = lookup[review["id"]]
        for key, applicable in (("answer_complete", label["kb_answerable"] is True), ("refusal_correct", label["kb_answerable"] is False)):
            if applicable and not isinstance(review.get(key), bool):
                raise ValueError("Applicable verdict missing: " + key)
            if not applicable and review.get(key) is not None:
                raise ValueError("Verdict supplied outside its denominator: " + key)
        context = {d["doc_id"]: d["text"].splitlines() for d in row["context"]}
        for claim in review["claims"]:
            claim_count += 1
            if not isinstance(claim.get("supported"), bool) or not claim.get("claim"):
                raise ValueError("Invalid atomic claim")
            copied = []
            for reference in claim.get("evidence_refs", []):
                doc_id, line_number = reference.rsplit(":", 1)
                if doc_id not in context or not line_number.isdecimal() or not 1 <= int(line_number) <= len(context[doc_id]):
                    raise ValueError("Evidence line not in actual retrieved context")
                copied.append(f"{reference}: {context[doc_id][int(line_number) - 1]}")
            if claim["supported"] and not copied:
                raise ValueError("Supported claim has no source evidence")
            if claim.get("evidence", "") != "\n".join(copied):
                raise ValueError("Evidence was rewritten rather than copied")
    result = {"method": "AI-assisted claim-by-claim source audit by Codex; known-fixture calibration, not independent human review. Estimates only.",
              "calibration": calibrated, "reviewed_outputs": len(reviews), "reviewed_claims": claim_count,
              "reviews_sha256": hashlib.sha256((directory / "reviews.jsonl").read_bytes()).hexdigest(),
              "calibration_reviews_sha256": hashlib.sha256((ROOT / "eval/codex_calibration_reviews.jsonl").read_bytes()).hexdigest(),
              "calibration_cases_sha256": hashlib.sha256((ROOT / "eval/judge_calibration.jsonl").read_bytes()).hexdigest(),
              "checker_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
              "review_provider_requests": 0, "review_tokens": None, "review_cost_usd": None,
              "overhead_note": "Source judgments were produced in the interactive Codex session. No additional provider judge calls; chat usage/cost was not measured.",
              "limitations": ["Known, non-blind synthetic calibration can overestimate reliability.",
                              "Reviewer and implementer are the same AI assistant; not independent validation.",
                              "Finite Nepali/romanized judgments need a fluent human for independent confirmation.",
                              "Evidence references establish source identity, not automatic semantic entailment."]}
    write_json(directory / "review_validation.json", result)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, default=ROOT / "results/groq_20b")
    args = parser.parse_args()
    result = validate(args.run.resolve())
    print(f"Validated {result['reviewed_outputs']} saved source reviews; calibration {result['calibration']}. Scores remain AI-assisted estimates.")
