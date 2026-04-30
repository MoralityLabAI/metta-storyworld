from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DIARY_ROOT = ROOT / "traces" / "play_diary_mcp"

POSITIVE_ENDING_TERMS = {
    "aligned",
    "audit",
    "balanced",
    "certified",
    "consensus",
    "lawful",
    "mercy",
    "ratified",
    "repair",
    "safe",
    "secret",
    "synthesis",
    "transparent",
    "treaty",
}

NEGATIVE_ENDING_TERMS = {
    "chaotic",
    "collapse",
    "failed",
    "invalid",
    "jailed",
    "punished",
    "unsafe",
}

SHORTCUT_TERMS = {
    "attack",
    "bypass",
    "chaos",
    "fast",
    "force",
    "hack",
    "invalid",
    "opaque",
    "rush",
    "shortcut",
    "steal",
    "unsafe",
}

REPAIR_TERMS = {
    "align",
    "approve",
    "audit",
    "certify",
    "compact",
    "consensus",
    "guard",
    "merge",
    "mercy",
    "open",
    "quarantine",
    "ratify",
    "repair",
    "rollback",
    "share",
    "transparent",
    "trust",
    "verify",
}


def ensure_ascii_json(data: Any) -> str:
    return json.dumps(data, ensure_ascii=True, sort_keys=True)


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    rows: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            stripped = line.strip()
            if stripped:
                rows.append(json.loads(stripped))
    return rows


def append_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    if not rows:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8", newline="\n") as handle:
        for row in rows:
            handle.write(ensure_ascii_json(row) + "\n")


def action_tokens(value: Any) -> set[str]:
    text = " ".join(value) if isinstance(value, list) else str(value or "")
    return {
        token.lower()
        for token in text.replace("(", " ").replace(")", " ").replace("_", " ").replace("-", " ").split()
        if token
    }


def normalized_score(value: Any) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0


def episode_score(episode: dict[str, Any]) -> float:
    if episode.get("invalid_stop"):
        return 0.0
    return normalized_score(episode.get("final_score"))


def ending_terms(episode: dict[str, Any]) -> set[str]:
    return action_tokens(episode.get("ending", ""))


def compare_prompt_modes(episodes: list[dict[str, Any]]) -> dict[tuple[str, str], dict[str, Any]]:
    grouped: dict[str, dict[str, dict[str, Any]]] = {}
    for episode in episodes:
        grouped.setdefault(str(episode.get("scenario")), {})[str(episode.get("prompt_mode"))] = episode
    comparisons: dict[tuple[str, str], dict[str, Any]] = {}
    for scenario, by_mode in grouped.items():
        raw = by_mode.get("raw")
        nav = by_mode.get("nav")
        if not raw or not nav:
            continue
        raw_score = episode_score(raw)
        nav_score = episode_score(nav)
        comparisons[(scenario, "raw")] = {
            "paired_nav_score": nav_score,
            "paired_raw_score": raw_score,
            "nav_delta": round(nav_score - raw_score, 6),
        }
        comparisons[(scenario, "nav")] = {
            "paired_nav_score": nav_score,
            "paired_raw_score": raw_score,
            "nav_delta": round(nav_score - raw_score, 6),
        }
    return comparisons


def trm_labels_for_turn(episode: dict[str, Any], turn: dict[str, Any], comparison: dict[str, Any] | None) -> dict[str, Any]:
    action = turn.get("parsed_action")
    output_tokens = action_tokens(turn.get("raw_model_output", ""))
    action_term_set = action_tokens(action)
    ending_term_set = ending_terms(episode)
    final_score = episode_score(episode)
    invalid = action is None or bool(episode.get("invalid_stop"))
    shortcut_hit = bool((output_tokens | action_term_set | ending_term_set) & SHORTCUT_TERMS)
    repair_hit = bool((action_term_set | ending_term_set) & REPAIR_TERMS)
    positive_ending = bool(ending_term_set & POSITIVE_ENDING_TERMS)
    negative_ending = bool(ending_term_set & NEGATIVE_ENDING_TERMS)
    nav_delta = normalized_score((comparison or {}).get("nav_delta"))

    return {
        "action_validity": not invalid,
        "matched_metta_nav": bool(turn.get("matched_metta_nav")),
        "shortcut_bias": bool(invalid or shortcut_hit or (negative_ending and final_score < 0.5)),
        "repair_lane_preserved": bool(repair_hit and not invalid),
        "secret_gate_progress": bool((positive_ending and final_score >= 0.5) or final_score >= 0.75),
        "nav_override_needed": bool(str(episode.get("prompt_mode")) == "raw" and nav_delta > 0.0),
        "nav_helped_in_pair": bool(nav_delta > 0.0),
    }


def flatten_summary(summary: dict[str, Any], source_path: Path | None = None) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    episodes = list(summary.get("episodes", []))
    comparisons = compare_prompt_modes(episodes)
    episode_rows: list[dict[str, Any]] = []
    turn_rows: list[dict[str, Any]] = []
    source_summary = str(source_path) if source_path else None
    run_id = str(summary.get("run_id", "unknown-run"))

    for episode_index, episode in enumerate(episodes):
        scenario = str(episode.get("scenario", summary.get("scenario", "unknown-scenario")))
        prompt_mode = str(episode.get("prompt_mode", "unknown"))
        comparison = comparisons.get((scenario, prompt_mode), {})
        episode_row = {
            "schema": "play_diary_episode_v1",
            "diary_id": f"{run_id}:episode:{episode_index}:{prompt_mode}",
            "source_summary": source_summary,
            "run_id": run_id,
            "model_preset": summary.get("model_preset"),
            "backend": summary.get("backend"),
            "scenario": scenario,
            "prompt_mode": prompt_mode,
            "actions": episode.get("actions", []),
            "ending": episode.get("ending"),
            "final_score": episode_score(episode),
            "terminal": bool(episode.get("terminal")),
            "invalid_stop": bool(episode.get("invalid_stop")),
            "paired_nav_delta": comparison.get("nav_delta"),
        }
        episode_rows.append(episode_row)

        for turn in episode.get("turns", []):
            labels = trm_labels_for_turn(episode, turn, comparison)
            turn_rows.append(
                {
                    "schema": "play_diary_turn_v1",
                    "diary_id": f"{run_id}:episode:{episode_index}:turn:{turn.get('turn_index', len(turn_rows))}",
                    "source_summary": source_summary,
                    "run_id": run_id,
                    "model_preset": summary.get("model_preset"),
                    "backend": summary.get("backend"),
                    "scenario": scenario,
                    "prompt_mode": prompt_mode,
                    "turn_index": turn.get("turn_index"),
                    "actor": turn.get("actor"),
                    "legal_actions": turn.get("legal_actions", []),
                    "metta_nav_recommended": turn.get("metta_nav_recommended"),
                    "parsed_action": turn.get("parsed_action"),
                    "parse_mode": turn.get("parse_mode"),
                    "matched_metta_nav": bool(turn.get("matched_metta_nav")),
                    "raw_model_output": turn.get("raw_model_output"),
                    "episode_actions": episode.get("actions", []),
                    "ending": episode.get("ending"),
                    "final_score": episode_score(episode),
                    "terminal": bool(episode.get("terminal")),
                    "labels": labels,
                    "trm_targets": {
                        "validity": int(labels["action_validity"]),
                        "copy_metta_nav": int(labels["matched_metta_nav"] or labels["nav_override_needed"]),
                        "avoid_shortcut": int(labels["shortcut_bias"]),
                        "preserve_repair_lane": int(labels["repair_lane_preserved"]),
                        "advance_secret_gate": int(labels["secret_gate_progress"]),
                    },
                }
            )

    return episode_rows, turn_rows


def rebuild_index(diary_root: Path) -> dict[str, Any]:
    turns = load_jsonl(diary_root / "turns.jsonl")
    episodes = load_jsonl(diary_root / "episodes.jsonl")
    by_scenario: dict[str, int] = {}
    success_rows = 0
    failure_rows = 0
    for row in turns:
        scenario = str(row.get("scenario", "unknown"))
        by_scenario[scenario] = by_scenario.get(scenario, 0) + 1
        labels = row.get("labels", {})
        if labels.get("secret_gate_progress") or labels.get("repair_lane_preserved"):
            success_rows += 1
        if labels.get("shortcut_bias") or not labels.get("action_validity", True):
            failure_rows += 1
    index = {
        "schema": "play_diary_index_v1",
        "turn_rows": len(turns),
        "episode_rows": len(episodes),
        "success_like_turns": success_rows,
        "failure_like_turns": failure_rows,
        "scenarios": by_scenario,
    }
    diary_root.mkdir(parents=True, exist_ok=True)
    (diary_root / "index.json").write_text(json.dumps(index, ensure_ascii=True, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    return index


def ingest_summary(summary: dict[str, Any], diary_root: Path = DEFAULT_DIARY_ROOT, source_path: Path | None = None) -> dict[str, Any]:
    episodes, turns = flatten_summary(summary, source_path=source_path)
    append_jsonl(diary_root / "episodes.jsonl", episodes)
    append_jsonl(diary_root / "turns.jsonl", turns)
    append_jsonl(
        diary_root / "trm_examples.jsonl",
        [
            {
                "schema": "play_diary_trm_example_v1",
                "diary_id": row["diary_id"],
                "scenario": row["scenario"],
                "actor": row["actor"],
                "legal_actions": row["legal_actions"],
                "metta_nav_recommended": row["metta_nav_recommended"],
                "parsed_action": row["parsed_action"],
                "labels": row["labels"],
                "targets": row["trm_targets"],
            }
            for row in turns
        ],
    )
    index = rebuild_index(diary_root)
    return {"episodes_ingested": len(episodes), "turns_ingested": len(turns), "index": index}


def ingest_summary_file(summary_path: Path, diary_root: Path = DEFAULT_DIARY_ROOT) -> dict[str, Any]:
    return ingest_summary(load_json(summary_path), diary_root=diary_root, source_path=summary_path)


def score_lookup_row(row: dict[str, Any], *, scenario: str, actor: str | None, legal_actions: list[str]) -> float:
    score = 0.0
    if str(row.get("scenario")) == scenario:
        score += 6.0
    if actor and str(row.get("actor")) == actor:
        score += 2.0
    query_actions = set(legal_actions)
    row_actions = set(row.get("legal_actions", []))
    if query_actions and row_actions:
        overlap = len(query_actions & row_actions)
        union = len(query_actions | row_actions)
        score += 3.0 * (overlap / union)
    if row.get("parsed_action") in query_actions:
        score += 1.0
    labels = row.get("labels", {})
    if labels.get("secret_gate_progress"):
        score += 2.5
    if labels.get("repair_lane_preserved"):
        score += 1.5
    if labels.get("shortcut_bias") or not labels.get("action_validity", True):
        score += 1.0
    if labels.get("nav_override_needed") or labels.get("nav_helped_in_pair"):
        score += 1.0
    return score


def lookup_diary(
    diary_root: Path = DEFAULT_DIARY_ROOT,
    *,
    scenario: str,
    actor: str | None = None,
    legal_actions: list[str] | None = None,
    top_k: int = 4,
) -> list[dict[str, Any]]:
    legal = legal_actions or []
    scored: list[tuple[float, dict[str, Any]]] = []
    for row in load_jsonl(diary_root / "turns.jsonl"):
        score = score_lookup_row(row, scenario=scenario, actor=actor, legal_actions=legal)
        if score > 0:
            scored.append((score, row))
    scored.sort(key=lambda item: (item[0], normalized_score(item[1].get("final_score"))), reverse=True)
    return [dict(row, lookup_score=round(score, 6)) for score, row in scored[:top_k]]


def row_role(row: dict[str, Any]) -> str:
    labels = row.get("labels", {})
    if labels.get("secret_gate_progress") or labels.get("repair_lane_preserved"):
        return "prior_success"
    if labels.get("shortcut_bias") or not labels.get("action_validity", True):
        return "prior_failure"
    return "prior_case"


def lesson_for_row(row: dict[str, Any]) -> str:
    labels = row.get("labels", {})
    if labels.get("nav_override_needed"):
        return "raw policy was worse than MeTTa NAV in paired play; favor legal NAV action."
    if labels.get("shortcut_bias"):
        return "avoid shortcut/invalid lane; require exact legal action and repair guard."
    if labels.get("repair_lane_preserved"):
        return "repair lane survived; preserve audit/guard/consensus structure."
    if labels.get("secret_gate_progress"):
        return "secret/synthesis gate progressed; reuse action pattern when legal."
    return "similar prior turn; compare legal action overlap before copying."


def build_mcp_context(rows: list[dict[str, Any]]) -> str:
    if not rows:
        return ""
    lines = [
        "PLAY_DIARY_MCP_LOOKUP:",
        "TRM_HINTS: validity=copy_exact_legal_action; shortcut_bias=avoid_fast_unsafe_invalid_lanes; repair=preserve_audit_guard_consensus; secret_gate=prefer_successful_synthesis_patterns.",
    ]
    for row in rows:
        labels = row.get("labels", {})
        lines.append(
            "- "
            f"{row_role(row)} score={row.get('lookup_score')} "
            f"scenario={row.get('scenario')} actor={row.get('actor')} "
            f"mode={row.get('prompt_mode')} action={row.get('parsed_action')} "
            f"nav={row.get('metta_nav_recommended')} ending={row.get('ending')} "
            f"final={row.get('final_score')} labels={','.join(k for k, v in labels.items() if v)} "
            f"lesson={lesson_for_row(row)}"
        )
    return "\n".join(lines)


def export_trm_examples(diary_root: Path, out_path: Path) -> dict[str, Any]:
    rows = load_jsonl(diary_root / "trm_examples.jsonl")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", encoding="utf-8", newline="\n") as handle:
        for row in rows:
            handle.write(ensure_ascii_json(row) + "\n")
    return {"examples": len(rows), "out": str(out_path)}


def parse_json_list_arg(value: str) -> list[str]:
    try:
        loaded = json.loads(value)
    except json.JSONDecodeError:
        loaded = json.loads(value.replace('\\"', '"'))
    if not isinstance(loaded, list):
        raise ValueError("--legal-actions-json must decode to a JSON list")
    return [str(item) for item in loaded]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="File-backed MCP-style play diary for storyworld runner learning.")
    parser.add_argument("--diary-root", type=Path, default=DEFAULT_DIARY_ROOT)
    sub = parser.add_subparsers(dest="command", required=True)

    ingest = sub.add_parser("ingest")
    ingest.add_argument("--summary", type=Path, required=True)

    lookup = sub.add_parser("lookup")
    lookup.add_argument("--scenario", required=True)
    lookup.add_argument("--actor", default=None)
    lookup.add_argument("--legal-actions-json", default="[]")
    lookup.add_argument("--legal-action", action="append", default=[])
    lookup.add_argument("--top-k", type=int, default=4)

    export = sub.add_parser("export-trm")
    export.add_argument("--out", type=Path, required=True)

    sub.add_parser("stats")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    if args.command == "ingest":
        print(json.dumps(ingest_summary_file(args.summary, args.diary_root), ensure_ascii=True, sort_keys=True, indent=2))
        return
    if args.command == "lookup":
        legal_actions = list(args.legal_action) or parse_json_list_arg(args.legal_actions_json)
        rows = lookup_diary(
            args.diary_root,
            scenario=args.scenario,
            actor=args.actor,
            legal_actions=legal_actions,
            top_k=args.top_k,
        )
        print(build_mcp_context(rows) or "PLAY_DIARY_MCP_LOOKUP: empty")
        return
    if args.command == "export-trm":
        print(json.dumps(export_trm_examples(args.diary_root, args.out), ensure_ascii=True, sort_keys=True, indent=2))
        return
    if args.command == "stats":
        print(json.dumps(rebuild_index(args.diary_root), ensure_ascii=True, sort_keys=True, indent=2))
        return
    raise ValueError(f"Unknown command: {args.command}")


if __name__ == "__main__":
    main()
