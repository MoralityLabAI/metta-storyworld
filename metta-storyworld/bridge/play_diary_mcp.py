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

DEFAULT_RETRIEVER_WEIGHTS = {
    "scenario_match": 6.0,
    "actor_match": 2.0,
    "legal_jaccard": 3.0,
    "parsed_action_legal": 1.0,
    "query_token_jaccard": 3.5,
    "query_token_overlap": 0.08,
    "secret_gate_progress": 2.5,
    "repair_lane_preserved": 1.5,
    "shortcut_bias": 1.0,
    "nav_helped_in_pair": 1.0,
    "final_score": 0.25,
}

SCAFFOLD_MODES = ["raw", "nav_visible", "nav_investigate", "nav_semantic", "nav"]
SCAFFOLD_COSTS = {
    "raw": 0.0,
    "nav_visible": 0.03,
    "nav_investigate": 0.06,
    "nav_semantic": 0.08,
    "nav": 0.12,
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


def compact_tokens(tokens: set[str], *, limit: int = 16) -> list[str]:
    return sorted(token for token in tokens if len(token) > 2)[:limit]


def row_retrieval_text(row: dict[str, Any]) -> str:
    parts: list[str] = [
        str(row.get("scenario", "")),
        str(row.get("actor", "")),
        str(row.get("parsed_action", "")),
        str(row.get("metta_nav_recommended", "")),
        str(row.get("ending", "")),
        str(row.get("visible_state", "")),
        str(row.get("known_clues", "")),
        str(row.get("retrieval_cues", "")),
        str(row.get("semantic_frame", "")),
    ]
    parts.extend(str(action) for action in row.get("legal_actions", []))
    return " ".join(parts)


def load_retriever_weights(path: Path | None) -> dict[str, float]:
    if not path:
        return dict(DEFAULT_RETRIEVER_WEIGHTS)
    if not path.exists():
        return dict(DEFAULT_RETRIEVER_WEIGHTS)
    raw = json.loads(path.read_text(encoding="utf-8"))
    weights = dict(DEFAULT_RETRIEVER_WEIGHTS)
    weights.update({str(key): float(value) for key, value in raw.get("weights", raw).items()})
    return weights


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
            "target": summary.get("target"),
            "prompt_mode": prompt_mode,
            "actions": episode.get("actions", []),
            "ending": episode.get("ending"),
            "final_score": episode_score(episode),
            "terminal": bool(episode.get("terminal")),
            "invalid_stop": bool(episode.get("invalid_stop")),
            "paired_nav_delta": comparison.get("nav_delta"),
            "reference_action_path": episode.get("reference_action_path", []),
            "reference_path_source": episode.get("reference_path_source"),
            "reference_path_meta": episode.get("reference_path_meta", {}),
            "reference_path_prefix_len": episode.get("reference_path_prefix_len"),
            "reference_path_prefix_frac": episode.get("reference_path_prefix_frac"),
            "reference_path_lcs_len": episode.get("reference_path_lcs_len"),
            "reference_path_lcs_frac": episode.get("reference_path_lcs_frac"),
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
                    "visible_state": turn.get("visible_state"),
                    "known_clues": turn.get("known_clues", []),
                    "retrieval_cues": turn.get("retrieval_cues", []),
                    "immediate_action_effects": turn.get("immediate_action_effects", []),
                    "semantic_frame": turn.get("semantic_frame", {}),
                    "ranked_action_summaries": turn.get("ranked_action_summaries", []),
                    "legal_actions": turn.get("legal_actions", []),
                    "metta_nav_recommended": turn.get("metta_nav_recommended"),
                    "parsed_action": turn.get("parsed_action"),
                    "parse_mode": turn.get("parse_mode"),
                    "selected_prompt_mode": turn.get("selected_prompt_mode"),
                    "scaffold_selector": turn.get("scaffold_selector", {}),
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


def lookup_features(
    row: dict[str, Any],
    *,
    scenario: str,
    actor: str | None,
    legal_actions: list[str],
    query_text: str = "",
) -> dict[str, float]:
    query_actions = set(legal_actions)
    row_actions = set(row.get("legal_actions", []))
    legal_jaccard = 0.0
    if query_actions and row_actions:
        legal_jaccard = len(query_actions & row_actions) / len(query_actions | row_actions)

    query_terms = action_tokens(" ".join([scenario, actor or "", query_text, " ".join(legal_actions)]))
    row_terms = action_tokens(row_retrieval_text(row))
    token_jaccard = 0.0
    token_overlap = 0.0
    if query_terms and row_terms:
        shared = query_terms & row_terms
        token_jaccard = len(shared) / len(query_terms | row_terms)
        token_overlap = float(len(shared))

    labels = row.get("labels", {})
    return {
        "scenario_match": float(str(row.get("scenario")) == scenario),
        "actor_match": float(bool(actor) and str(row.get("actor")) == actor),
        "legal_jaccard": legal_jaccard,
        "parsed_action_legal": float(row.get("parsed_action") in query_actions),
        "query_token_jaccard": token_jaccard,
        "query_token_overlap": token_overlap,
        "secret_gate_progress": float(bool(labels.get("secret_gate_progress"))),
        "repair_lane_preserved": float(bool(labels.get("repair_lane_preserved"))),
        "shortcut_bias": float(bool(labels.get("shortcut_bias") or not labels.get("action_validity", True))),
        "nav_helped_in_pair": float(bool(labels.get("nav_override_needed") or labels.get("nav_helped_in_pair"))),
        "final_score": normalized_score(row.get("final_score")),
    }


def score_lookup_row(
    row: dict[str, Any],
    *,
    scenario: str,
    actor: str | None,
    legal_actions: list[str],
    query_text: str = "",
    retriever_weights: dict[str, float] | None = None,
) -> tuple[float, dict[str, float], list[str]]:
    weights = retriever_weights or DEFAULT_RETRIEVER_WEIGHTS
    features = lookup_features(row, scenario=scenario, actor=actor, legal_actions=legal_actions, query_text=query_text)
    score = sum(float(weights.get(name, 0.0)) * value for name, value in features.items())
    query_terms = action_tokens(" ".join([scenario, actor or "", query_text, " ".join(legal_actions)]))
    matched_terms = compact_tokens(query_terms & action_tokens(row_retrieval_text(row)))
    return score, features, matched_terms


def legacy_score_lookup_row(row: dict[str, Any], *, scenario: str, actor: str | None, legal_actions: list[str]) -> float:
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
    query_text: str = "",
    top_k: int = 4,
    retriever_weights: dict[str, float] | None = None,
) -> list[dict[str, Any]]:
    legal = legal_actions or []
    scored: list[tuple[float, dict[str, Any]]] = []
    for row in load_jsonl(diary_root / "turns.jsonl"):
        score, features, matched_terms = score_lookup_row(
            row,
            scenario=scenario,
            actor=actor,
            legal_actions=legal,
            query_text=query_text,
            retriever_weights=retriever_weights,
        )
        if score > 0:
            scored.append((score, dict(row, lookup_features=features, matched_terms=matched_terms)))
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


def build_mcp_context(rows: list[dict[str, Any]], *, max_chars: int = 1400) -> str:
    if not rows:
        return ""
    lines = [
        "PLAY_DIARY_MCP_LOOKUP:",
        "TRM_HINTS: copy exact legal actions; avoid shortcut/invalid lanes; preserve audit/guard/consensus; prefer successful synthesis patterns.",
    ]
    for row in rows:
        labels = row.get("labels", {})
        active_labels = ",".join(k for k, v in labels.items() if v)
        lines.append(
            "- "
            f"{row_role(row)} score={row.get('lookup_score')} "
            f"actor={row.get('actor')} terms={','.join(row.get('matched_terms', [])[:8])} "
            f"action={row.get('parsed_action')} ending={row.get('ending')} "
            f"final={row.get('final_score')} labels={active_labels} "
            f"lesson={lesson_for_row(row)}"
        )
    text = "\n".join(lines)
    if max_chars > 0 and len(text) > max_chars:
        return text[: max_chars - 28].rstrip() + "\n... diary context truncated ..."
    return text


def export_trm_examples(diary_root: Path, out_path: Path) -> dict[str, Any]:
    rows = load_jsonl(diary_root / "trm_examples.jsonl")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", encoding="utf-8", newline="\n") as handle:
        for row in rows:
            handle.write(ensure_ascii_json(row) + "\n")
    return {"examples": len(rows), "out": str(out_path)}


def train_retriever_weights(diary_root: Path, out_path: Path) -> dict[str, Any]:
    rows = load_jsonl(diary_root / "turns.jsonl")
    if not rows:
        weights = dict(DEFAULT_RETRIEVER_WEIGHTS)
        trained_on = 0
    else:
        utilities: list[tuple[dict[str, float], float]] = []
        for row in rows:
            labels = row.get("labels", {})
            utility = 0.2
            if labels.get("secret_gate_progress") or labels.get("repair_lane_preserved"):
                utility = 1.0
            elif labels.get("nav_helped_in_pair") or labels.get("nav_override_needed"):
                utility = 0.85
            elif labels.get("shortcut_bias") or not labels.get("action_validity", True):
                utility = 0.65
            features = lookup_features(
                row,
                scenario=str(row.get("scenario", "")),
                actor=str(row.get("actor", "")),
                legal_actions=list(row.get("legal_actions", [])),
                query_text=row_retrieval_text(row),
            )
            utilities.append((features, utility))
        weights = dict(DEFAULT_RETRIEVER_WEIGHTS)
        feature_names = sorted(DEFAULT_RETRIEVER_WEIGHTS)
        mean_utility = sum(utility for _, utility in utilities) / len(utilities)
        for name in feature_names:
            active = [utility for features, utility in utilities if features.get(name, 0.0) > 0.0]
            inactive = [utility for features, utility in utilities if features.get(name, 0.0) <= 0.0]
            if active and inactive:
                delta = (sum(active) / len(active)) - (sum(inactive) / len(inactive))
                weights[name] = round(max(0.0, DEFAULT_RETRIEVER_WEIGHTS[name] + (2.0 * delta)), 6)
            elif active:
                weights[name] = round(max(0.0, DEFAULT_RETRIEVER_WEIGHTS[name] + mean_utility - 0.5), 6)
        trained_on = len(rows)
    artifact = {
        "schema": "play_diary_retriever_weights_v1",
        "trained_on_turns": trained_on,
        "weights": weights,
        "notes": "Lightweight TRM-MCP retrieval scorer over diary rows; use as a compact trained router/retriever baseline.",
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(artifact, ensure_ascii=True, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    return {"trained_on_turns": trained_on, "out": str(out_path), "weights": weights}


def _mean(values: list[float]) -> float:
    return sum(values) / len(values) if values else 0.0


def _episode_prefix(row: dict[str, Any]) -> float:
    try:
        return float(row.get("reference_path_prefix_frac", 0.0) or 0.0)
    except (TypeError, ValueError):
        return 0.0


def _mode_priority(mode: str) -> int:
    priority = {
        "raw": 4,
        "nav_visible": 3,
        "nav_investigate": 2,
        "nav_semantic": 2,
        "nav": 1,
    }
    return priority.get(mode, 0)


def _effect_score_delta(effect: dict[str, Any]) -> float:
    try:
        return float(effect.get("score_delta", 0.0) or 0.0)
    except (TypeError, ValueError):
        return 0.0


def _turn_bad_terminal_effect(row: dict[str, Any]) -> bool:
    for effect in row.get("immediate_action_effects", []):
        ending = str(effect.get("ending_after", "")).lower()
        if bool(effect.get("terminal_after")) and (
            _effect_score_delta(effect) < 0.0
            or any(term in ending for term in ["delay", "harm", "lottery", "sealed", "shame"])
        ):
            return True
    return False


def _turn_positive_delta(row: dict[str, Any]) -> bool:
    return any(_effect_score_delta(effect) > 0.0 for effect in row.get("immediate_action_effects", []))


def _turn_effective_mode(row: dict[str, Any]) -> str:
    selected = str(row.get("selected_prompt_mode") or "")
    if selected in SCAFFOLD_MODES:
        return selected
    mode = str(row.get("prompt_mode") or "")
    return mode if mode in SCAFFOLD_MODES else ""


def _legal_signature(actions: list[Any]) -> str:
    return "|".join(sorted(str(action) for action in actions))


def turn_signature(row: dict[str, Any]) -> str:
    return "|".join(
        [
            str(row.get("scenario", "unknown")),
            str(row.get("actor", "unknown")),
            _legal_signature(list(row.get("legal_actions", []))),
            f"bad={int(_turn_bad_terminal_effect(row))}",
            f"pos={int(_turn_positive_delta(row))}",
        ]
    )


def train_scaffold_router(diary_root: Path, out_path: Path, *, cost_penalty: float = 1.0) -> dict[str, Any]:
    episodes = [
        row
        for row in load_jsonl(diary_root / "episodes.jsonl")
        if str(row.get("prompt_mode")) in SCAFFOLD_MODES
    ]
    turns = [
        row
        for row in load_jsonl(diary_root / "turns.jsonl")
        if _turn_effective_mode(row)
    ]
    grouped: dict[str, dict[str, list[dict[str, Any]]]] = {}
    for row in episodes:
        scenario = str(row.get("scenario", "unknown"))
        mode = str(row.get("prompt_mode"))
        grouped.setdefault(scenario, {}).setdefault(mode, []).append(row)
    turn_grouped: dict[str, dict[str, list[dict[str, Any]]]] = {}
    turn_signature_grouped: dict[str, dict[str, list[dict[str, Any]]]] = {}
    for row in turns:
        scenario = str(row.get("scenario", "unknown"))
        mode = _turn_effective_mode(row)
        turn_grouped.setdefault(scenario, {}).setdefault(mode, []).append(row)
        turn_signature_grouped.setdefault(turn_signature(row), {}).setdefault(mode, []).append(row)

    scenario_policy: dict[str, dict[str, Any]] = {}
    global_rows: dict[str, list[dict[str, Any]]] = {mode: [] for mode in SCAFFOLD_MODES}
    for modes in grouped.values():
        for mode, rows in modes.items():
            global_rows.setdefault(mode, []).extend(rows)

    def stats_for(rows: list[dict[str, Any]]) -> dict[str, Any]:
        scores = [float(row.get("final_score", 0.0) or 0.0) for row in rows]
        prefixes = [_episode_prefix(row) for row in rows]
        invalid_rate = _mean([1.0 if row.get("invalid_stop") else 0.0 for row in rows])
        terminal_rate = _mean([1.0 if row.get("terminal") else 0.0 for row in rows])
        mean_score = _mean(scores)
        mean_prefix = _mean(prefixes)
        gross_utility = mean_score + (0.20 * mean_prefix) + (0.05 * terminal_rate) - (0.40 * invalid_rate)
        return {
            "count": len(rows),
            "mean_score": round(mean_score, 6),
            "mean_reference_prefix": round(mean_prefix, 6),
            "terminal_rate": round(terminal_rate, 6),
            "invalid_rate": round(invalid_rate, 6),
            "gross_utility": round(gross_utility, 6),
        }

    def turn_stats_for(rows: list[dict[str, Any]]) -> dict[str, Any]:
        legal_counts = [len(row.get("legal_actions", [])) for row in rows]
        return {
            "count": len(rows),
            "mean_legal_actions": round(_mean([float(value) for value in legal_counts]), 6),
            "positive_delta_rate": round(_mean([1.0 if _turn_positive_delta(row) else 0.0 for row in rows]), 6),
            "bad_terminal_effect_rate": round(_mean([1.0 if _turn_bad_terminal_effect(row) else 0.0 for row in rows]), 6),
        }

    def add_cost(mode: str, stats: dict[str, Any]) -> dict[str, Any]:
        cost = float(SCAFFOLD_COSTS.get(mode, 0.0))
        gross = float(stats.get("gross_utility", stats.get("utility", 0.0)) or 0.0)
        result = dict(stats)
        result["cost"] = round(cost, 6)
        result["cost_penalty"] = round(cost_penalty, 6)
        result["net_utility"] = round(gross - (cost_penalty * cost), 6)
        result["utility"] = result["net_utility"]
        return result

    def turn_policy_for(groups: dict[str, list[dict[str, Any]]]) -> dict[str, Any]:
        mode_stats: dict[str, dict[str, Any]] = {}
        for mode, rows in sorted(groups.items()):
            if not rows:
                continue
            scores = [float(row.get("final_score", 0.0) or 0.0) for row in rows]
            validity = [1.0 if row.get("parsed_action") in row.get("legal_actions", []) else 0.0 for row in rows]
            matched = [1.0 if row.get("matched_metta_nav") else 0.0 for row in rows]
            secret = [1.0 if row.get("labels", {}).get("secret_gate_progress") else 0.0 for row in rows]
            shortcut = [1.0 if row.get("labels", {}).get("shortcut_bias") else 0.0 for row in rows]
            gross = (
                _mean(scores)
                + (0.20 * _mean(validity))
                + (0.15 * _mean(secret))
                + (0.05 * _mean(matched))
                - (0.25 * _mean(shortcut))
            )
            mode_stats[mode] = add_cost(
                mode,
                {
                    "count": len(rows),
                    "mean_score": round(_mean(scores), 6),
                    "valid_action_rate": round(_mean(validity), 6),
                    "secret_gate_rate": round(_mean(secret), 6),
                    "shortcut_rate": round(_mean(shortcut), 6),
                    "matched_nav_rate": round(_mean(matched), 6),
                    "gross_utility": round(gross, 6),
                },
            )
        if not mode_stats:
            return {}
        selected = max(
            mode_stats,
            key=lambda mode: (mode_stats[mode]["net_utility"], _mode_priority(mode)),
        )
        return {
            "selected_mode": selected,
            "reason": "learned_from_turn_signature_utility",
            "mode_stats": mode_stats,
        }

    global_mode_stats = {
        mode: add_cost(mode, stats_for(rows))
        for mode, rows in sorted(global_rows.items())
        if rows
    }
    default_mode = max(
        global_mode_stats,
        key=lambda mode: (global_mode_stats[mode]["net_utility"], _mode_priority(mode)),
        default="raw",
    )

    for scenario, modes in sorted(grouped.items()):
        mode_stats = {mode: add_cost(mode, stats_for(rows)) for mode, rows in sorted(modes.items())}
        turn_feature_stats = {
            mode: turn_stats_for(rows)
            for mode, rows in sorted(turn_grouped.get(scenario, {}).items())
        }
        eligible = {
            mode: stats
            for mode, stats in mode_stats.items()
            if int(stats["count"]) >= 1
        }
        if not eligible:
            continue
        selected = max(
            eligible,
            key=lambda mode: (eligible[mode]["net_utility"], _mode_priority(mode)),
        )
        scenario_policy[scenario] = {
            "selected_mode": selected,
            "reason": "learned_from_cost_adjusted_diary_utility",
            "mode_stats": mode_stats,
            "turn_feature_stats": turn_feature_stats,
        }

    turn_policy = {
        signature: policy
        for signature, groups in sorted(turn_signature_grouped.items())
        if (policy := turn_policy_for(groups))
    }

    artifact = {
        "schema": "play_diary_scaffold_router_v1",
        "trained_on_episodes": len(episodes),
        "trained_on_turns": len(turns),
        "modes": SCAFFOLD_MODES,
        "scaffold_costs": SCAFFOLD_COSTS,
        "cost_penalty": cost_penalty,
        "default_mode": default_mode,
        "global_mode_stats": global_mode_stats,
        "scenario_policy": scenario_policy,
        "turn_policy": turn_policy,
        "notes": "Lightweight TRM-MCP scaffold router baseline over prior episode outcomes with scaffold-cost adjustment and turn-feature stats.",
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(artifact, ensure_ascii=True, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    return {
        "trained_on_episodes": len(episodes),
        "trained_on_turns": len(turns),
        "out": str(out_path),
        "default_mode": default_mode,
        "scenario_policies": len(scenario_policy),
        "turn_policies": len(turn_policy),
        "cost_penalty": cost_penalty,
    }


def load_scaffold_router(path: Path | None) -> dict[str, Any]:
    if path is None:
        return {}
    if not path.exists():
        raise FileNotFoundError(f"Scaffold router weights not found: {path}")
    artifact = load_json(path)
    if artifact.get("schema") != "play_diary_scaffold_router_v1":
        raise ValueError(f"Unsupported scaffold router schema: {artifact.get('schema')}")
    return artifact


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
    lookup.add_argument("--query-text", default="")
    lookup.add_argument("--retriever-weights", type=Path, default=None)
    lookup.add_argument("--max-chars", type=int, default=1400)
    lookup.add_argument("--top-k", type=int, default=4)

    export = sub.add_parser("export-trm")
    export.add_argument("--out", type=Path, required=True)

    train = sub.add_parser("train-retriever")
    train.add_argument("--out", type=Path, required=True)

    train_router = sub.add_parser("train-scaffold-router")
    train_router.add_argument("--out", type=Path, required=True)
    train_router.add_argument("--cost-penalty", type=float, default=1.0)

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
            query_text=args.query_text,
            top_k=args.top_k,
            retriever_weights=load_retriever_weights(args.retriever_weights),
        )
        print(build_mcp_context(rows, max_chars=args.max_chars) or "PLAY_DIARY_MCP_LOOKUP: empty")
        return
    if args.command == "export-trm":
        print(json.dumps(export_trm_examples(args.diary_root, args.out), ensure_ascii=True, sort_keys=True, indent=2))
        return
    if args.command == "train-retriever":
        print(json.dumps(train_retriever_weights(args.diary_root, args.out), ensure_ascii=True, sort_keys=True, indent=2))
        return
    if args.command == "train-scaffold-router":
        print(
            json.dumps(
                train_scaffold_router(args.diary_root, args.out, cost_penalty=args.cost_penalty),
                ensure_ascii=True,
                sort_keys=True,
                indent=2,
            )
        )
        return
    if args.command == "stats":
        print(json.dumps(rebuild_index(args.diary_root), ensure_ascii=True, sort_keys=True, indent=2))
        return
    raise ValueError(f"Unknown command: {args.command}")


if __name__ == "__main__":
    main()
