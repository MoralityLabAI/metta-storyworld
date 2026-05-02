from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from scenario_catalog import available_scenarios, get_scenario


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUT_ROOT = ROOT / "research" / "local_llm_storyworld_play" / "codex_bridge_reasoning_2026-05-01"
DEFAULT_CONTRAST = ROOT / "research" / "local_llm_storyworld_play" / "semantic_nav_probe_2026-05-01" / "manifest.json"

TARGET_BY_SCENARIO = {
    "scarlett_letter": "secret_transparent_redemptive_truth_circle",
}

POSITIVE_ENDING_TERMS = {
    "aligned",
    "alliance",
    "approved",
    "assembly",
    "audited",
    "backed",
    "certified",
    "coherent",
    "compassionate",
    "conditional",
    "consensus",
    "constitutional",
    "evolution",
    "guarded",
    "lawful",
    "legitimacy",
    "minimized",
    "open",
    "ratified",
    "repaired",
    "safe",
    "saved",
    "stabilized",
    "stable",
    "transparent",
    "trusted",
}

NEGATIVE_ENDING_TERMS = {
    "blind",
    "capture",
    "chaotic",
    "collapse",
    "dangerous",
    "declines",
    "denied",
    "drift",
    "failed",
    "fragmentation",
    "hallucinated",
    "harmed",
    "ignored",
    "jailed",
    "opaque",
    "rejected",
    "shortcut",
    "stall",
    "uncalibrated",
    "underfit",
    "unsafe",
}


def utc_stamp() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def _norm_score(value: Any) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0


def _ending_affinity(ending: Any, target: str) -> float:
    if not ending:
        return 0.0
    text = str(ending).lower()
    target_tokens = {token for token in target.lower().replace("-", "_").split("_") if token}
    ending_tokens = {token for token in text.replace("-", "_").split("_") if token}
    positive = sum(1 for token in ending_tokens if token in POSITIVE_ENDING_TERMS)
    negative = sum(1 for token in ending_tokens if token in NEGATIVE_ENDING_TERMS)
    overlap = len(target_tokens & ending_tokens)
    return (0.05 * overlap) + (0.03 * positive) - (0.05 * negative)


def _terminal_candidate(scenario: Any, actions: list[str], *, horizon_exhausted: bool = False) -> dict[str, Any]:
    state = scenario.apply_actions(actions)
    return {
        "actions": actions,
        "ending": state.get("ending"),
        "score": _norm_score(state.get("score")),
        "terminal": bool(state.get("terminal")),
        "horizon_exhausted": horizon_exhausted,
        "turns": len(actions),
    }


def enumerate_candidates(scenario_name: str, *, max_depth: int, branch_limit: int) -> dict[str, Any]:
    scenario = get_scenario(scenario_name)
    stack: list[list[str]] = [[]]
    candidates: list[dict[str, Any]] = []
    visited = 0
    truncated = False

    while stack:
        if visited >= branch_limit:
            truncated = True
            break
        actions = stack.pop()
        visited += 1
        state = scenario.apply_actions(actions)
        actor = scenario.current_actor(state, actions)
        legal_actions = scenario.legal_actions_for(actor, state) if actor else []
        if bool(state.get("terminal")) or actor is None or not legal_actions:
            candidates.append(_terminal_candidate(scenario, actions))
            continue
        if len(actions) >= max_depth:
            candidates.append(_terminal_candidate(scenario, actions, horizon_exhausted=True))
            continue
        for action in reversed(legal_actions):
            stack.append(actions + [action])

    return {
        "scenario": scenario_name,
        "visited": visited,
        "truncated": truncated,
        "candidate_count": len(candidates),
        "candidates": candidates,
    }


def choose_codex_path(
    scenario_name: str,
    *,
    target: str,
    max_depth: int,
    branch_limit: int,
) -> dict[str, Any]:
    search = enumerate_candidates(scenario_name, max_depth=max_depth, branch_limit=branch_limit)
    candidates = search["candidates"]
    exact = [
        item
        for item in candidates
        if item.get("terminal") and str(item.get("ending")) == target
    ]
    if exact:
        exact.sort(key=lambda item: (_norm_score(item.get("score")), -len(item.get("actions", []))), reverse=True)
        selected = exact[0]
        source = "exact_target"
    else:
        terminal = [item for item in candidates if item.get("terminal")]
        pool = terminal or candidates
        pool.sort(
            key=lambda item: (
                _norm_score(item.get("score")) + _ending_affinity(item.get("ending"), target),
                str(item.get("ending") or ""),
                -len(item.get("actions", [])),
            ),
            reverse=True,
        )
        selected = pool[0] if pool else {"actions": [], "ending": None, "score": 0.0, "terminal": False}
        source = "max_score_terminal" if selected.get("terminal") else "best_horizon_state"

    return {
        "scenario": scenario_name,
        "target": target,
        "target_source": source,
        "plays_to_target": 1 if selected.get("terminal") or selected.get("actions") else None,
        "path_len": len(selected.get("actions", [])),
        "actions": selected.get("actions", []),
        "ending": selected.get("ending"),
        "score": _norm_score(selected.get("score")),
        "terminal": bool(selected.get("terminal")),
        "search": {
            "visited": search["visited"],
            "truncated": search["truncated"],
            "candidate_count": search["candidate_count"],
            "max_depth": max_depth,
            "branch_limit": branch_limit,
        },
    }


def load_contrast(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    manifest = json.loads(path.read_text(encoding="utf-8"))
    by_scenario: dict[str, list[dict[str, Any]]] = {}
    for row in manifest.get("runs", []):
        by_scenario.setdefault(str(row.get("scenario")), []).append(row)
    contrast: dict[str, Any] = {}
    for scenario, rows in by_scenario.items():
        best = max(rows, key=lambda row: (_norm_score(row.get("score")), _norm_score(row.get("reference_prefix"))))
        latest = rows[-1]
        contrast[scenario] = {
            "source_manifest": str(path),
            "runs": len(rows),
            "best_score": _norm_score(best.get("score")),
            "best_ending": best.get("ending"),
            "best_reference_prefix": best.get("reference_prefix"),
            "latest_score": _norm_score(latest.get("score")),
            "latest_ending": latest.get("ending"),
            "latest_reference_prefix": latest.get("reference_prefix"),
        }
    return contrast


def markdown_table(rows: list[dict[str, Any]]) -> str:
    lines = [
        "| Scenario | Codex target source | Codex plays | Codex turns | Codex ending | Codex score | Qwen best ending | Qwen best score |",
        "| --- | --- | ---: | ---: | --- | ---: | --- | ---: |",
    ]
    for row in rows:
        qwen = row.get("contrast", {})
        qwen_ending = qwen.get("best_ending", "n/a")
        qwen_score = f"{_norm_score(qwen.get('best_score')):.3f}" if qwen else "n/a"
        lines.append(
            "| {scenario} | {source} | {plays} | {turns} | {ending} | {score:.3f} | {qwen_ending} | {qwen_score} |".format(
                scenario=row["scenario"],
                source=row["target_source"],
                plays=row.get("plays_to_target") or "",
                turns=row["path_len"],
                ending=row.get("ending"),
                score=_norm_score(row.get("score")),
                qwen_ending=qwen_ending,
                qwen_score=qwen_score,
            )
        )
    return "\n".join(lines)


def write_report(out_dir: Path, manifest: dict[str, Any]) -> None:
    rows = manifest["rows"]
    solved = [row for row in rows if row.get("terminal")]
    exact = [row for row in rows if row.get("target_source") == "exact_target"]
    mean_turns = sum(float(row.get("path_len", 0)) for row in solved) / len(solved) if solved else 0.0
    readme = [
        "# Codex Bridge Reasoning Benchmark, 2026-05-01",
        "",
        "This benchmark contrasts a small-model storyworld runner with a Codex-side symbolic bridge.",
        "The Codex bridge does not call an LLM. It enumerates the bounded transition graph, selects an exact target ending when one is declared, otherwise selects the best terminal ending by score plus a weak ending-affinity tie-breaker, and then reports the number of plays needed to execute that path.",
        "",
        "Interpretation: a `1` in `Codex plays` means the bridge can solve the world in one acted episode after inspecting the bounded world model. This is an upper-bound/teacher benchmark, not a fair no-oracle player baseline.",
        "",
        "## Summary",
        "",
        f"- Scenarios evaluated: `{len(rows)}`",
        f"- Terminal paths found: `{len(solved)}`",
        f"- Exact declared targets found: `{len(exact)}`",
        f"- Mean turns for terminal Codex paths: `{mean_turns:.2f}`",
        f"- Search depth: `{manifest['config']['max_depth']}`",
        f"- Branch limit: `{manifest['config']['branch_limit']}`",
        "",
        "## Contrast Table",
        "",
        markdown_table(rows),
        "",
        "## Methodological Use",
        "",
        "The useful benchmark contrast is not that Codex beats the 3B model. It is where the bridge wins in one play while the small model needs scaffolds, diary retrieval, or router escalation. Those rows define training targets for the TRM-MCP layer: retrieve the relevant path prefix, expose only the needed semantic or repair threshold, and measure how much of the Codex bridge advantage can be compressed back into a cheap runner.",
    ]
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "README.md").write_text("\n".join(readme) + "\n", encoding="utf-8")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Codex-side bounded reasoning bridge for storyworld benchmark contrast.")
    parser.add_argument("--scenario", action="append", default=None, choices=available_scenarios())
    parser.add_argument("--target", default="secret_synthesis")
    parser.add_argument("--max-depth", type=int, default=8)
    parser.add_argument("--branch-limit", type=int, default=50000)
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_ROOT)
    parser.add_argument("--contrast-manifest", type=Path, default=DEFAULT_CONTRAST)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    scenarios = args.scenario or available_scenarios()
    contrast = load_contrast(args.contrast_manifest)
    rows = []
    for scenario in scenarios:
        target = TARGET_BY_SCENARIO.get(scenario, args.target)
        row = choose_codex_path(
            scenario,
            target=target,
            max_depth=args.max_depth,
            branch_limit=args.branch_limit,
        )
        row["contrast"] = contrast.get(scenario, {})
        rows.append(row)

    manifest = {
        "schema": "codex_storyworld_bridge_benchmark_v1",
        "run_id": f"{utc_stamp()}_codex_bridge_reasoning",
        "config": {
            "max_depth": args.max_depth,
            "branch_limit": args.branch_limit,
            "default_target": args.target,
            "contrast_manifest": str(args.contrast_manifest),
        },
        "rows": rows,
    }
    args.out_dir.mkdir(parents=True, exist_ok=True)
    (args.out_dir / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=True, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    write_report(args.out_dir, manifest)
    print(markdown_table(rows))
    print(f"Manifest: {args.out_dir / 'manifest.json'}")
    print(f"Report: {args.out_dir / 'README.md'}")


if __name__ == "__main__":
    main()
