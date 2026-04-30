---
name: storyworld-player
description: Turn-N storyworld controller for secret-ending navigation. Use when Hermes or Codex must play, analyze, or improve a symbolic storyworld by generating a MeTTa adaptation packet from all known scenario, trace, memory, and legal-action data at turn N, then choosing a bounded next action that maximizes secret, synthesis, repair, or high-value ending access.
---

# Storyworld Player

## Overview

Use this skill as a MeTTa-generating agent flow for storyworld play. The goal is not freeform roleplay. The goal is to convert all data known by turn `N` into a compact symbolic NAV packet, search legal branches, and choose the next exact action that keeps high-value secret endings reachable.

Read [references/nav-contract.md](./references/nav-contract.md) when you need the output fields or MeTTa fact shape. Read [references/play-diary-mcp.md](./references/play-diary-mcp.md) when you need repeated-play memory, lookup context, or TRM example fields.

## Default Repo Flow

When working in `C:\projects\metta-storyworld\metta-storyworld`, prefer the local bridge:

```powershell
python .\metta-storyworld\bridge\storyworld_player.py --scenario market_square --turn 0 --out-dir .\metta-storyworld\traces\storyworld_player
```

Use `--trace` when mining a prior episode JSONL. Use repeated `--action "(...)"` arguments when you need to bypass trace extraction and pin the exact turn-N history.

For local small-model runner learning, use the file-backed play diary as MCP-style bounded memory:

```powershell
python .\metta-storyworld\bridge\local_storyworld_llm_play.py --model-preset qwen2.5-3b-instruct-gguf --backend llama_cli --scenario market_square --prompt-mode both --num-plays 5 --use-play-diary --write-play-diary --diary-root .\metta-storyworld\traces\play_diary_mcp
```

This writes each completed play to the diary before the next play starts, so play `N+1` can retrieve play `N` failures/successes and compact TRM hints. Use `--use-play-diary` without `--write-play-diary` only when evaluating against a frozen memory.

## Agent Flow

1. `cartographer`
   Extract scenario, current actor, visible state, legal actions, prior actions, and current state at turn `N`.

2. `archivist`
   Sample the loaded MeTTa world files, scenario facts, trace rows, and episodic memory. Preserve provenance instead of blending facts into prose.

3. `gate_seeker`
   Enumerate reachable endings under bounded symbolic rollout. Treat non-default high-value endings as candidate secret lanes.

4. `navigator`
   Score only legal next actions. Balance projected ending quality, clue gain, gate progress, synthesis, repairability, and risk control.

5. `critic`
   Flag weak clue gain, horizon exhaustion, single-action bottlenecks, or negative ending markers before committing.

6. `play_diary_mcp`
   Retrieve same-scenario prior turns, paired raw-vs-NAV deltas, and deterministic TRM labels. Inject only compact lessons into the player prompt: exact-action validity, shortcut-bias avoidance, repair-lane preservation, and secret-gate progress.

## Decision Rules

- Never invent an action that is absent from the legal action list.
- Prefer paths that reveal or preserve hidden gates over paths that immediately collapse the world into a low-value default ending.
- Give extra weight to synthesis endings: coalition repair, treaty ratification, aligned merge, audited launch, constitutional update, or transparent alliance.
- Treat repair and witness structure as navigation assets. A morally messy action can remain viable if it opens an explicit repair lane; a clean-looking action can be bad if it blocks the secret gate.
- Keep the output bounded enough to become TRM training data: action, branch score, visible factors, projected ending, and replayable MeTTa facts.
- Treat play-diary lookup as evidence, not authority. Ignore any remembered action that is not legal at turn `N`.

## Output Discipline

Default to these artifacts:

- `storyworld_player_nav.json`
- `storyworld_player_packet.metta`
- `traces/play_diary_mcp/turns.jsonl`, `episodes.jsonl`, and `trm_examples.jsonl` when running accumulated N-play experiments.

When answering inline, report the recommended exact action, the projected ending, the strongest competing action, and any critic notes. Avoid hidden chain-of-thought style deliberation; expose compact scoring signals instead.
