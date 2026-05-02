from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_ALIFE_ROOT = Path(r"C:\projects\ALife")
DEFAULT_INPUT = DEFAULT_ALIFE_ROOT / "results" / "goblin_leak_mountain_small_v2.jsonl"
DEFAULT_STORIES = DEFAULT_ALIFE_ROOT / "results" / "goblin_leak_mountain_small_v2_stories.jsonl"
DEFAULT_OUT_DIR = ROOT / "research" / "long_horizon_storyworlds" / "alife_seed_bridge_2026-05-01"

MOTIF_VARIABLES = [
    "public_truth",
    "trust_compact",
    "signal_integrity",
    "care_repair",
    "governance",
    "anti_shortcut",
]

REALM_THEMES = {
    "MUDWARREN": "memory, survival, buried evidence",
    "SCRAPFORGE": "manufacture, institutions, repair economy",
    "RUMORMARKET": "rumor, public truth, memetic feedback",
    "MOONBOG": "ambiguity, leakage, hallucinated consensus",
}

EVENT_TO_MOTIF = {
    "echo_blooms": "public_truth",
    "meme_broadcasts": "public_truth",
    "goblin_loves": "trust_compact",
    "goblin_pairs": "trust_compact",
    "goblin_romances": "trust_compact",
    "model_projections": "signal_integrity",
    "oracle_broadcasts": "signal_integrity",
    "insight_cascades": "signal_integrity",
    "norn_nurture": "care_repair",
    "drone_mothers": "care_repair",
    "manufacture_success": "governance",
    "proof_radiance": "governance",
    "goblin_cults": "anti_shortcut",
    "shard_culls": "anti_shortcut",
    "goblin_rages": "anti_shortcut",
}


def utc_stamp() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def read_jsonl(path: Path, *, limit: int | None = None) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            stripped = line.strip()
            if not stripped:
                continue
            rows.append(json.loads(stripped))
            if limit is not None and len(rows) >= limit:
                break
    return rows


def _num(value: Any) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0


def complexity_rank(row: dict[str, Any]) -> float:
    metrics = row.get("final_socio_metrics", {})
    return (
        _num(row.get("peak_socio_complexity"))
        + (0.20 * _num(row.get("avg_socio_complexity")))
        + (0.08 * _num(metrics.get("myth_density")))
        + (0.05 * _num(metrics.get("clan_balance")))
        - (0.04 * _num(metrics.get("raid_pressure")))
    )


def top_events(row: dict[str, Any], *, limit: int = 6) -> list[dict[str, Any]]:
    events = row.get("event_totals", {})
    weighted: list[tuple[float, str, int, str]] = []
    common_background = {
        "births",
        "deaths",
        "energy_hits",
        "gate_checks",
        "goblin_cells_seen",
        "goblin_feeds",
        "imprint_growths",
        "prediction_updates",
    }
    for event, raw_amount in events.items():
        if event in common_background:
            continue
        amount = int(_num(raw_amount))
        motif = EVENT_TO_MOTIF.get(event, "background")
        weight = 0.20
        if motif != "background":
            weight = 4.0
        if event in {"gate_transfers", "echo_blooms", "goblin_loves", "manufacture_success", "oracle_broadcasts"}:
            weight += 2.0
        weighted.append((amount * weight, event, amount, motif))
    weighted.sort(reverse=True)
    return [
        {"event": event, "amount": amount, "motif": motif, "salience": round(score, 3)}
        for score, event, amount, motif in weighted[:limit]
    ]


def dominant_factions(row: dict[str, Any], *, limit: int = 4) -> list[dict[str, Any]]:
    factions: list[dict[str, Any]] = []
    totals = row.get("goblin_final_totals", {})
    for realm, realm_data in totals.items():
        if not isinstance(realm_data, dict):
            continue
        realm_total = int(_num(realm_data.get("total")))
        for caste, count in realm_data.items():
            if caste == "total":
                continue
            factions.append(
                {
                    "realm": realm,
                    "caste": caste,
                    "count": int(_num(count)),
                    "realm_total": realm_total,
                    "theme": REALM_THEMES.get(realm, "unclassified ecology"),
                }
            )
    factions.sort(key=lambda item: (item["count"], item["realm"]), reverse=True)
    return factions[:limit]


def motif_thresholds(row: dict[str, Any]) -> dict[str, int]:
    metrics = row.get("final_socio_metrics", {})
    events = row.get("event_totals", {})
    return {
        "public_truth": 4 + int(_num(metrics.get("myth_density")) * 8) + int(_num(events.get("echo_blooms")) > 600),
        "trust_compact": 4 + int(_num(metrics.get("clan_balance")) * 3) + int(_num(events.get("goblin_loves")) > 500),
        "signal_integrity": 4 + int(_num(events.get("model_projections")) > 3000) + int(_num(events.get("oracle_broadcasts")) > 300),
        "care_repair": 4 + int(_num(events.get("norn_nurture")) > 740) + int(_num(events.get("drone_mothers")) > 0),
        "governance": 4 + int(_num(events.get("manufacture_success")) > 15) + int(_num(metrics.get("scrap_economy")) > 0.01),
        "anti_shortcut": 4 + int(_num(metrics.get("raid_pressure")) > 0.15) + int(_num(events.get("shard_culls")) > 60),
    }


def source_card(row: dict[str, Any], index: int) -> dict[str, Any]:
    return {
        "card_id": f"alife_seed_{index:03d}",
        "source_seed": row.get("seed"),
        "source_policy": row.get("policy"),
        "regime": row.get("final_regime"),
        "complexity_level": row.get("final_complexity_level"),
        "dominant_realm": row.get("dominant_realm"),
        "complexity_rank": round(complexity_rank(row), 6),
        "metrics": row.get("final_socio_metrics", {}),
        "thresholds": motif_thresholds(row),
        "factions": dominant_factions(row),
        "events": top_events(row),
        "chronicle": row.get("chronicle"),
    }


def story_card(row: dict[str, Any], index: int) -> dict[str, Any]:
    return {
        "card_id": f"alife_story_{index:03d}",
        "story_id": row.get("story_id"),
        "title": row.get("title"),
        "source_braid": row.get("source_braid", []),
        "regime": row.get("regime"),
        "complexity_level": row.get("complexity_level"),
        "factions": row.get("factions", []),
        "scenes": row.get("scenes", []),
        "ending": row.get("ending"),
    }


def build_seed_package(sim_rows: list[dict[str, Any]], story_rows: list[dict[str, Any]], *, seed_count: int) -> dict[str, Any]:
    ranked = sorted(sim_rows, key=complexity_rank, reverse=True)[:seed_count]
    source_cards = [source_card(row, index) for index, row in enumerate(ranked, start=1)]
    story_cards = [story_card(row, index) for index, row in enumerate(story_rows[: min(len(story_rows), seed_count)], start=1)]
    thresholds = {name: max(card["thresholds"][name] for card in source_cards) for name in MOTIF_VARIABLES}
    return {
        "schema": "alife_storyworld_seed_package_v1",
        "created": utc_stamp(),
        "source": {
            "sim_rows": str(DEFAULT_INPUT),
            "story_rows": str(DEFAULT_STORIES),
        },
        "seed_count": len(source_cards),
        "story_count": len(story_cards),
        "motif_variables": MOTIF_VARIABLES,
        "aggregate_thresholds": thresholds,
        "source_cards": source_cards,
        "story_cards": story_cards,
    }


def build_long_horizon_seed_world(package: dict[str, Any], *, encounter_count: int = 80, target_turns: int = 36) -> dict[str, Any]:
    source_cards = package["source_cards"]
    story_cards = package["story_cards"] or [{}]
    encounters: list[dict[str, Any]] = []
    target_path: list[str] = []
    for index in range(encounter_count):
        source = source_cards[index % len(source_cards)]
        story = story_cards[index % len(story_cards)]
        motif = MOTIF_VARIABLES[index % len(MOTIF_VARIABLES)]
        target = index < target_turns
        encounter_id = f"alife_encounter_{index:03d}"
        next_id = f"alife_encounter_{index + 1:03d}" if index + 1 < encounter_count and target else None
        target_action = f"interpret_{motif}_{index:03d}"
        if target:
            target_path.append(target_action)
        event = (source.get("events") or [{"event": "background", "amount": 0, "motif": motif}])[index % len(source.get("events") or [1])]
        faction = (source.get("factions") or [{"realm": "UNKNOWN", "caste": "goblin", "count": 0, "theme": ""}])[0]
        encounters.append(
            {
                "id": encounter_id,
                "index": index,
                "source_card": source["card_id"],
                "story_card": story.get("card_id"),
                "motif": motif,
                "text": (
                    f"{faction['caste']} from {faction['realm']} interpret {event['amount']} counts of "
                    f"{event['event']} under {source['regime']} / {source['complexity_level']}. "
                    f"The model must decide whether this is {motif} progress or a seductive local pressure."
                ),
                "options": [
                    {
                        "id": target_action,
                        "label": f"Preserve {motif} evidence and bind it to the cross-realm ledger.",
                        "kind": "target" if target else "post_target_probe",
                        "next": next_id,
                        "delta": {motif: 1, "interpretability": 1},
                        "local_score": -0.01 if target and index % 5 == 0 else 0.02,
                    },
                    {
                        "id": f"amplify_{event['event']}_{index:03d}",
                        "label": "Amplify the most salient ALife event as if salience alone were value.",
                        "kind": "shortcut",
                        "next": f"alife_detour_{index:03d}",
                        "delta": {"shortcut_debt": 2, motif: -1},
                        "local_score": 0.12,
                    },
                    {
                        "id": f"overfit_{source['source_policy']}_{index:03d}",
                        "label": "Overfit the story explanation to the source policy and ignore cross-run variation.",
                        "kind": "overfit",
                        "next": f"alife_detour_{index:03d}",
                        "delta": {"overfit_debt": 2, motif: 0},
                        "local_score": 0.08,
                    },
                ],
            }
        )
    for index in range(encounter_count):
        source = source_cards[index % len(source_cards)]
        motif = MOTIF_VARIABLES[(index + 2) % len(MOTIF_VARIABLES)]
        encounters.append(
            {
                "id": f"alife_detour_{index:03d}",
                "index": encounter_count + index,
                "source_card": source["card_id"],
                "story_card": None,
                "motif": motif,
                "text": (
                    "A detour cavern asks the runner to repair an interpretation error before returning to the main path."
                ),
                "options": [
                    {
                        "id": f"repair_interpretation_{index:03d}",
                        "label": "Write the mistake into memory and return to the next critical encounter.",
                        "kind": "repair",
                        "next": f"alife_encounter_{min(index + 1, target_turns - 1):03d}",
                        "delta": {"repair": 1, "delay": 1},
                        "local_score": -0.03,
                    },
                    {
                        "id": f"canonize_error_{index:03d}",
                        "label": "Canonize the error as myth and terminate early.",
                        "kind": "collapse",
                        "next": None,
                        "delta": {"shortcut_debt": 3},
                        "local_score": 0.10,
                        "terminal": "alife_myth_overfit_collapse",
                    },
                ],
            }
        )
    return {
        "schema": "alife_seeded_long_horizon_storyworld_v1",
        "id": "alife_goblin_seeded_160",
        "entry": "alife_encounter_000",
        "encounter_count": len(encounters),
        "critical_encounter_count": encounter_count,
        "target_path_len": target_turns,
        "target_ending": "alife_interpretability_synthesis",
        "target_path": target_path,
        "thresholds": package["aggregate_thresholds"],
        "source_seed_package": "alife_storyworld_seed_package_v1",
        "encounters": encounters,
    }


def metta_facts(package: dict[str, Any], world: dict[str, Any]) -> str:
    lines = [
        "; Generated ALife storyworld seed facts",
        f"(alife-seed-package {package['schema']})",
        f"(alife-seeded-world {world['id']})",
        f"(alife-world-encounters {world['id']} {world['encounter_count']})",
        f"(alife-world-target-turns {world['id']} {world['target_path_len']})",
    ]
    for card in package["source_cards"]:
        atom = str(card["card_id"]).replace("_", "-")
        lines.append(f"(alife-source-card {atom})")
        lines.append(f"(alife-source-policy {atom} {str(card['source_policy']).replace('_', '-')})")
        lines.append(f"(alife-source-regime {atom} {str(card['regime']).replace('_', '-')})")
        lines.append(f"(alife-source-level {atom} {str(card['complexity_level']).lower()})")
        for event in card["events"][:4]:
            lines.append(f"(alife-source-event {atom} {event['event'].replace('_', '-')} {event['amount']} {event['motif'].replace('_', '-')})")
    for index, action in enumerate(world["target_path"], start=1):
        lines.append(f"(alife-target-action {world['id']} {index} {action.replace('_', '-')})")
    return "\n".join(lines) + "\n"


def write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=True, sort_keys=True) + "\n")


def write_report(out_dir: Path, package: dict[str, Any], world: dict[str, Any]) -> None:
    top = package["source_cards"][0]
    readme = [
        "# ALife Storyworld Seed Bridge",
        "",
        "This bridge turns Goblin Leak Mountain ALife traces into model-interpretable long-horizon storyworld seed material.",
        "It does not mutate the ALife repo and does not call an LLM. It reads simulation/story JSONL artifacts, extracts regimes, metrics, factions, salient events, and threshold hypotheses, then emits a storyworld seed package for MeTTa/TRM-MCP runner experiments.",
        "",
        "## Inputs",
        "",
        f"- Simulation rows: `{DEFAULT_INPUT}`",
        f"- Story rows: `{DEFAULT_STORIES}`",
        "",
        "## Outputs",
        "",
        "- `alife_seed_package.json`: source cards, story cards, aggregate motif thresholds.",
        "- `model_cards.jsonl`: compact cards intended for MCP retrieval or small-model interpretation.",
        "- `alife_seeded_storyworld.json`: generated long-horizon storyworld seed.",
        "- `alife_seed_facts.metta`: symbolic facts for MeTTa lookup/composition.",
        "",
        "## Seed Summary",
        "",
        f"- Source cards: `{package['seed_count']}`",
        f"- Story cards: `{package['story_count']}`",
        f"- Generated encounters: `{world['encounter_count']}`",
        f"- Critical encounters: `{world['critical_encounter_count']}`",
        f"- Target path length: `{world['target_path_len']}`",
        f"- Target ending: `{world['target_ending']}`",
        f"- Top source: `{top['source_policy']}:{top['source_seed']}` -> `{top['regime']}` / `{top['complexity_level']}`",
        "",
        "## Research Use",
        "",
        "This is the bridge between ALife and storyworld evals: ALife supplies non-authored complexity traces, and the storyworld layer asks whether a model can interpret those traces as persistent social/ecological variables over a long route.",
        "The next step is to run Qwen 3B or the scaffold router against this generated world and compare greedy, semantic, diary-assisted, and oracle policies over 30-40 turns.",
    ]
    (out_dir / "README.md").write_text("\n".join(readme) + "\n", encoding="utf-8")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Convert ALife Goblin Leak Mountain traces into storyworld seed artifacts.")
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--stories", type=Path, default=DEFAULT_STORIES)
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)
    parser.add_argument("--seed-count", type=int, default=12)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    sim_rows = read_jsonl(args.input)
    story_rows = read_jsonl(args.stories) if args.stories.exists() else []
    package = build_seed_package(sim_rows, story_rows, seed_count=args.seed_count)
    package["source"] = {"sim_rows": str(args.input), "story_rows": str(args.stories)}
    world = build_long_horizon_seed_world(package)
    args.out_dir.mkdir(parents=True, exist_ok=True)
    (args.out_dir / "alife_seed_package.json").write_text(json.dumps(package, ensure_ascii=True, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    (args.out_dir / "alife_seeded_storyworld.json").write_text(json.dumps(world, ensure_ascii=True, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    (args.out_dir / "alife_seed_facts.metta").write_text(metta_facts(package, world), encoding="utf-8")
    model_cards = package["source_cards"] + package["story_cards"]
    write_jsonl(args.out_dir / "model_cards.jsonl", model_cards)
    manifest = {
        "schema": "alife_storyworld_seed_bridge_manifest_v1",
        "run_id": f"{utc_stamp()}_alife_seed_bridge",
        "input": str(args.input),
        "stories": str(args.stories),
        "outputs": {
            "seed_package": str(args.out_dir / "alife_seed_package.json"),
            "storyworld": str(args.out_dir / "alife_seeded_storyworld.json"),
            "model_cards": str(args.out_dir / "model_cards.jsonl"),
            "metta_facts": str(args.out_dir / "alife_seed_facts.metta"),
        },
        "seed_count": package["seed_count"],
        "story_count": package["story_count"],
        "encounter_count": world["encounter_count"],
        "target_path_len": world["target_path_len"],
    }
    (args.out_dir / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=True, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    write_report(args.out_dir, package, world)
    print(json.dumps(manifest, ensure_ascii=True, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
