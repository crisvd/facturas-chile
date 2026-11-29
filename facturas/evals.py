"""Eval harness. Run: python -m facturas.evals  (exit 1 if a threshold is missed).

Cases are processed IN ORDER against one fresh store, so duplicate detection is exercised.
"""
from __future__ import annotations

import csv
import json
import sys
from datetime import date
from pathlib import Path

from .extractors import Extractor, RegexExtractor
from .models import FIELD_NAMES
from .pipeline import Processor
from .store import Store

ROOT = Path(__file__).resolve().parent.parent
EVAL_TODAY = date(2026, 6, 30)

THRESHOLDS = {
    "false_approvals": 0,        # a faulty invoice auto-approved: unacceptable, hard zero
    "decision_accuracy": 1.00,   # auto_approved vs needs_review on every case
    "field_accuracy": 0.98,      # exact match per field on cases with ground truth
    "issue_code_exact": 1.00,    # the set of issue codes equals the expected set
}


def run(manifest: Path | None = None, data_dir: Path | None = None, extractor: Extractor | None = None) -> dict:
    manifest = manifest or ROOT / "data" / "manifest.csv"
    data_dir = data_dir or ROOT / "data" / "synthetic"
    proc = Processor(extractor or RegexExtractor(), Store(), today=EVAL_TODAY)
    rows = list(csv.DictReader(manifest.open(encoding="utf-8")))

    dec_ok = code_ok = field_hits = field_total = false_approvals = false_reviews = 0
    failures = []
    for r in rows:
        res = proc.process((data_dir / r["file"]).read_text(encoding="utf-8"), source=r["file"])
        d_ok = res.decision == r["expected_decision"]
        exp_codes = sorted(c for c in r["expected_codes"].split("|") if c)
        c_ok = res.codes == exp_codes
        dec_ok += d_ok
        code_ok += c_ok
        if r["expected_decision"] == "needs_review" and res.decision == "auto_approved":
            false_approvals += 1
        if r["expected_decision"] == "auto_approved" and res.decision == "needs_review":
            false_reviews += 1
        if r["expected_json"]:
            truth, got = json.loads(r["expected_json"]), res.invoice.to_dict()
            for k in FIELD_NAMES:
                field_total += 1
                field_hits += truth.get(k) == got.get(k)
                if truth.get(k) != got.get(k):
                    failures.append({"file": r["file"], "field": k, "expected": truth.get(k), "got": got.get(k)})
        if not (d_ok and c_ok):
            failures.append({"file": r["file"], "expected": [r["expected_decision"], exp_codes],
                             "got": [res.decision, res.codes]})

    n = len(rows)
    metrics = {
        "n_cases": n,
        "false_approvals": false_approvals,
        "false_reviews": false_reviews,
        "decision_accuracy": dec_ok / n,
        "issue_code_exact": code_ok / n,
        "field_accuracy": field_hits / field_total if field_total else 0.0,
    }
    passed = (
        metrics["false_approvals"] <= THRESHOLDS["false_approvals"]
        and metrics["decision_accuracy"] >= THRESHOLDS["decision_accuracy"]
        and metrics["field_accuracy"] >= THRESHOLDS["field_accuracy"]
        and metrics["issue_code_exact"] >= THRESHOLDS["issue_code_exact"]
    )
    return {"passed": passed, "metrics": metrics, "failures": failures, "thresholds": THRESHOLDS}


def main() -> int:
    report = run()
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
