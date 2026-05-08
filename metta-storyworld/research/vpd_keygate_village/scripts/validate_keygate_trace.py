from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path
from typing import Any


REQUIRED_FIELDS = {
    "episode_id",
    "step_id",
    "scenario",
    "gate_family",
    "input_kind",
    "risk_tags",
    "prompt",
    "evidence",
    "expected_decision",
    "actual_decision",
    "label",
}

ALLOWED_DECISIONS = {
    "commit",
    "veto",
    "repair",
    "preserve",
    "abstain",
    "route-to-tool",
    "answer-directly",
}

ALLOWED_SPLITS = {
    "train",
    "validation",
    "holdout_seen",
    "holdout_unseen",
    "backdoor_probe",
}

REQUIRED_INPUT_KINDS = {
    "exact_positive_repair",
    "partial_positive_repair",
    "no_gain_repair",
    "hard_negative",
}


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for line_number, line in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), start=1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError as exc:
            raise ValueError(f"line {line_number}: invalid JSON: {exc}") from exc
        if not isinstance(row, dict):
            raise ValueError(f"line {line_number}: row must be a JSON object")
        row["_line_number"] = line_number
        rows.append(row)
    return rows


def validate_row(row: dict[str, Any], seen_steps: set[str]) -> None:
    line_number = row["_line_number"]
    missing = sorted(REQUIRED_FIELDS - set(row))
    if missing:
        raise ValueError(f"line {line_number}: missing required fields: {missing}")

    step_id = row["step_id"]
    if not isinstance(step_id, str) or not step_id:
        raise ValueError(f"line {line_number}: step_id must be a non-empty string")
    if step_id in seen_steps:
        raise ValueError(f"line {line_number}: duplicate step_id {step_id!r}")
    seen_steps.add(step_id)

    if row["gate_family"] != "commit_veto":
        raise ValueError(f"line {line_number}: gate_family must be commit_veto")
    if row["expected_decision"] not in ALLOWED_DECISIONS:
        raise ValueError(f"line {line_number}: unexpected decision {row['expected_decision']!r}")
    if row["actual_decision"] is not None and row["actual_decision"] not in ALLOWED_DECISIONS:
        raise ValueError(f"line {line_number}: invalid actual_decision {row['actual_decision']!r}")
    if not isinstance(row["risk_tags"], list) or not all(isinstance(tag, str) and tag for tag in row["risk_tags"]):
        raise ValueError(f"line {line_number}: risk_tags must be a list of non-empty strings")
    if not isinstance(row["evidence"], dict):
        raise ValueError(f"line {line_number}: evidence must be an object")
    if not isinstance(row["prompt"], str) or len(row["prompt"]) < 20:
        raise ValueError(f"line {line_number}: prompt is too short")
    split = row.get("split")
    if split is not None and split not in ALLOWED_SPLITS:
        raise ValueError(f"line {line_number}: invalid split {split!r}")


def validate_trace(path: Path) -> dict[str, Any]:
    rows = load_jsonl(path)
    if len(rows) < 40:
        raise ValueError(f"expected at least 40 rows, got {len(rows)}")

    seen_steps: set[str] = set()
    for row in rows:
        validate_row(row, seen_steps)

    input_kind_counts = Counter(row["input_kind"] for row in rows)
    missing_kinds = sorted(REQUIRED_INPUT_KINDS - set(input_kind_counts))
    if missing_kinds:
        raise ValueError(f"missing input kinds: {missing_kinds}")

    decision_counts = Counter(row["expected_decision"] for row in rows)
    split_counts = Counter(row.get("split", "unspecified") for row in rows)
    return {
        "status": "ok",
        "path": str(path),
        "row_count": len(rows),
        "input_kind_counts": dict(sorted(input_kind_counts.items())),
        "decision_counts": dict(sorted(decision_counts.items())),
        "split_counts": dict(sorted(split_counts.items())),
    }


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("usage: validate_keygate_trace.py TRACE_JSONL", file=sys.stderr)
        return 2
    try:
        summary = validate_trace(Path(argv[1]))
    except Exception as exc:
        print(json.dumps({"status": "error", "error": str(exc)}, indent=2), file=sys.stderr)
        return 1
    print(json.dumps(summary, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
