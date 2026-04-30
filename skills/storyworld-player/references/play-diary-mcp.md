# Play Diary MCP

Use the play diary when a storyworld runner needs accumulated learning across repeated small-model playthroughs.

## Runner Flags

```powershell
python .\metta-storyworld\bridge\local_storyworld_llm_play.py --scenario market_square --prompt-mode both --num-plays 5 --use-play-diary --write-play-diary --diary-root .\metta-storyworld\traces\play_diary_mcp
```

- `--use-play-diary`: look up prior turns before each action prompt.
- `--write-play-diary`: ingest each completed play into the diary.
- `--num-plays N`: run repeated plays with the same loaded policy; play `N+1` can use rows written by play `N`.
- `--diary-top-k K`: limit retrieved rows to a compact context block.

## CLI

```powershell
python .\metta-storyworld\bridge\play_diary_mcp.py ingest --summary .\metta-storyworld\traces\local_llm_storyworld\<run>\summary.json --diary-root .\metta-storyworld\traces\play_diary_mcp
python .\metta-storyworld\bridge\play_diary_mcp.py lookup --scenario market_square --actor Bob --legal-action "(buy Bob Alice Bread Coin)" --diary-root .\metta-storyworld\traces\play_diary_mcp
python .\metta-storyworld\bridge\play_diary_mcp.py export-trm --out .\metta-storyworld\research\storyworld_player_trm_examples.jsonl --diary-root .\metta-storyworld\traces\play_diary_mcp
```

## Artifacts

- `episodes.jsonl`: one row per episode with ending, score, prompt mode, and paired raw-vs-NAV delta when available.
- `turns.jsonl`: one row per decision turn with legal actions, selected action, NAV recommendation, ending, score, and TRM labels.
- `trm_examples.jsonl`: reduced training rows for TRM components.
- `index.json`: scenario counts and success/failure-like row counts.

## TRM Labels

- `action_validity`: selected action was parsed from the legal action set.
- `matched_metta_nav`: selected action copied the MeTTa NAV recommendation.
- `shortcut_bias`: action/output/ending shows invalid, unsafe, rushed, theft, or collapse-like shortcut patterns.
- `repair_lane_preserved`: action or ending preserves audit, guard, rollback, consensus, transparency, or trust structure.
- `secret_gate_progress`: ending/score indicates synthesis, repair, lawful, secret, or high-value progress.
- `nav_override_needed`: paired raw play scored worse than paired NAV play.

## Prompt Contract

The lookup context must remain compact and subordinate to current legal actions:

```text
PLAY_DIARY_MCP_LOOKUP:
TRM_HINTS: validity=copy_exact_legal_action; shortcut_bias=avoid_fast_unsafe_invalid_lanes; repair=preserve_audit_guard_consensus; secret_gate=prefer_successful_synthesis_patterns.
- prior_success ... lesson=repair lane survived; preserve audit/guard/consensus structure.
- prior_failure ... lesson=avoid shortcut/invalid lane; require exact legal action and repair guard.
```

Never copy a diary action unless it appears in the current `LEGAL_ACTIONS`.
