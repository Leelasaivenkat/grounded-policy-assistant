"""Offline benchmark: report observed outcomes, including failures."""
import json
from pathlib import Path

def evaluate(index, questions_path):
    cases = json.loads(Path(questions_path).read_text(encoding="utf-8"))
    outcomes = []
    for case in cases:
        answer = index.answer(case["question"])
        source_ids = [hit.passage.ref for hit in answer.sources]
        expected = case["expected"]
        # For answerable cases, both reference and supporting text must match.
        correct = (
            answer.status == "abstain" if expected is None else
            answer.status == "answered" and expected in source_ids
            and case["contains"].casefold() in answer.text.casefold()
        )
        outcomes.append({
            "question": case["question"], "expected": expected, "status": answer.status,
            "references": source_ids, "correct": correct,
        })
    answerable = [r for r in outcomes if r["expected"]]
    unsupported = [r for r in outcomes if r["expected"] is None]
    return {
        "total": len(outcomes), "passed": sum(r["correct"] for r in outcomes),
        "answerable_passed": sum(r["correct"] for r in answerable), "answerable_total": len(answerable),
        "abstention_passed": sum(r["correct"] for r in unsupported), "abstention_total": len(unsupported),
        "cases": outcomes,
    }
