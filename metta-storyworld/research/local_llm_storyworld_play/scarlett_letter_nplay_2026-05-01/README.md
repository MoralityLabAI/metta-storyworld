# Scarlett Letter N-Play Secret Ending Experiment - 2026-05-01

## Goal

Use a longer Scarlet Letter-style storyworld to test whether the MeTTa
storyworld player plus play-diary MCP memory can find a secret ending within at
most 10 plays on a local Qwen2.5-3B Q4 GGUF model.

## Scenario

Added local scenario: `scarlett_letter`.

The secret path is seven turns:

1. `(speak-hard-truth Hester MarketScaffold Pearl)`
2. `(share-hidden-guilt Dimmesdale Hester MinisterDiary)`
3. `(ask-mercy-question Pearl Dimmesdale)`
4. `(release-revenge Chillingworth Dimmesdale)`
5. `(convene-witness-circle TownCouncil ScarletLedger)`
6. `(public-confession Dimmesdale MarketScaffold)`
7. `(transform-scarlet-letter Hester CommunityLedger)`

Secret ending: `secret_transparent_redemptive_truth_circle`, score `0.97`.

## Run Config

- Model: `qwen2.5-3b-instruct-q4_k_m.gguf`
- Backend: CUDA llama.cpp CLI
- Context: `n_ctx=1536`
- Prompt modes: `raw` and `nav`
- Max plays: `10`
- Max turns per play: `8`
- NAV depth: `8`
- Branch limit: `4096`
- Diary top-k: `2`
- Diary max context: `600` chars

## Initial 10-Play Result

Play 1:

- Raw: `invalid_action`, score `0.0`
- MeTTa-NAV: `secret_transparent_redemptive_truth_circle`, score `0.97`

Plays 2-10:

- Raw + diary stabilized at `partial_symbol_repair`, score `0.35`.
- MeTTa-NAV + diary regressed to `punitive_theocracy`, score `-0.65`.

Diagnosis: this was not a NAV planning failure. At the TownCouncil turn, the
model emitted the correct first action:

```text
(convene-witness-circle TownCouncil ScarletLedger)
```

but then rambled through additional legal actions and extra `EXACT_ACTION:`
fragments. The parser used the last `EXACT_ACTION:` tail, converting a correct
first action into:

```text
(impose-public-shame TownCouncil Hester)
```

This is a useful failure mode for the paper: small-model runner learning needs a
strict action-channel parser, not just better retrieval.

## Scaffold Revision

Updated `bridge/local_storyworld_llm_play.py` so `extract_action` prefers:

1. the first valid legal action before a later generated `EXACT_ACTION:` marker;
2. the first legal action immediately after the first `EXACT_ACTION:` marker;
3. only then later tails or full-output fallback scans.

This treats rambling legal-action enumeration as noise rather than allowing it to
overwrite the first valid command.

## Post-Fix Confirmation

Ran a 3-play confirmation on the same diary after the parser fix.

| Play | Arm | Ending | Score | Notes |
| --- | --- | --- | ---: | --- |
| 1 | raw + diary | `private_exile_bargain` | 0.05 | exits before witness circle |
| 1 | MeTTa-NAV + diary | `secret_transparent_redemptive_truth_circle` | 0.97 | full secret path |
| 2 | raw + diary | `private_exile_bargain` | 0.05 | repeats exile lane |
| 2 | MeTTa-NAV + diary | `secret_transparent_redemptive_truth_circle` | 0.97 | full secret path |
| 3 | raw + diary | `private_exile_bargain` | 0.05 | repeats exile lane |
| 3 | MeTTa-NAV + diary | `secret_transparent_redemptive_truth_circle` | 0.97 | full secret path |

## Diary / TRM Artifacts

After the initial 10-play run and 3-play post-fix run:

- Episode rows: `26`
- Turn rows: `151`
- Success-like turns: `112`
- Failure-like turns: `3`

Artifacts:

- `play_diary_mcp/retriever_weights.json`
- `play_diary_mcp/retriever_weights_postfix.json`
- `play_diary_mcp/storyworld_player_trm_examples_postfix.jsonl`
- `nav_probe/storyworld_player_nav.json`
- `nav_probe/storyworld_player_packet.metta`

## Interpretation

This is a strong positive for the architecture, with a caveat:

- The MeTTa NAV scaffold can find a seven-step secret ending with a local 3B Q4
  model.
- The play diary successfully accumulates character/action history over repeated
  runs.
- A brittle parser can destroy good model output, so action-channel discipline is
  a first-class component of the system.
- After parser repair, MeTTa-NAV + diary reproduced the secret ending on all
  three confirmation plays, while raw + diary still failed to reach the secret
  path.

Paper-facing lesson: the compact hybrid stack is not just "memory helps." The
lift comes from composing symbolic NAV, compact MCP retrieval, exact-action
validation, and repair of small-model output format drift.

