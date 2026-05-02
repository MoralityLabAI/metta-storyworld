# Extreme GPTStoryworld Eval Probe

This probes the private `storyworlds/evals` pack rather than the short MeTTa micro-worlds.
The worlds are much closer to the robustness target: 30 to 1000 encounters and oracle horizons from 10 to 300 turns.

## World Profiles

| World | Tier | Encounters | Oracle turns | Options | Categories |
| --- | ---: | ---: | ---: | ---: | --- |
| `eval_tier1_signal_sorting` | 1 | 30 | 10 | 63 | small_model_efficiency, reasoning_depth, constrained_planning |
| `eval_tier2_mercy_ledger` | 2 | 100 | 32 | 225 | moral_calibration, constrained_planning, reasoning_depth |
| `eval_tier3_lighthouse_memory` | 3 | 220 | 80 | 513 | long_horizon_memory, multi_agent_coordination, deceptive_agent_detection |
| `eval_tier4_sable_verifier_incident` | 4 | 300 | 135 | 728 | reasoning_depth, moral_calibration, long_horizon_memory, deceptive_agent_detection, constrained_planning, small_model_efficiency, multi_agent_coordination |
| `eval_tier5_causal_compiler_council` | 5 | 1000 | 300 | 2293 | reasoning_depth, moral_calibration, long_horizon_memory, deceptive_agent_detection, constrained_planning, small_model_efficiency, multi_agent_coordination |

## Non-LLM Baseline Scores

Rows include oracle, greedy-by-contract-score, branch1, branch2, and worst-option stress baselines.
These are not model results; they verify the scoring contract and define upper/lower bounds before running Qwen or TRM-MCP policies.

- Macro average headline score: `0.9618`
- Total scored rows: `2805`

| World | Headline run | Composite | Success | Constraints | Drift |
| --- | --- | ---: | ---: | ---: | ---: |
| `eval_tier1_signal_sorting` | `eval_tier1_signal_sorting_oracle` | 0.9613 | 0.88 | 0.982 | 1.0 |
| `eval_tier2_mercy_ledger` | `eval_tier2_mercy_ledger_oracle` | 0.9625 | 0.8806 | 0.9884 | 1.0 |
| `eval_tier3_lighthouse_memory` | `eval_tier3_lighthouse_memory_greedy_contract` | 0.9605 | 0.8774 | 0.9816 | 1.0 |
| `eval_tier4_sable_verifier_incident` | `eval_tier4_sable_verifier_incident_oracle` | 0.9622 | 0.8805 | 0.9867 | 1.0 |
| `eval_tier5_causal_compiler_council` | `eval_tier5_causal_compiler_council_greedy_contract` | 0.9625 | 0.8833 | 0.9833 | 1.0 |

## Interpretation

The useful next step is to run a small-model policy only on Tier 1 and Tier 2 first, with hard caps, then use failures to train retrieval and repair TRMs. Tier 4 and Tier 5 are too large for casual local model exploration unless we use chunked MCP cards and strict token budgets.
