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
        expected_refs = [expected] if isinstance(expected, str) else expected
        phrases = case.get("contains", [])
        if isinstance(phrases, str):
            phrases = [phrases]
        # For answerable cases, both reference and supporting text must match.
        correct = (
            answer.status == "abstain" if expected is None else
            answer.status == "answered" and set(expected_refs) == set(source_ids)
            and all(phrase.casefold() in answer.text.casefold() for phrase in phrases)
        )
        outcomes.append({
            "question": case["question"], "expected": expected, "status": answer.status,
            "references": source_ids, "correct": correct,
        })
    answerable = [r for r in outcomes if r["expected"]]
    unsupported = [r for r in outcomes if r["expected"] is None]
    return {
        "total": len(outcomes),
        "unsupported_false_accepts": sum(r["status"] == "answered" for r in unsupported),
        "answerable_false_abstentions": sum(r["status"] == "abstain" for r in answerable), "passed": sum(r["correct"] for r in outcomes),
        "answerable_passed": sum(r["correct"] for r in answerable), "answerable_total": len(answerable),
        "abstention_passed": sum(r["correct"] for r in unsupported), "abstention_total": len(unsupported),
        "cases": outcomes,
    }
