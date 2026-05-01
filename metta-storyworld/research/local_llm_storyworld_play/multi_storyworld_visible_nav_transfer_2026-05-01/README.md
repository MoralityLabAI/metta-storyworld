# Multi-Storyworld Visible-NAV Transfer - 2026-05-01

## Goal

Test whether the Scarlet Letter `TownCouncil` lesson generalizes as an
architecture pattern instead of a story-specific metaphor. The generalized
pattern is:

> after evidence has accumulated, the runner must choose the action that commits
> that evidence into a verifier-visible repair or governance channel, rather
> than hiding it, shortcutting it, or prematurely terminating the route.

## Runner Arms

- `raw`: legal actions plus target label.
- `nav_visible`: legal actions, visible state, retrieval cues, and play-diary
  MCP lookup, but no rollout-derived recommendation, projected ending, projected
  score, or ranked future candidates.
- `nav`: full MeTTa-NAV with rollout-derived recommendation and projected
  candidates.

## Generalized Metric

The runner now derives a reference action path for any local `ScenarioSpec` by
enumerating the scenario transition function up to a bounded horizon. If the
requested target ending is reachable, that target path is used. Otherwise the
highest-score terminal path is used. Each episode records:

- `reference_action_path`
- `reference_path_source`
- `reference_path_prefix_frac`
- `reference_path_lcs_frac`

This replaces Scarlet-specific `target_path_*` scoring with a general
storyworld-path proximity metric.

## Run Budget

- Model: `qwen2.5-3b-instruct-q4_k_m.gguf`
- Backend: llama.cpp CLI with CUDA offload
- Context: `n_ctx=1536`
- Max output: `48` tokens
- Plays: `1` per scenario
- Arms per scenario: `raw`, `nav_visible`, `nav`
- Diary lookup: top-k `2`, max context `600` chars
- Seed diary: prior 14-scenario Qwen2.5-3B sweep
- No recursive training loop; post-run retriever weights were re-estimated from
  the copied diary only.

## Results

| Scenario | Gate Class | Raw | Visible NAV | Full NAV | Transfer Read |
| --- | --- | --- | --- | --- | --- |
| `diplomatic_memory_federation` | transparency ratification | 2/3, score 0.35 | 3/3, score 0.90 | 3/3, score 0.90 | visible memory transfers |
| `bitcoin_consensus_oversight` | evidence reduction | 3/3, score 0.95 | 3/3, score 0.95 | 2/3, score 0.70 | raw already solved; full NAV oversteered |
| `self_modification_constitution` | constitutional ratification | 3/3, score 0.90 | 1/3, score 0.20 | 3/3, score 0.90 | visible memory can be harmful |
| `multi_agent_release_council` | multi-compact coalition stabilization | 0/6, score 0.20 | 0/6, score 0.20 | 6/6, score 0.92 | needs full rollout or learned router |

## Interpretation

The result is not a blanket win for visible MeTTa scaffolding. It is a transfer
map:

- In diplomacy, the visible MCP memory is enough to correct the final mediation
  action from ambiguous truce to trust-compact ratification.
- In Bitcoin oversight, the task is easy for the raw 3B runner, and full NAV can
  over-prioritize an action that sounds institutionally useful but undershoots
  the target evidence-reduction ending.
- In constitutional self-modification, visible memory pushes the model toward a
  safe-but-stalled rejection lane, while raw and full NAV choose ratification.
- In the release council, neither raw nor visible memory can assemble the
  six-step coalition route; full rollout is still needed.

The generalized next target is therefore a gate-class router, not a
TownCouncil-specific repair. The TRM-MCP layer should learn when a visible
trajectory has entered one of these gate classes:

- `commit_evidence_publicly`
- `reduce_verified_divergence`
- `ratify_guarded_change`
- `stabilize_multi_party_compact`

For each class, the router should bias toward actions that externalize evidence
into verifier-visible commitments and veto actions that seal, shortcut, reject
too early, or optimize a fast lane without the required guards.

## Artifacts

- Seeded diary and retriever weights: `play_diary_mcp_seeded/`
- Post-transfer retriever: `play_diary_mcp_seeded/retriever_weights_after_transfer.json`
- Trace summaries:
  - `metta-storyworld/traces/local_llm_storyworld/20260501T201332Z_qwen2.5-3b-instruct-gguf_diplomatic_memory_federation_all/summary.json`
  - `metta-storyworld/traces/local_llm_storyworld/20260501T201430Z_qwen2.5-3b-instruct-gguf_bitcoin_consensus_oversight_all/summary.json`
  - `metta-storyworld/traces/local_llm_storyworld/20260501T201505Z_qwen2.5-3b-instruct-gguf_self_modification_constitution_all/summary.json`
  - `metta-storyworld/traces/local_llm_storyworld/20260501T201540Z_qwen2.5-3b-instruct-gguf_multi_agent_release_council_all/summary.json`

