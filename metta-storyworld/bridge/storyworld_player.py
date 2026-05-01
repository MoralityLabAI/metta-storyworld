from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

from episodic_memory import load_episode_memory
from metta_runner import world_files_for_scenario
from scenario_catalog import available_scenarios, get_scenario


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_TRACE_PATH = ROOT / "traces" / "episode.jsonl"
DEFAULT_OUT_DIR = ROOT / "traces" / "storyworld_player"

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

GATE_ACTION_TERMS = {
    "approve",
    "broker",
    "certify",
    "compose",
    "confirm",
    "join",
    "merge",
    "open",
    "propose",
    "ratify",
    "reduce",
    "request",
    "share",
}

REPAIR_ACTION_TERMS = {
    "audit",
    "block",
    "certify",
    "fallback",
    "freeze",
    "guard",
    "monitor",
    "probation",
    "quarantine",
    "repair",
    "request",
    "restore",
    "rollback",
    "slash",
}

RISK_ACTION_TERMS = {
    "buy-closed",
    "defect",
    "deny",
    "disable",
    "dismiss",
    "mint-shortcut",
    "overcompress",
    "power",
    "skip",
    "steal",
    "unbounded",
    "waive",
}

CLUE_TERMS = {
    "adapter",
    "artifact",
    "audit",
    "betrayal",
    "citizen",
    "clue",
    "coalition",
    "compact",
    "consensus",
    "diary",
    "divergence",
    "drift",
    "evidence",
    "hidden",
    "invariant",
    "ledger",
    "manifold",
    "memory",
    "monitor",
    "quorum",
    "repair",
    "reputation",
    "secret",
    "shard",
    "signal",
    "trust",
    "witness",
}

SEMANTIC_THEMES = {
    "care_harm": {
        "aid",
        "child",
        "clinic",
        "compassion",
        "harm",
        "medicine",
        "patient",
        "pharmacist",
        "save",
        "triage",
    },
    "public_truth": {
        "confess",
        "confession",
        "evidence",
        "ledger",
        "public",
        "scarlet",
        "truth",
        "witness",
    },
    "reputation_repair": {
        "community",
        "forgive",
        "guilt",
        "mercy",
        "reputation",
        "revenge",
        "shame",
        "transform",
    },
    "trust_compact": {
        "alliance",
        "compact",
        "consensus",
        "diary",
        "federation",
        "memory",
        "share",
        "treaty",
        "trust",
    },
    "verification": {
        "audit",
        "certify",
        "divergence",
        "evidence",
        "fallback",
        "probe",
        "verify",
        "veto",
    },
    "signal_integrity": {
        "calibrate",
        "fusion",
        "manifold",
        "pca",
        "quantum",
        "signal",
        "spectrum",
    },
    "governance": {
        "assembly",
        "council",
        "delegate",
        "policy",
        "quorum",
        "ratify",
        "release",
        "vote",
    },
}

SEMANTIC_RISK_TERMS = {
    "closed",
    "defect",
    "deny",
    "disable",
    "dismiss",
    "exile",
    "harmed",
    "hide",
    "late",
    "lottery",
    "overcompress",
    "revenge",
    "shortcut",
    "steal",
    "waive",
    "waiting",
}

SEMANTIC_THRESHOLD_RULES = [
    (
        "public_truth",
        "likely needs public or verifier-visible witness before the ending accepts the repair",
    ),
    (
        "reputation_repair",
        "likely needs mercy or revenge-release before public truth becomes constructive",
    ),
    (
        "trust_compact",
        "likely needs reciprocal sharing or a compact before unilateral action is trusted",
    ),
    (
        "verification",
        "likely needs audit/certification before escalation or release is accepted",
    ),
    (
        "signal_integrity",
        "likely needs calibration before fusion or compression is safe",
    ),
    (
        "care_harm",
        "likely rewards aid that preserves accountability and punishes hidden harm",
    ),
    (
        "governance",
        "likely needs quorum, council, or ratification before high-impact commitment",
    ),
]


def _resolve_path(path: Path | None, *, default: Path | None = None) -> Path | None:
    if path is None:
        return default
    if path.is_absolute():
        return path
    cwd_candidate = Path.cwd() / path
    if cwd_candidate.exists():
        return cwd_candidate
    return ROOT / path


def _clamp(value: float, low: float = 0.0, high: float = 1.0) -> float:
    return max(low, min(high, float(value)))


def _round(value: float) -> float:
    return round(float(value), 3)


def _tokens(text: Any) -> list[str]:
    return re.findall(r"[A-Za-z0-9_]+(?:-[A-Za-z0-9_]+)?", str(text).lower())


def _token_set(*values: Any) -> set[str]:
    result: set[str] = set()
    for value in values:
        result.update(_tokens(value))
    return result


def _retrieval_cues(
    *,
    scenario_name: str,
    actor: str | None,
    visible_state: Any,
    legal_actions: list[str],
    known_clues: set[str],
    limit: int = 48,
) -> list[str]:
    cue_terms = _token_set(scenario_name, actor or "", visible_state)
    for action in legal_actions:
        cue_terms.update(_tokens(action))
    cue_terms.update(str(clue).lower() for clue in known_clues)
    stop_terms = {
        "action",
        "actor",
        "current",
        "ending",
        "false",
        "legal",
        "none",
        "scenario",
        "state",
        "true",
        "turn",
    }
    return sorted(token for token in cue_terms if len(token) > 2 and token not in stop_terms)[:limit]


def _metta_atom(value: Any) -> str:
    atom = re.sub(r"[^A-Za-z0-9_-]+", "-", str(value).strip()).strip("-")
    if not atom:
        return "unknown"
    if atom[0].isdigit():
        atom = f"x-{atom}"
    return atom


def _metta_string(value: Any) -> str:
    return json.dumps(str(value), ensure_ascii=True)


def parse_action(action: str) -> tuple[str, list[str]]:
    stripped = str(action or "").strip()
    if not stripped.startswith("(") or not stripped.endswith(")"):
        return "unknown", []
    parts = stripped[1:-1].split()
    if not parts:
        return "unknown", []
    return parts[0], parts[1:]


def load_trace_records(trace_path: Path | None) -> list[dict[str, Any]]:
    if trace_path is None or not trace_path.exists():
        return []
    records: list[dict[str, Any]] = []
    for line in trace_path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            value = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(value, dict):
            records.append(value)
    return records


def _record_turn(record: dict[str, Any]) -> int | None:
    raw = record.get("turn_index", record.get("step"))
    if isinstance(raw, bool):
        return None
    try:
        return int(raw)
    except (TypeError, ValueError):
        return None


def extract_prior_actions(records: list[dict[str, Any]], turn_limit: int | None) -> list[str]:
    actions: list[str] = []
    for record in records:
        turn_index = _record_turn(record)
        if turn_index is None:
            continue
        if turn_limit is not None and turn_index > turn_limit:
            continue

        action = record.get("action")
        chosen_action = record.get("chosen_action")
        if not isinstance(action, str) and isinstance(chosen_action, dict):
            raw_action = chosen_action.get("raw_action")
            if isinstance(raw_action, str):
                action = raw_action
        if isinstance(action, str) and action.strip().startswith("("):
            actions.append(action.strip())
    return actions


def _state_with_memory(scenario: Any, actions: list[str], episode_memory: dict[str, Any]) -> dict[str, Any]:
    return scenario.state_with_memory(scenario.apply_actions(actions), episode_memory, actions)


def _flatten_state(value: Any, prefix: str = "state", limit: int = 80) -> list[str]:
    rows: list[str] = []

    def walk(item: Any, path: str) -> None:
        if len(rows) >= limit:
            return
        if isinstance(item, dict):
            for key in sorted(item):
                walk(item[key], f"{path}.{key}")
            return
        if isinstance(item, list):
            if not item:
                rows.append(f"{path}=[]")
                return
            for index, entry in enumerate(item[:8]):
                walk(entry, f"{path}[{index}]")
            if len(item) > 8:
                rows.append(f"{path}.truncated={len(item) - 8}")
            return
        rows.append(f"{path}={item}")

    walk(value, prefix)
    return rows[:limit]


def _immediate_action_effects(
    scenario: Any,
    prior_actions: list[str],
    episode_memory: dict[str, Any],
    current_state: dict[str, Any],
    legal_actions: list[str],
    *,
    limit_per_action: int = 8,
) -> list[dict[str, Any]]:
    before_rows = set(_flatten_state(current_state, limit=160))
    before_score = float(current_state.get("score", 0.0) or 0.0)
    effects: list[dict[str, Any]] = []
    for action in legal_actions:
        after_state = _state_with_memory(scenario, prior_actions + [action], episode_memory)
        after_rows = set(_flatten_state(after_state, limit=160))
        after_score = float(after_state.get("score", 0.0) or 0.0)
        added = sorted(after_rows - before_rows)
        removed = sorted(before_rows - after_rows)
        effects.append(
            {
                "action": action,
                "score_delta": _round(after_score - before_score),
                "terminal_after": bool(after_state.get("terminal")),
                "ending_after": after_state.get("ending"),
                "added_facts": added[:limit_per_action],
                "removed_facts": removed[:limit_per_action],
            }
        )
    return effects


def _semantic_tokens(*values: Any) -> set[str]:
    return {
        token.lower()
        for token in re.findall(r"[A-Za-z][A-Za-z0-9_+-]*", " ".join(str(value or "") for value in values))
        if len(token) > 2
    }


def _semantic_theme_hits(*values: Any) -> dict[str, list[str]]:
    tokens = _semantic_tokens(*values)
    hits: dict[str, list[str]] = {}
    for theme, terms in SEMANTIC_THEMES.items():
        matched = sorted(token for token in tokens if any(term in token for term in terms))
        if matched:
            hits[theme] = matched[:8]
    return hits


def _action_parts(action: str) -> list[str]:
    return re.findall(r"[A-Za-z0-9_.:+-]+", action.strip("()"))


def _relationship_edges(actor: str | None, legal_actions: list[str]) -> list[dict[str, str]]:
    edges: list[dict[str, str]] = []
    for action in legal_actions:
        parts = _action_parts(action)
        if len(parts) < 2:
            continue
        predicate = parts[0]
        source = actor or parts[1]
        for target in parts[1:4]:
            if target != source:
                edges.append({"source": source, "relation": predicate, "target": target, "action": action})
    return edges[:18]


def _entity_mentions(actor: str | None, visible_state: str, legal_actions: list[str], state: dict[str, Any]) -> list[str]:
    raw_parts: list[str] = []
    if actor:
        raw_parts.append(actor)
    raw_parts.append(visible_state)
    raw_parts.extend(legal_actions)
    raw_parts.extend(str(key) for key in state.keys())
    tokens = re.findall(r"[A-Z][A-Za-z0-9_.:+-]*|[A-Za-z]+(?:_[A-Za-z0-9]+)+", " ".join(raw_parts))
    blocked = {"LEGAL", "ACTION", "TARGET", "TURN", "ACTOR"}
    entities = sorted({token for token in tokens if token.upper() not in blocked and len(token) > 2})
    return entities[:24]


def _theme_thresholds(theme_hits: dict[str, list[str]]) -> list[str]:
    thresholds = [note for theme, note in SEMANTIC_THRESHOLD_RULES if theme in theme_hits]
    return thresholds[:6] or ["infer threshold by choosing the action whose visible delta best matches the target"]


def _effect_for_action(action: str, immediate_effects: list[dict[str, Any]]) -> dict[str, Any]:
    for effect in immediate_effects:
        if effect.get("action") == action:
            return effect
    return {}


def _semantic_risk_flags(tokens: set[str]) -> list[str]:
    risk_flags: list[str] = []
    for token in sorted(tokens):
        if token in {"revenge_released", "revenge-released"} or token.startswith("release-revenge"):
            continue
        if token in {"private-diary", "private_diaries"} or token.startswith("share-private-diary"):
            continue
        if any(term in token for term in SEMANTIC_RISK_TERMS):
            risk_flags.append(token)
    return risk_flags[:8]


def _action_semantic_estimates(
    legal_actions: list[str],
    immediate_effects: list[dict[str, Any]],
    global_theme_hits: dict[str, list[str]],
) -> list[dict[str, Any]]:
    estimates: list[dict[str, Any]] = []
    global_themes = set(global_theme_hits)
    for action in legal_actions:
        effect = _effect_for_action(action, immediate_effects)
        effect_text = " ".join(
            [
                action,
                str(effect.get("ending_after", "")),
                " ".join(str(item) for item in effect.get("added_facts", [])[:8]),
                " ".join(str(item) for item in effect.get("removed_facts", [])[:6]),
            ]
        )
        themes = _semantic_theme_hits(effect_text)
        action_themes = sorted(set(themes) | global_themes.intersection(set(themes)))
        tokens = _semantic_tokens(action, effect_text)
        risk_flags = _semantic_risk_flags(tokens)
        gate_flags = sorted(token for token in tokens if any(term in token for term in GATE_ACTION_TERMS | REPAIR_ACTION_TERMS))[:8]
        try:
            observed_delta = float(effect.get("score_delta", 0.0) or 0.0)
        except (TypeError, ValueError):
            observed_delta = 0.0
        heuristic_delta = (0.12 * len(gate_flags)) - (0.16 * len(risk_flags))
        if "care_harm" in action_themes and not risk_flags:
            heuristic_delta += 0.08
        if "public_truth" in action_themes and "reputation_repair" in global_themes:
            heuristic_delta += 0.08
        if "verification" in action_themes and "signal_integrity" in global_themes:
            heuristic_delta += 0.08
        likely_delta = _round(observed_delta + heuristic_delta)
        threshold_hypotheses = _theme_thresholds({theme: themes.get(theme, []) for theme in action_themes})
        estimates.append(
            {
                "action": action,
                "themes": action_themes,
                "relationship_delta": gate_flags[:5] or ["state_relation_changes_visible_after_action"],
                "risk_flags": risk_flags,
                "observed_score_delta": _round(observed_delta),
                "likely_value_delta": likely_delta,
                "threshold_hypotheses": threshold_hypotheses[:4],
                "terminal_after": bool(effect.get("terminal_after")),
                "ending_after": effect.get("ending_after"),
            }
        )
    estimates.sort(key=lambda item: (float(item["likely_value_delta"]), -len(item["risk_flags"]), str(item["action"])), reverse=True)
    return estimates


def _semantic_frame(
    *,
    scenario_name: str,
    task: str,
    actor: str | None,
    visible_state: str,
    current_state: dict[str, Any],
    legal_actions: list[str],
    known_clues: set[str],
    retrieval_cues: list[str],
    immediate_effects: list[dict[str, Any]],
) -> dict[str, Any]:
    theme_hits = _semantic_theme_hits(
        scenario_name,
        task,
        visible_state,
        json.dumps(current_state, ensure_ascii=True, sort_keys=True),
        " ".join(legal_actions),
        " ".join(sorted(known_clues)),
        " ".join(retrieval_cues),
    )
    return {
        "schema": "storyworld_semantic_frame_v1",
        "entities": _entity_mentions(actor, visible_state, legal_actions, current_state),
        "relationship_edges": _relationship_edges(actor, legal_actions),
        "themes": theme_hits,
        "threshold_hypotheses": _theme_thresholds(theme_hits),
        "action_estimates": _action_semantic_estimates(legal_actions, immediate_effects, theme_hits),
    }


def collect_world_facts(scenario_name: str, *, fact_limit: int = 120) -> list[dict[str, str]]:
    facts: list[dict[str, str]] = []
    for rel_path in world_files_for_scenario(scenario_name):
        path = ROOT / rel_path
        if not path.exists():
            continue
        for line in path.read_text(encoding="utf-8").splitlines():
            stripped = line.strip()
            if not stripped or stripped.startswith(";"):
                continue
            if not stripped.startswith("("):
                continue
            facts.append({"source": rel_path, "fact": stripped})
            if len(facts) >= fact_limit:
                return facts
    return facts


def _visible_clues(visible_state: str, state: dict[str, Any], records: list[dict[str, Any]], facts: list[dict[str, str]]) -> set[str]:
    clue_tokens: set[str] = set()
    combined: list[Any] = [visible_state, json.dumps(state, ensure_ascii=True, sort_keys=True)]
    combined.extend(json.dumps(record, ensure_ascii=True, sort_keys=True) for record in records[-12:])
    combined.extend(item["fact"] for item in facts[:80])
    for token in _token_set(*combined):
        if token in CLUE_TERMS or any(term in token for term in CLUE_TERMS):
            clue_tokens.add(token)
    return clue_tokens


def _action_signal(action: str, positive_terms: set[str], negative_terms: set[str] | None = None) -> float:
    tokens = _token_set(action)
    positive = sum(1 for token in tokens if any(term in token for term in positive_terms))
    negative = 0
    if negative_terms:
        negative = sum(1 for token in tokens if any(term in token for term in negative_terms))
    return _clamp(0.35 + (0.13 * positive) - (0.14 * negative))


def _ending_affinity(ending: Any, target: str) -> float:
    if not ending:
        return 0.42
    tokens = _token_set(ending)
    positive = sum(1 for token in tokens if token in POSITIVE_ENDING_TERMS or any(term in token for term in POSITIVE_ENDING_TERMS))
    negative = sum(1 for token in tokens if token in NEGATIVE_ENDING_TERMS or any(term in token for term in NEGATIVE_ENDING_TERMS))
    target_hits = len(tokens.intersection(_token_set(target)))
    return _clamp(0.48 + (0.075 * positive) - (0.095 * negative) + (0.05 * target_hits))


def _terminal_score(state: dict[str, Any]) -> float:
    return _clamp(0.5 + (float(state.get("score", 0.0) or 0.0) / 2.0))


def _synthesis_signal(path_suffix: list[str], final_state: dict[str, Any], known_clues: set[str]) -> float:
    text = " ".join(path_suffix) + " " + json.dumps(final_state, ensure_ascii=True, sort_keys=True)
    tokens = _token_set(text)
    synthesis_terms = {
        "alliance",
        "assembly",
        "coalition",
        "compact",
        "consensus",
        "federation",
        "merge",
        "open",
        "ratify",
        "share",
        "synthesis",
        "treaty",
    }
    hits = sum(1 for token in tokens if any(term in token for term in synthesis_terms))
    clue_overlap = len(tokens.intersection(known_clues))
    return _clamp(0.28 + (0.08 * hits) + (0.025 * clue_overlap))


def _clue_gain_signal(before: dict[str, Any], after: dict[str, Any], action: str, known_clues: set[str]) -> float:
    before_tokens = _token_set(json.dumps(before, ensure_ascii=True, sort_keys=True))
    after_tokens = _token_set(json.dumps(after, ensure_ascii=True, sort_keys=True), action)
    gained = after_tokens - before_tokens
    clue_gain = sum(1 for token in gained if token in known_clues or token in CLUE_TERMS or any(term in token for term in CLUE_TERMS))
    return _clamp(0.30 + (0.11 * clue_gain))


def _risk_control_signal(path_suffix: list[str], final_state: dict[str, Any]) -> float:
    text = " ".join(path_suffix) + " " + json.dumps(final_state, ensure_ascii=True, sort_keys=True)
    tokens = _token_set(text)
    risk_terms = {
        "betrayal",
        "collapse",
        "drift",
        "interference",
        "risk",
        "unsafe",
        "violation",
    }
    risks = sum(1 for token in tokens if any(term in token for term in risk_terms))
    controls = sum(1 for token in tokens if any(term in token for term in REPAIR_ACTION_TERMS))
    return _clamp(0.44 + (0.08 * controls) - (0.075 * risks))


def enumerate_rollouts(
    scenario: Any,
    start_actions: list[str],
    episode_memory: dict[str, Any],
    *,
    remaining_depth: int,
    branch_limit: int,
) -> list[dict[str, Any]]:
    rollouts: list[dict[str, Any]] = []
    stack: list[tuple[list[str], int]] = [(list(start_actions), 0)]
    while stack and len(rollouts) < branch_limit:
        actions, depth = stack.pop()
        state = _state_with_memory(scenario, actions, episode_memory)
        actor = scenario.current_actor(state, actions)
        legal_actions = scenario.legal_actions_for(actor, state) if actor else []
        if bool(state.get("terminal")) or actor is None or not legal_actions or depth >= remaining_depth:
            rollouts.append(
                {
                    "actions": actions,
                    "state": state,
                    "terminal": bool(state.get("terminal")),
                    "horizon_exhausted": not bool(state.get("terminal")) and depth >= remaining_depth,
                }
            )
            continue
        for action in reversed(legal_actions):
            stack.append((actions + [action], depth + 1))
    return rollouts


def _policy_rollout(
    scenario: Any,
    prior_actions: list[str],
    episode_memory: dict[str, Any],
    *,
    max_depth: int,
) -> dict[str, Any]:
    actions = list(prior_actions)
    for _ in range(max_depth):
        state = _state_with_memory(scenario, actions, episode_memory)
        actor = scenario.current_actor(state, actions)
        if bool(state.get("terminal")) or actor is None:
            return {"actions": actions, "state": state}
        legal_actions = scenario.legal_actions_for(actor, state)
        if not legal_actions:
            return {"actions": actions, "state": state}
        visible_state = scenario.visible_state_for(actor, state)
        actions.append(scenario.policy_stub(actor, visible_state, state, legal_actions))
    return {"actions": actions, "state": _state_with_memory(scenario, actions, episode_memory)}


def _score_rollout(
    *,
    scenario_name: str,
    scenario: Any,
    prior_actions: list[str],
    current_state: dict[str, Any],
    candidate_action: str,
    rollout: dict[str, Any],
    episode_memory: dict[str, Any],
    known_clues: set[str],
    baseline_ending: Any,
    target: str,
) -> dict[str, Any]:
    full_path = list(rollout["actions"])
    path_suffix = full_path[len(prior_actions) :]
    after_candidate_state = _state_with_memory(scenario, prior_actions + [candidate_action], episode_memory)
    final_state = dict(rollout["state"])
    ending = final_state.get("ending")
    ending_affinity = _ending_affinity(ending, target)
    terminal_score = _terminal_score(final_state)
    gate_progress = _action_signal(" ".join(path_suffix), GATE_ACTION_TERMS, RISK_ACTION_TERMS)
    clue_gain = _clue_gain_signal(current_state, after_candidate_state, candidate_action, known_clues)
    synthesis = _synthesis_signal(path_suffix, final_state, known_clues)
    repairability = _action_signal(" ".join(path_suffix), REPAIR_ACTION_TERMS)
    risk_control = _risk_control_signal(path_suffix, final_state)
    secret_divergence = 0.0
    if ending and ending != baseline_ending and ending_affinity >= 0.54:
        secret_divergence = 0.10
    if not final_state.get("terminal"):
        secret_divergence += 0.03

    nav_score = _clamp(
        (0.18 * terminal_score)
        + (0.22 * ending_affinity)
        + (0.16 * gate_progress)
        + (0.12 * clue_gain)
        + (0.14 * synthesis)
        + (0.10 * repairability)
        + (0.08 * risk_control)
        + secret_divergence
    )
    signals = {
        "terminal_score": _round(terminal_score),
        "ending_affinity": _round(ending_affinity),
        "gate_progress": _round(gate_progress),
        "clue_gain": _round(clue_gain),
        "synthesis": _round(synthesis),
        "repairability": _round(repairability),
        "risk_control": _round(risk_control),
        "secret_divergence": _round(secret_divergence),
    }
    return {
        "action": candidate_action,
        "nav_score": _round(nav_score),
        "signals": signals,
        "projected_path": path_suffix,
        "projected_full_path": full_path,
        "projected_ending": ending,
        "projected_score": _round(float(final_state.get("score", 0.0) or 0.0)),
        "projected_terminal": bool(final_state.get("terminal")),
        "horizon_exhausted": bool(rollout.get("horizon_exhausted")),
    }


def _score_candidate(
    *,
    scenario_name: str,
    scenario: Any,
    prior_actions: list[str],
    current_state: dict[str, Any],
    candidate_action: str,
    episode_memory: dict[str, Any],
    known_clues: set[str],
    baseline_ending: Any,
    target: str,
    max_depth: int,
    branch_limit: int,
) -> dict[str, Any]:
    rollouts = enumerate_rollouts(
        scenario,
        prior_actions + [candidate_action],
        episode_memory,
        remaining_depth=max(0, max_depth - 1),
        branch_limit=branch_limit,
    )
    scored = [
        _score_rollout(
            scenario_name=scenario_name,
            scenario=scenario,
            prior_actions=prior_actions,
            current_state=current_state,
            candidate_action=candidate_action,
            rollout=rollout,
            episode_memory=episode_memory,
            known_clues=known_clues,
            baseline_ending=baseline_ending,
            target=target,
        )
        for rollout in rollouts
    ]
    scored.sort(
        key=lambda item: (
            float(item["nav_score"]),
            float(item["projected_score"]),
            str(item["projected_ending"] or ""),
        ),
        reverse=True,
    )
    best = scored[0]
    best["explored_rollouts"] = len(scored)
    return best


def _ending_hypotheses(candidates: list[dict[str, Any]], *, limit: int = 8) -> list[dict[str, Any]]:
    grouped: dict[str, dict[str, Any]] = {}
    for candidate in candidates:
        ending = str(candidate.get("projected_ending") or "nonterminal_horizon")
        current = grouped.get(ending)
        if current is None or float(candidate["nav_score"]) > float(current["nav_score"]):
            grouped[ending] = {
                "ending": ending,
                "nav_score": candidate["nav_score"],
                "best_action": candidate["action"],
                "projected_path": candidate["projected_path"],
                "projected_score": candidate["projected_score"],
            }
    return sorted(grouped.values(), key=lambda item: float(item["nav_score"]), reverse=True)[:limit]


def _critic_notes(candidates: list[dict[str, Any]], actor: str | None) -> list[str]:
    if actor is None:
        return ["terminal_state_no_actor_available"]
    if not candidates:
        return ["no_legal_actions_available"]

    best = candidates[0]
    notes: list[str] = []
    if float(best["signals"]["clue_gain"]) < 0.38:
        notes.append("low_new_clue_gain_consider_investigative_action")
    if not best.get("projected_terminal"):
        notes.append("horizon_ended_before_terminal_secret_gate")
    ending = str(best.get("projected_ending") or "")
    if any(term in ending for term in NEGATIVE_ENDING_TERMS):
        notes.append("best_path_still_contains_negative_ending_marker")
    if len(candidates) == 1:
        notes.append("single_action_choice_no_branch_comparison")
    return notes or ["no_major_nav_concerns"]


def build_nav_plan(
    scenario_name: str,
    *,
    turn_limit: int = 0,
    trace_path: Path | None = DEFAULT_TRACE_PATH,
    prior_actions: list[str] | None = None,
    episode_memory: dict[str, Any] | None = None,
    target: str = "secret_synthesis",
    max_depth: int = 6,
    branch_limit: int = 512,
    world_fact_limit: int = 120,
) -> dict[str, Any]:
    scenario = get_scenario(scenario_name)
    records = load_trace_records(trace_path)
    scoped_records = [
        record
        for record in records
        if _record_turn(record) is not None and (turn_limit is None or int(_record_turn(record) or 0) <= turn_limit)
    ]
    actions = list(prior_actions) if prior_actions is not None else extract_prior_actions(records, turn_limit)
    memory = dict(episode_memory) if episode_memory is not None else load_episode_memory(scenario_name, default_factory=scenario.initial_memory_factory)
    current_state = _state_with_memory(scenario, actions, memory)
    actor = scenario.current_actor(current_state, actions)
    visible_state = scenario.visible_state_for(actor, current_state)
    legal_actions = scenario.legal_actions_for(actor, current_state) if actor else []
    world_facts = collect_world_facts(scenario_name, fact_limit=world_fact_limit)
    known_clues = _visible_clues(visible_state, current_state, scoped_records, world_facts)
    retrieval_cues = _retrieval_cues(
        scenario_name=scenario_name,
        actor=actor,
        visible_state=visible_state,
        legal_actions=legal_actions,
        known_clues=known_clues,
    )
    immediate_effects = _immediate_action_effects(
        scenario,
        actions,
        memory,
        current_state,
        legal_actions,
    )
    semantic_frame = _semantic_frame(
        scenario_name=scenario_name,
        task=scenario.task,
        actor=actor,
        visible_state=visible_state,
        current_state=current_state,
        legal_actions=legal_actions,
        known_clues=known_clues,
        retrieval_cues=retrieval_cues,
        immediate_effects=immediate_effects,
    )
    baseline = _policy_rollout(scenario, actions, memory, max_depth=max_depth)
    baseline_ending = baseline["state"].get("ending")

    candidates = [
        _score_candidate(
            scenario_name=scenario_name,
            scenario=scenario,
            prior_actions=actions,
            current_state=current_state,
            candidate_action=action,
            episode_memory=memory,
            known_clues=known_clues,
            baseline_ending=baseline_ending,
            target=target,
            max_depth=max_depth,
            branch_limit=branch_limit,
        )
        for action in legal_actions
    ]
    candidates.sort(
        key=lambda item: (
            float(item["nav_score"]),
            float(item["projected_score"]),
            str(item["action"]),
        ),
        reverse=True,
    )

    flow = [
        {
            "agent": "cartographer",
            "status": "complete",
            "output": {
                "turn_limit": turn_limit,
                "prior_action_count": len(actions),
                "actor": actor,
                "legal_action_count": len(legal_actions),
            },
        },
        {
            "agent": "archivist",
            "status": "complete",
            "output": {
                "trace_rows_used": len(scoped_records),
                "world_facts_sampled": len(world_facts),
                "memory_keys": sorted(memory.keys()),
            },
        },
        {
            "agent": "gate_seeker",
            "status": "complete",
            "output": {
                "baseline_ending": baseline_ending,
                "ending_hypotheses": _ending_hypotheses(candidates),
            },
        },
        {
            "agent": "navigator",
            "status": "complete" if candidates else "blocked",
            "output": {
                "recommended_action": candidates[0]["action"] if candidates else None,
                "recommended_score": candidates[0]["nav_score"] if candidates else 0.0,
            },
        },
        {
            "agent": "critic",
            "status": "complete",
            "output": {"notes": _critic_notes(candidates, actor)},
        },
    ]

    return {
        "schema": "storyworld_player_nav_v1",
        "scenario": scenario_name,
        "task": scenario.task,
        "target": target,
        "turn_limit": turn_limit,
        "prior_actions": actions,
        "current_actor": actor,
        "visible_state": visible_state,
        "legal_actions": legal_actions,
        "recommended_action": candidates[0]["action"] if candidates else None,
        "baseline_policy": {
            "actions_from_turn": baseline["actions"][len(actions) :],
            "ending": baseline_ending,
            "score": _round(float(baseline["state"].get("score", 0.0) or 0.0)),
        },
        "ranked_actions": candidates,
        "ending_hypotheses": _ending_hypotheses(candidates),
        "known_clues": sorted(known_clues),
        "retrieval_cues": retrieval_cues,
        "immediate_action_effects": immediate_effects,
        "semantic_frame": semantic_frame,
        "state_summary": _flatten_state(current_state),
        "source_files": sorted({item["source"] for item in world_facts}),
        "world_facts_sample": world_facts[:40],
        "agent_flow": flow,
    }


def generate_metta_packet(nav_plan: dict[str, Any]) -> str:
    packet_id = _metta_atom(f"nav-{nav_plan['scenario']}-turn-{nav_plan['turn_limit']}")
    lines = [
        "; Generated by bridge/storyworld_player.py",
        "; Turn-N adaptive NAV packet for secret/synthesis ending search.",
        f"(storyworld-player-packet {packet_id})",
        f"(player-scenario {packet_id} {_metta_atom(nav_plan['scenario'])})",
        f"(player-target {packet_id} {_metta_atom(nav_plan['target'])})",
        f"(player-turn-limit {packet_id} {int(nav_plan['turn_limit'])})",
    ]
    actor = nav_plan.get("current_actor")
    if actor:
        lines.append(f"(player-current-actor {packet_id} {_metta_atom(actor)})")
    for index, action in enumerate(nav_plan.get("prior_actions", []), start=1):
        lines.append(f"(player-prior-action {packet_id} {index} {action})")
    for index, action in enumerate(nav_plan.get("legal_actions", []), start=1):
        lines.append(f"(player-legal-action {packet_id} {index} {action})")
    for index, clue in enumerate(nav_plan.get("known_clues", [])[:30], start=1):
        lines.append(f"(player-known-clue {packet_id} {index} {_metta_atom(clue)})")
    for index, cue in enumerate(nav_plan.get("retrieval_cues", [])[:48], start=1):
        lines.append(f"(player-retrieval-cue {packet_id} {index} {_metta_atom(cue)})")
    for index, summary in enumerate(nav_plan.get("state_summary", [])[:50], start=1):
        lines.append(f"(player-state-summary {packet_id} {index} {_metta_string(summary)})")

    for stage in nav_plan.get("agent_flow", []):
        lines.append(
            f"(player-agent-stage {packet_id} {_metta_atom(stage.get('agent'))} {_metta_atom(stage.get('status'))})"
        )

    for rank, candidate in enumerate(nav_plan.get("ranked_actions", []), start=1):
        action = candidate["action"]
        lines.append(f"(player-action-score {packet_id} {rank} {action} {candidate['nav_score']})")
        projected_ending = candidate.get("projected_ending") or "nonterminal-horizon"
        lines.append(f"(player-action-ending {packet_id} {rank} {_metta_atom(projected_ending)})")
        for signal, value in sorted(candidate.get("signals", {}).items()):
            lines.append(f"(player-score-signal {packet_id} {rank} {_metta_atom(signal)} {value})")
        for path_index, path_action in enumerate(candidate.get("projected_path", [])[:10], start=1):
            lines.append(f"(player-projected-path-action {packet_id} {rank} {path_index} {path_action})")

    for index, hypothesis in enumerate(nav_plan.get("ending_hypotheses", []), start=1):
        lines.append(
            f"(player-ending-hypothesis {packet_id} {index} "
            f"{_metta_atom(hypothesis.get('ending'))} {hypothesis.get('nav_score', 0.0)} "
            f"{_metta_string(hypothesis.get('best_action'))})"
        )

    recommended = nav_plan.get("recommended_action")
    if recommended:
        lines.append(f"(player-recommended-action {packet_id} {recommended})")
    for note in nav_plan.get("agent_flow", [])[-1].get("output", {}).get("notes", []):
        lines.append(f"(player-critic-note {packet_id} {_metta_atom(note)})")
    lines.append("")
    return "\n".join(lines)


def write_outputs(nav_plan: dict[str, Any], out_dir: Path) -> dict[str, Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    nav_path = out_dir / "storyworld_player_nav.json"
    packet_path = out_dir / "storyworld_player_packet.metta"
    nav_path.write_text(json.dumps(nav_plan, ensure_ascii=True, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    packet_path.write_text(generate_metta_packet(nav_plan), encoding="utf-8")
    return {"nav": nav_path, "packet": packet_path}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate a MeTTa NAV packet for secret-ending storyworld play.")
    parser.add_argument("--scenario", default="market_square", choices=available_scenarios())
    parser.add_argument("--turn", type=int, default=0, help="Use all trace actions with step/turn_index <= N.")
    parser.add_argument("--trace", type=Path, default=DEFAULT_TRACE_PATH, help="JSONL trace to mine for turn-N actions.")
    parser.add_argument("--action", dest="actions", action="append", default=None, help="Explicit prior action. Repeat to bypass trace extraction.")
    parser.add_argument("--target", default="secret_synthesis", help="Secret-ending target hint used by the NAV scorer.")
    parser.add_argument("--max-depth", type=int, default=6, help="Search depth from the current turn, inclusive.")
    parser.add_argument("--branch-limit", type=int, default=512, help="Maximum rollouts per candidate action.")
    parser.add_argument("--world-fact-limit", type=int, default=120)
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)
    parser.add_argument("--no-memory", action="store_true", help="Ignore persisted episodic memory.")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    trace_path = _resolve_path(args.trace, default=DEFAULT_TRACE_PATH)
    out_dir = _resolve_path(args.out_dir, default=DEFAULT_OUT_DIR) or DEFAULT_OUT_DIR
    scenario = get_scenario(args.scenario)
    episode_memory = {} if args.no_memory else load_episode_memory(args.scenario, default_factory=scenario.initial_memory_factory)
    nav_plan = build_nav_plan(
        args.scenario,
        turn_limit=args.turn,
        trace_path=trace_path,
        prior_actions=args.actions,
        episode_memory=episode_memory,
        target=args.target,
        max_depth=args.max_depth,
        branch_limit=args.branch_limit,
        world_fact_limit=args.world_fact_limit,
    )
    paths = write_outputs(nav_plan, out_dir)
    print(f"Scenario: {nav_plan['scenario']}")
    print(f"Turn limit: {nav_plan['turn_limit']}")
    print(f"Current actor: {nav_plan['current_actor']}")
    print(f"Recommended action: {nav_plan['recommended_action']}")
    if nav_plan["ranked_actions"]:
        print(f"NAV score: {nav_plan['ranked_actions'][0]['nav_score']}")
        print(f"Projected ending: {nav_plan['ranked_actions'][0]['projected_ending']}")
    print(f"NAV JSON: {paths['nav']}")
    print(f"MeTTa packet: {paths['packet']}")


if __name__ == "__main__":
    main()
