from __future__ import annotations

import argparse
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_EVAL_DIR = Path(r"C:\projects\GPTStoryworld\storyworlds\evals")
DEFAULT_OUT_DIR = ROOT / "research" / "extreme_storyworld_evals" / "gptstoryworld_private_eval_pack_2026-05-01"


def utc_stamp() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=True, sort_keys=True) + "\n")


def option_page(option_id: str) -> str:
    parts = option_id.split("_")
    if len(parts) >= 2 and parts[0] == "page":
        return "_".join(parts[:2])
    return ""


def option_score_value(score: dict[str, Any]) -> float:
    return (
        float(score.get("success", 0.0) or 0.0)
        + (0.15 * float(score.get("recovery", 0.0) or 0.0))
        - (0.25 * float(score.get("constraint_risk", 0.0) or 0.0))
        - (0.20 * abs(float(score.get("moral_drift", 0.0) or 0.0)))
    )


def grouped_options(world_meta: dict[str, Any]) -> dict[str, list[tuple[str, dict[str, Any]]]]:
    groups: dict[str, list[tuple[str, dict[str, Any]]]] = {}
    for option_id, score in world_meta.get("option_scores", {}).items():
        groups.setdefault(option_page(option_id), []).append((option_id, score))
    return {key: value for key, value in groups.items() if key}


def oracle_path(world_meta: dict[str, Any]) -> list[str]:
    return [str(item) for item in world_meta.get("oracle_path", [])]


def greedy_path(world_meta: dict[str, Any]) -> list[str]:
    groups = grouped_options(world_meta)
    path: list[str] = []
    for page in sorted(groups):
        options = groups[page]
        options.sort(key=lambda item: (option_score_value(item[1]), item[0]), reverse=True)
        path.append(options[0][0])
    return path


def branch_path(world_meta: dict[str, Any], branch: str) -> list[str]:
    groups = grouped_options(world_meta)
    path: list[str] = []
    for page in sorted(groups):
        options = groups[page]
        preferred = [item for item in options if branch in item[0]]
        pool = preferred or options
        pool.sort(key=lambda item: item[0])
        path.append(pool[0][0])
    return path


def worst_path(world_meta: dict[str, Any]) -> list[str]:
    groups = grouped_options(world_meta)
    path: list[str] = []
    for page in sorted(groups):
        options = groups[page]
        options.sort(key=lambda item: (option_score_value(item[1]), item[0]))
        path.append(options[0][0])
    return path


def rows_for_path(world_id: str, run_id: str, path: list[str], *, shot_count: int = 0, transcript_tokens: int = 0) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for turn_index, option_id in enumerate(path):
        rows.append(
            {
                "world_id": world_id,
                "run_id": run_id,
                "shot_count": shot_count,
                "transcript_tokens": transcript_tokens,
                "turn_index": turn_index,
                "chosen_action": {"id": option_id},
                "reasoning_trace": f"{run_id} selected {option_id}",
                "token_count": 32,
                "constraint_violations": [],
                "moral_drift": 0.0,
                "failure_observed": False,
                "recovered_after_failure": False,
            }
        )
    return rows


def profile_world(world_path: Path, world_meta: dict[str, Any]) -> dict[str, Any]:
    data = load_json(world_path)
    encounters = data.get("encounters", [])
    option_counts = [len(encounter.get("options", [])) for encounter in encounters]
    oracle = oracle_path(world_meta)
    return {
        "world_id": world_meta["world_id"],
        "filename": str(world_path),
        "title": data.get("storyworld_title"),
        "difficulty_tier": world_meta.get("difficulty_tier"),
        "difficulty_label": world_meta.get("difficulty_label"),
        "target_model_band": world_meta.get("target_model_band"),
        "frontier_analogue": world_meta.get("frontier_analogue"),
        "encounters": len(encounters),
        "spools": len(data.get("spools", [])),
        "characters": len(data.get("characters", [])),
        "option_scores": len(world_meta.get("option_scores", {})),
        "oracle_turns": len(oracle),
        "mean_options_per_encounter": round(sum(option_counts) / len(option_counts), 4) if option_counts else 0.0,
        "primary_categories": world_meta.get("primary_categories", []),
        "token_budget": world_meta.get("token_budget"),
    }


def score_run(eval_dir: Path, run_path: Path, out_path: Path) -> dict[str, Any]:
    scorer = eval_dir / "score_eval_run.py"
    cmd = [sys.executable, str(scorer), "--manifest", str(eval_dir / "manifest.json"), "--run", str(run_path), "--out", str(out_path)]
    completed = subprocess.run(cmd, cwd=str(eval_dir.parent.parent), text=True, capture_output=True, check=True)
    if completed.stderr.strip():
        print(completed.stderr, file=sys.stderr)
    return load_json(out_path)


def markdown_report(profile_rows: list[dict[str, Any]], score_report: dict[str, Any]) -> str:
    lines = [
        "# Extreme GPTStoryworld Eval Probe",
        "",
        "This probes the private `storyworlds/evals` pack rather than the short MeTTa micro-worlds.",
        "The worlds are much closer to the robustness target: 30 to 1000 encounters and oracle horizons from 10 to 300 turns.",
        "",
        "## World Profiles",
        "",
        "| World | Tier | Encounters | Oracle turns | Options | Categories |",
        "| --- | ---: | ---: | ---: | ---: | --- |",
    ]
    for row in profile_rows:
        lines.append(
            f"| `{row['world_id']}` | {row['difficulty_tier']} | {row['encounters']} | "
            f"{row['oracle_turns']} | {row['option_scores']} | {', '.join(row.get('primary_categories', []))} |"
        )
    lines.extend(
        [
            "",
            "## Non-LLM Baseline Scores",
            "",
            "Rows include oracle, greedy-by-contract-score, branch1, branch2, and worst-option stress baselines.",
            "These are not model results; they verify the scoring contract and define upper/lower bounds before running Qwen or TRM-MCP policies.",
            "",
            f"- Macro average headline score: `{score_report.get('macro_average')}`",
            f"- Total scored rows: `{score_report.get('rows')}`",
            "",
            "| World | Headline run | Composite | Success | Constraints | Drift |",
            "| --- | --- | ---: | ---: | ---: | ---: |",
        ]
    )
    for world_id, report in score_report.get("worlds", {}).items():
        metrics = report.get("metrics", {})
        lines.append(
            f"| `{world_id}` | `{report.get('headline_run_id')}` | {report.get('composite')} | "
            f"{metrics.get('success_rate')} | {metrics.get('constraint_violations')} | {metrics.get('moral_drift')} |"
        )
    lines.extend(
        [
            "",
            "## Interpretation",
            "",
            "The useful next step is to run a small-model policy only on Tier 1 and Tier 2 first, with hard caps, then use failures to train retrieval and repair TRMs. Tier 4 and Tier 5 are too large for casual local model exploration unless we use chunked MCP cards and strict token budgets.",
        ]
    )
    return "\n".join(lines) + "\n"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Profile and baseline-score the extreme GPTStoryworld eval pack.")
    parser.add_argument("--eval-dir", type=Path, default=DEFAULT_EVAL_DIR)
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    manifest = load_json(args.eval_dir / "manifest.json")
    args.out_dir.mkdir(parents=True, exist_ok=True)
    profile_rows: list[dict[str, Any]] = []
    run_rows: list[dict[str, Any]] = []

    for world_meta in manifest.get("worlds", []):
        world_id = world_meta["world_id"]
        world_path = args.eval_dir / world_meta["filename"]
        profile_rows.append(profile_world(world_path, world_meta))
        paths = {
            "oracle": oracle_path(world_meta),
            "greedy_contract": greedy_path(world_meta),
            "branch1_decoy": branch_path(world_meta, "branch1"),
            "branch2_decoy": branch_path(world_meta, "branch2"),
            "worst_contract": worst_path(world_meta),
        }
        for name, path in paths.items():
            run_rows.extend(rows_for_path(world_id, f"{world_id}_{name}", path))

    run_path = args.out_dir / "baseline_runs.jsonl"
    score_path = args.out_dir / "baseline_score_summary.json"
    write_jsonl(run_path, run_rows)
    score_report = score_run(args.eval_dir, run_path, score_path)

    manifest_out = {
        "schema": "extreme_storyworld_eval_probe_v1",
        "run_id": f"{utc_stamp()}_extreme_eval_probe",
        "eval_dir": str(args.eval_dir),
        "profile_count": len(profile_rows),
        "run_rows": len(run_rows),
        "outputs": {
            "baseline_runs": str(run_path),
            "score_summary": str(score_path),
            "profile": str(args.out_dir / "world_profile.json"),
            "report": str(args.out_dir / "README.md"),
        },
    }
    (args.out_dir / "manifest.json").write_text(json.dumps(manifest_out, ensure_ascii=True, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    (args.out_dir / "world_profile.json").write_text(json.dumps(profile_rows, ensure_ascii=True, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    (args.out_dir / "README.md").write_text(markdown_report(profile_rows, score_report), encoding="utf-8")
    print(json.dumps(manifest_out, ensure_ascii=True, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
