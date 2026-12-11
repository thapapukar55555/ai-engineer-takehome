"""Resolve manually authored AI source-audit annotations to exact evidence lines.

Judgments live in eval/source_audit_20b.json; this tool never infers support from
a citation match, never calls a provider, and never feeds labels to the engine.
"""
import argparse
import json
from pathlib import Path

from evaluate import ROOT, audit_labels, read_jsonl, response_hash
from pulse.engine import compact

DATA = ROOT / "eval/source_audit_20b.json"


def s(claim, prefix, *anchors):
    return {"claim": claim, "supported": True, "anchors": [[prefix, text] for text in anchors]}


def u(claim, reason):
    return {"claim": claim, "supported": False, "anchors": [], "reason": reason}


def r(claims, complete=None, refusal=None, language=True, note=""):
    return {"claims": claims, "answer_complete": complete, "refusal_correct": refusal,
            "language_match": language, "note": note}


def put(engine, annotations):
    data = json.loads(DATA.read_text(encoding="utf-8")) if DATA.exists() else {"method": "Manually authored AI-assisted source judgments, not independent human labels", "baseline": {}, "solution": {}}
    data[engine].update(annotations)
    DATA.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")


def evidence(context, prefix, anchor):
    wanted = compact(anchor).casefold()
    for doc in context:
        if not doc["doc_id"].startswith(prefix):
            continue
        lines = doc["text"].splitlines()
        normalized = [compact(line) for line in lines]
        joined = " ".join(normalized).casefold()
        start = joined.find(wanted)
        if start < 0:
            continue
        end, position, refs = start + len(wanted), 0, []
        for number, line in enumerate(normalized, 1):
            if line and position < end and position + len(line) > start:
                refs.append((f"{doc['doc_id']}:{number}", f"{doc['doc_id']}:{number}: {lines[number - 1]}"))
            position += len(line) + 1
        return refs
    raise ValueError(f"Evidence anchor absent from actual context: {prefix}: {anchor}")


def build(directory, write=False):
    data = json.loads(DATA.read_text(encoding="utf-8"))
    labels, _ = audit_labels(read_jsonl(ROOT / "conversations.jsonl"))
    labels = {row["id"]: row for row in labels}
    reviews = []
    for engine in ("baseline", "solution"):
        saved = {row["id"]: row for row in read_jsonl(directory / (engine + ".jsonl"))}
        for identity, annotation in sorted(data[engine].items()):
            row = saved.get(identity)
            if not row or row.get("error"):
                raise ValueError("Annotation lacks successful output: " + engine + " " + identity)
            claims = []
            for item in annotation["claims"]:
                found = {}
                for prefix, anchor in item["anchors"]:
                    for ref, quote in evidence(row["context"], prefix, anchor):
                        found[ref] = quote
                if item["supported"] and not found:
                    raise ValueError("Supported claim has no source: " + identity)
                claims.append({"claim": item["claim"], "supported": item["supported"],
                               "evidence_refs": list(found), "evidence": "\n".join(found.values()),
                               "reason": item.get("reason", "Checked against the exact retrieved passage and its conditions.")})
            reviews.append({"id": identity, "engine": engine, "output_sha256": response_hash(row),
                            "review_method": "codex_source_audit", "reviewer": "Codex AI-assisted source audit; known-fixture calibration; not independent human review",
                            "claims": claims, "answer_complete": annotation["answer_complete"],
                            "refusal_correct": annotation["refusal_correct"], "language_match": annotation["language_match"],
                            "note": annotation["note"]})
    if write:
        if len(reviews) != 120:
            raise ValueError("Do not publish a partially reviewed comparison")
        (directory / "reviews.jsonl").write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in reviews), encoding="utf-8", newline="\n")
    return reviews


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, default=ROOT / "results/groq_20b")
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    print(f"Resolved {len(build(args.run.resolve(), args.write))} manually authored source reviews.")
