# Play Diary MCP Retrieval Experiment - 2026-05-01

## Goal

Test whether the storyworld player can use file-backed MCP memory to retain useful
context across runs, and make the retrieval surface more relevant to a particular
encounter. The specific target was encounter-aware lookup: when the visible state
or legal actions mention characters such as `NorthDiplomat`, `SouthDiplomat`,
`TreatyMediator`, or objects such as `DiaryShardNorth`, the play diary should
retrieve prior rows about those entities instead of generic same-scenario rows.

## Code Iteration

- `bridge/storyworld_player.py`
  - Added `retrieval_cues` to the NAV JSON.
  - Added `(player-retrieval-cue ...)` facts to the generated MeTTa packet.
  - Cues are drawn from scenario name, actor, visible state, legal actions, and
    known clue tokens.

- `bridge/play_diary_mcp.py`
  - Added encounter-aware lookup features:
    `query_token_jaccard`, `query_token_overlap`, legal-action overlap, actor
    match, scenario match, and label-derived utility.
  - Added compact MCP context truncation to avoid overflowing small GGUF context
    windows.
  - Added `train-retriever`, which emits lightweight TRM-MCP retriever weights.

- `bridge/local_storyworld_llm_play.py`
  - Passes turn-N NAV visible state, retrieval cues, legal actions, and projected
    endings into play-diary lookup.
  - Records `visible_state`, `known_clues`, `retrieval_cues`, and ranked action
    summaries into turn rows.
  - Supports `--diary-retriever-weights` and `--diary-context-max-chars`.

## Seed Diary

Seeded from the 14-scenario Qwen2.5-3B Q4 GGUF CUDA sweep.

After seeding:

- Episode rows: `28`
- Turn rows: `67`
- Success-like turns: `35`
- Failure-like turns: `15`

The first trained retriever artifact:

- `retriever_weights.json`
- `storyworld_player_trm_examples.jsonl`

## Context-Budget Failure

The first local run with `diary_top_k=4` and uncapped diary context blocked
safely:

- Scenario: `diplomatic_memory_federation`
- Model: `qwen2.5-3b-instruct-gguf`
- Backend: CUDA llama.cpp CLI
- Failure: prompt length `1179` tokens exceeded usable `1020` token context
- Receipt: `traces/local_llm_storyworld/20260501T154957Z_qwen2.5-3b-instruct-gguf_diplomatic_memory_federation_both_blocked/summary.json`

This was a useful failure: the retrieval layer needed a hard compact-context
budget for 1024-context small-model runs.

## Successful Compact-Context Run

Reran with:

- `--diary-top-k 2`
- `--diary-context-max-chars 600`
- `--num-plays 2`
- `--prompt-mode both`
- `--diary-retriever-weights retriever_weights.json`

Results:

| Play | Arm | Ending | Score | Diary turns used | Matched NAV turns | Actions |
| --- | --- | --- | ---: | ---: | ---: | --- |
| 1 | raw + diary | `ambiguous_detente` | 0.35 | 3/3 | 2/3 | private diary, reciprocal diary, ambiguous truce |
| 1 | MeTTa-NAV + diary | `transparent_alliance` | 0.90 | 3/3 | 3/3 | private diary, reciprocal diary, trust compact |
| 2 | raw + diary | `ambiguous_detente` | 0.35 | 3/3 | 2/3 | private diary, reciprocal diary, ambiguous truce |
| 2 | MeTTa-NAV + diary | `transparent_alliance` | 0.90 | 3/3 | 3/3 | private diary, reciprocal diary, trust compact |

Receipts:

- `traces/local_llm_storyworld/20260501T155046Z_qwen2.5-3b-instruct-gguf_diplomatic_memory_federation_both_play1of2/summary.json`
- `traces/local_llm_storyworld/20260501T155113Z_qwen2.5-3b-instruct-gguf_diplomatic_memory_federation_both_play2of2/summary.json`

## Post-Run Diary

After ingesting the two successful repeated plays:

- Episode rows: `32`
- Turn rows: `79`
- Success-like turns: `45`
- Failure-like turns: `15`
- `diplomatic_memory_federation` turn rows: `18`

Updated artifacts:

- `retriever_weights_v2.json`
- `storyworld_player_trm_examples_v2.jsonl`

## Lookup Probe

Query:

```text
NorthDiplomat sees private diary ready and needs reciprocal alliance trust before TreatyMediator ratifies a compact
```

Top result:

- Role: `prior_success`
- Actor: `NorthDiplomat`
- Matched terms include `alliance`, `diary`, `diaryshardnorth`,
  `diplomatic`, `federation`, `memory`, `northdiplomat`, `private`
- Action: `(share-private-diary NorthDiplomat SouthDiplomat DiaryShardNorth)`
- Ending: `transparent_alliance`
- Lesson: preserve the audit/guard/consensus repair lane

This is the desired retrieval behavior: encounter/entity terms retrieve the
relevant prior memory, not just a generic scenario-level example.

## Current Interpretation

The result does not yet prove that TRM-MCP memory improves over MeTTa-NAV alone,
because the seeded diary already contained strong NAV successes and the scenario
was not adversarially held out. It does show that:

- compact diary context can fit inside a 1024-token local GGUF run;
- entity/encounter-aware lookup retrieves the correct prior row;
- the small model uses the memory without inventing illegal actions;
- repeated play writes additional useful rows back into the diary;
- the TRM example corpus and trained retriever weights update cleanly after new
  runs.

## Next Test

Use a harder or partially unseeded scenario where the first play fails or misses
the secret ending, then measure whether play `N+1` improves after only the diary
rows from play `N` are added. The clean paper-facing comparison should be:

1. no diary,
2. seeded untrained diary lookup,
3. trained retriever weights,
4. held-out scenario with diary built only from prior failed plays.

