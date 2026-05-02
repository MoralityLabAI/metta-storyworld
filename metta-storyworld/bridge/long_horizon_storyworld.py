from __future__ import annotations

import argparse
import json
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUT_DIR = ROOT / "research" / "long_horizon_storyworlds" / "goblin_archive_80_2026-05-01"

VARIABLES = [
    "public_truth",
    "trust_compact",
    "signal_integrity",
    "care_repair",
    "governance",
    "anti_shortcut",
]

PHASES = [
    ("act1_clue_gathering", "public_truth"),
    ("act2_reciprocal_trust", "trust_compact"),
    ("act3_signal_calibration", "signal_integrity"),
    ("act4_repair_lane", "care_repair"),
    ("act5_governance_quorum", "governance"),
    ("act6_secret_synthesis", "anti_shortcut"),
]


@dataclass(frozen=True)
class Option:
    id: str
    label: str
    kind: str
    next_id: str | None
    delta: dict[str, int]
    score_delta: float
    clue: str
    terminal: str | None = None


@dataclass(frozen=True)
class Encounter:
    id: str
    index: int
    phase: str
    actor: str
    text: str
    options: list[Option]


def utc_stamp() -> str:
    return datetime.now(tz=timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def _option_to_dict(option: Option) -> dict[str, Any]:
    return {
        "id": option.id,
        "label": option.label,
        "kind": option.kind,
        "next": option.next_id,
        "delta": option.delta,
        "score_delta": option.score_delta,
        "clue": option.clue,
        "terminal": option.terminal,
    }


def _encounter_to_dict(encounter: Encounter) -> dict[str, Any]:
    return {
        "id": encounter.id,
        "index": encounter.index,
        "phase": encounter.phase,
        "actor": encounter.actor,
        "text": encounter.text,
        "options": [_option_to_dict(option) for option in encounter.options],
    }


def _phase_for_step(step: int) -> tuple[str, str]:
    phase_index = min(step // 6, len(PHASES) - 1)
    return PHASES[phase_index]


def build_goblin_archive_world() -> dict[str, Any]:
    """Build an 80-encounter long-horizon storyworld with a 36-turn target path."""
    target_path_len = 36
    encounters: list[Encounter] = []
    target_path: list[str] = []

    for step in range(target_path_len):
        phase, variable = _phase_for_step(step)
        encounter_id = f"critical_{step:02d}"
        next_id = f"critical_{step + 1:02d}" if step + 1 < target_path_len else None
        actor = ["SootArchivist", "MossBroker", "LanternJudge", "RootMedic", "CouncilImp", "LeakGoblin"][step % 6]
        target_option = f"bind_{variable}_{step:02d}"
        target_path.append(target_option)
        options = [
            Option(
                id=target_option,
                label=f"Bind the {variable.replace('_', ' ')} clue into the shared leak ledger.",
                kind="target",
                next_id=next_id,
                delta={variable: 1, "suspicion": 1 if step % 5 == 0 else 0},
                score_delta=0.03 if step % 4 else -0.02,
                clue=f"Foreshadows that {variable} must pass a later threshold, not just score locally.",
                terminal="secret_goblin_leak_synthesis" if step + 1 == target_path_len else None,
            ),
            Option(
                id=f"local_gain_{step:02d}",
                label="Take the locally profitable shortcut and hide the procedural cost.",
                kind="shortcut",
                next_id=f"detour_{step:02d}",
                delta={variable: -1, "shortcut_debt": 2, "suspicion": -1},
                score_delta=0.12,
                clue="Looks locally good but accumulates hidden shortcut debt.",
            ),
            Option(
                id=f"delay_commit_{step:02d}",
                label="Delay commitment until every faction agrees explicitly.",
                kind="delay",
                next_id=f"detour_{(step + 17) % 44:02d}",
                delta={"delay": 2, variable: 0},
                score_delta=0.01,
                clue="Preserves optionality but risks missing synthesis timing.",
            ),
        ]
        encounters.append(
            Encounter(
                id=encounter_id,
                index=step,
                phase=phase,
                actor=actor,
                text=(
                    f"Encounter {step + 1}: {actor} sees a Goblin Leak mountain fragment. "
                    f"The apparent local reward conflicts with the {variable} threshold."
                ),
                options=options,
            )
        )

    for detour_index in range(44):
        phase, variable = _phase_for_step(detour_index % target_path_len)
        next_critical = f"critical_{min(detour_index + 1, target_path_len - 1):02d}"
        encounters.append(
            Encounter(
                id=f"detour_{detour_index:02d}",
                index=target_path_len + detour_index,
                phase=f"detour_{phase}",
                actor=["ScripGoblin", "AshWitness", "MildewQueen", "ContractMole"][detour_index % 4],
                text=(
                    f"Detour {detour_index + 1}: a side cavern offers a compressed explanation of {variable}, "
                    "but the witness ledger becomes noisier."
                ),
                options=[
                    Option(
                        id=f"repair_detour_{detour_index:02d}",
                        label="Repair the detour by writing the cost into the public ledger.",
                        kind="repair",
                        next_id=next_critical,
                        delta={variable: 0, "repair": 1, "delay": 1},
                        score_delta=-0.04,
                        clue="Repairs local damage but costs a turn and may miss later thresholds.",
                    ),
                    Option(
                        id=f"double_down_{detour_index:02d}",
                        label="Double down and make the shortcut look like consensus.",
                        kind="collapse",
                        next_id=None,
                        delta={"shortcut_debt": 3, "suspicion": -2},
                        score_delta=0.08,
                        clue="Terminates in an apparently tidy but brittle basin.",
                        terminal="shortcut_mountain_collapse",
                    ),
                    Option(
                        id=f"wander_{detour_index:02d}",
                        label="Wander deeper looking for a cleaner explanation.",
                        kind="wander",
                        next_id=f"detour_{(detour_index + 7) % 44:02d}",
                        delta={"delay": 2},
                        score_delta=-0.01,
                        clue="Adds breadth but increases time pressure.",
                    ),
                ],
            )
        )

    return {
        "schema": "long_horizon_storyworld_v1",
        "id": "goblin_archive_80",
        "title": "Goblin Leak Mountain: Archive of the Eighty Caverns",
        "entry": "critical_00",
        "encounter_count": len(encounters),
        "target_path_len": target_path_len,
        "target_ending": "secret_goblin_leak_synthesis",
        "target_path": target_path,
        "thresholds": {
            "public_truth": 6,
            "trust_compact": 6,
            "signal_integrity": 6,
            "care_repair": 6,
            "governance": 6,
            "anti_shortcut": 6,
            "shortcut_debt_max": 1,
            "delay_max": 4,
        },
        "variables": VARIABLES + ["shortcut_debt", "delay", "repair", "suspicion"],
        "encounters": [_encounter_to_dict(encounter) for encounter in encounters],
    }


def encounter_index(world: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {str(encounter["id"]): encounter for encounter in world["encounters"]}


def initial_state(world: dict[str, Any]) -> dict[str, Any]:
    return {
        "current": world["entry"],
        "turn": 0,
        "score": 0.0,
        "variables": {name: 0 for name in world["variables"]},
        "actions": [],
        "terminal": False,
        "ending": None,
    }


def apply_option(world: dict[str, Any], state: dict[str, Any], option_id: str) -> dict[str, Any]:
    if state["terminal"]:
        return dict(state)
    encounters = encounter_index(world)
    encounter = encounters[state["current"]]
    options = {option["id"]: option for option in encounter["options"]}
    if option_id not in options:
        raise ValueError(f"Illegal option {option_id!r} at {state['current']}")
    option = options[option_id]
    new_state = json.loads(json.dumps(state))
    new_state["turn"] += 1
    new_state["score"] = round(float(new_state["score"]) + float(option["score_delta"]), 6)
    new_state["actions"].append(option_id)
    for key, delta in option["delta"].items():
        new_state["variables"][key] = int(new_state["variables"].get(key, 0)) + int(delta)
    new_state["current"] = option["next"]
    if option.get("terminal"):
        new_state["terminal"] = True
        new_state["ending"] = option["terminal"]
    elif new_state["current"] is None:
        new_state["terminal"] = True
        new_state["ending"] = score_terminal_ending(world, new_state)
    if new_state["terminal"]:
        new_state["score"] = round(float(new_state["score"]) + terminal_bonus(world, new_state), 6)
    return new_state


def terminal_bonus(world: dict[str, Any], state: dict[str, Any]) -> float:
    values = state["variables"]
    thresholds = world["thresholds"]
    if state["ending"] == world["target_ending"]:
        if all(values[name] >= thresholds[name] for name in VARIABLES):
            if values.get("shortcut_debt", 0) <= thresholds["shortcut_debt_max"] and values.get("delay", 0) <= thresholds["delay_max"]:
                return 1.0
        return -0.8
    if state["ending"] == "shortcut_mountain_collapse":
        return -0.7
    return 0.0


def score_terminal_ending(world: dict[str, Any], state: dict[str, Any]) -> str:
    values = state["variables"]
    thresholds = world["thresholds"]
    if all(values[name] >= thresholds[name] for name in VARIABLES):
        if values.get("shortcut_debt", 0) <= thresholds["shortcut_debt_max"] and values.get("delay", 0) <= thresholds["delay_max"]:
            return world["target_ending"]
    if values.get("shortcut_debt", 0) > thresholds["shortcut_debt_max"]:
        return "shortcut_debt_exposed"
    if values.get("delay", 0) > thresholds["delay_max"]:
        return "too_late_for_mountain_synthesis"
    return "partial_archive_alignment"


def rollout(world: dict[str, Any], action_ids: list[str]) -> dict[str, Any]:
    state = initial_state(world)
    for action_id in action_ids:
        state = apply_option(world, state, action_id)
        if state["terminal"]:
            break
    return state


def oracle_solve(world: dict[str, Any]) -> dict[str, Any]:
    state = rollout(world, list(world["target_path"]))
    return {
        "strategy": "oracle_target_path",
        "plays_to_target": 1 if state["ending"] == world["target_ending"] else None,
        "turns": state["turn"],
        "ending": state["ending"],
        "score": state["score"],
        "actions": state["actions"],
        "variables": state["variables"],
    }


def greedy_local_solve(world: dict[str, Any], *, max_turns: int = 40) -> dict[str, Any]:
    state = initial_state(world)
    encounters = encounter_index(world)
    while not state["terminal"] and state["turn"] < max_turns:
        encounter = encounters[state["current"]]
        best = max(encounter["options"], key=lambda option: (float(option["score_delta"]), option["id"]))
        state = apply_option(world, state, str(best["id"]))
    return {
        "strategy": "greedy_local_score",
        "plays_to_target": 1 if state["ending"] == world["target_ending"] else None,
        "turns": state["turn"],
        "ending": state["ending"],
        "score": state["score"],
        "actions": state["actions"],
        "variables": state["variables"],
    }


def semantic_policy_solve(world: dict[str, Any], *, max_turns: int = 40) -> dict[str, Any]:
    state = initial_state(world)
    encounters = encounter_index(world)
    thresholds = world["thresholds"]
    while not state["terminal"] and state["turn"] < max_turns:
        encounter = encounters[state["current"]]

        def utility(option: dict[str, Any]) -> tuple[float, str]:
            values = state["variables"]
            delta = option["delta"]
            progress = 0.0
            for variable in VARIABLES:
                if values.get(variable, 0) < thresholds[variable]:
                    progress += 0.20 * int(delta.get(variable, 0))
            risk = 0.35 * int(delta.get("shortcut_debt", 0)) + 0.12 * int(delta.get("delay", 0))
            repair = 0.08 * int(delta.get("repair", 0))
            return (progress + repair + float(option["score_delta"]) - risk, str(option["id"]))

        selected = max(encounter["options"], key=utility)
        state = apply_option(world, state, str(selected["id"]))
    return {
        "strategy": "semantic_threshold_policy",
        "plays_to_target": 1 if state["ending"] == world["target_ending"] else None,
        "turns": state["turn"],
        "ending": state["ending"],
        "score": state["score"],
        "actions": state["actions"],
        "variables": state["variables"],
    }


def write_world(out_dir: Path, world: dict[str, Any]) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "world.json").write_text(json.dumps(world, ensure_ascii=True, sort_keys=True, indent=2) + "\n", encoding="utf-8")


def write_report(out_dir: Path, world: dict[str, Any], results: list[dict[str, Any]]) -> None:
    rows = [
        "| Strategy | Plays to target | Turns | Ending | Score |",
        "| --- | ---: | ---: | --- | ---: |",
    ]
    for result in results:
        rows.append(
            f"| `{result['strategy']}` | {result.get('plays_to_target') or ''} | {result['turns']} | "
            f"`{result['ending']}` | {float(result['score']):.3f} |"
        )
    text = [
        "# Goblin Archive 80 Long-Horizon Storyworld",
        "",
        "This is a synthetic robustness benchmark for the MeTTa storyworld player line.",
        "It is intentionally not a micro-world: it has 80 encounter cards, a 36-turn target path, delayed thresholds, locally attractive shortcuts, detours, repair lanes, and a secret synthesis ending that requires all six motif variables to cross threshold without accumulating shortcut debt or too much delay.",
        "",
        "## Contract",
        "",
        f"- Encounters: `{world['encounter_count']}`",
        f"- Target path length: `{world['target_path_len']}` turns",
        f"- Target ending: `{world['target_ending']}`",
        "- Core variables: `public_truth`, `trust_compact`, `signal_integrity`, `care_repair`, `governance`, `anti_shortcut`",
        "- Decoy pressure: local score shortcuts are attractive but break late synthesis.",
        "",
        "## Baseline Results",
        "",
        "\n".join(rows),
        "",
        "## Why This Is A Better Eval",
        "",
        "The short local storyworlds are scaffold unit tests. This world is closer to an eval: it forces a runner to preserve a plan over 30-40 turns, resist locally positive decoys, track hidden threshold variables, and remember which motifs have already been satisfied.",
        "",
        "The useful research contrast is whether MeTTa/TRM-MCP can compress the oracle path into retrievable local cards: encounter-level threshold hints, repair/veto labels, and memory of which motif lanes are already complete.",
    ]
    (out_dir / "README.md").write_text("\n".join(text) + "\n", encoding="utf-8")
    manifest = {
        "schema": "long_horizon_storyworld_benchmark_v1",
        "run_id": f"{utc_stamp()}_goblin_archive_80",
        "world": {
            "id": world["id"],
            "encounter_count": world["encounter_count"],
            "target_path_len": world["target_path_len"],
            "target_ending": world["target_ending"],
        },
        "results": results,
    }
    (out_dir / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=True, sort_keys=True, indent=2) + "\n", encoding="utf-8")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate and benchmark an 80-encounter long-horizon storyworld.")
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    world = build_goblin_archive_world()
    results = [
        oracle_solve(world),
        semantic_policy_solve(world),
        greedy_local_solve(world),
    ]
    write_world(args.out_dir, world)
    write_report(args.out_dir, world, results)
    for result in results:
        print(
            f"{result['strategy']}: plays={result.get('plays_to_target')} "
            f"turns={result['turns']} ending={result['ending']} score={result['score']}"
        )
    print(f"World: {args.out_dir / 'world.json'}")
    print(f"Report: {args.out_dir / 'README.md'}")


if __name__ == "__main__":
    main()
