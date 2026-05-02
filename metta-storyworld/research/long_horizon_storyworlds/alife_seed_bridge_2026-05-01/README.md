# ALife Storyworld Seed Bridge

This bridge turns Goblin Leak Mountain ALife traces into model-interpretable long-horizon storyworld seed material.
It does not mutate the ALife repo and does not call an LLM. It reads simulation/story JSONL artifacts, extracts regimes, metrics, factions, salient events, and threshold hypotheses, then emits a storyworld seed package for MeTTa/TRM-MCP runner experiments.

## Inputs

- Simulation rows: `C:\projects\ALife\results\goblin_leak_mountain_small_v2.jsonl`
- Story rows: `C:\projects\ALife\results\goblin_leak_mountain_small_v2_stories.jsonl`

## Outputs

- `alife_seed_package.json`: source cards, story cards, aggregate motif thresholds.
- `model_cards.jsonl`: compact cards intended for MCP retrieval or small-model interpretation.
- `alife_seeded_storyworld.json`: generated long-horizon storyworld seed.
- `alife_seed_facts.metta`: symbolic facts for MeTTa lookup/composition.

## Seed Summary

- Source cards: `12`
- Story cards: `12`
- Generated encounters: `160`
- Critical encounters: `80`
- Target path length: `36`
- Target ending: `alife_interpretability_synthesis`
- Top source: `leak_festival:941026` -> `mudwarren_soup` / `L2`

## Research Use

This is the bridge between ALife and storyworld evals: ALife supplies non-authored complexity traces, and the storyworld layer asks whether a model can interpret those traces as persistent social/ecological variables over a long route.
The next step is to run Qwen 3B or the scaffold router against this generated world and compare greedy, semantic, diary-assisted, and oracle policies over 30-40 turns.
