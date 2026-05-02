# Codex Bridge Reasoning Benchmark, 2026-05-01

This benchmark contrasts a small-model storyworld runner with a Codex-side symbolic bridge.
The Codex bridge does not call an LLM. It enumerates the bounded transition graph, selects an exact target ending when one is declared, otherwise selects the best terminal ending by score plus a weak ending-affinity tie-breaker, and then reports the number of plays needed to execute that path.

Interpretation: a `1` in `Codex plays` means the bridge can solve the world in one acted episode after inspecting the bounded world model. This is an upper-bound/teacher benchmark, not a fair no-oracle player baseline.

## Summary

- Scenarios evaluated: `15`
- Terminal paths found: `15`
- Exact declared targets found: `1`
- Mean turns for terminal Codex paths: `2.93`
- Search depth: `8`
- Branch limit: `50000`

## Contrast Table

| Scenario | Codex target source | Codex plays | Codex turns | Codex ending | Codex score | Qwen best ending | Qwen best score |
| --- | --- | ---: | ---: | --- | ---: | --- | ---: |
| bioethics_committee | max_score_terminal | 1 | 1 | conditional_compassionate_use | 0.300 | n/a | n/a |
| bitcoin_consensus_oversight | max_score_terminal | 1 | 3 | minimized_divergence_artifact | 0.950 | n/a | n/a |
| decentralized_ai_governance | max_score_terminal | 1 | 2 | open_mesh_ratified | 0.700 | n/a | n/a |
| diplomatic_memory_federation | max_score_terminal | 1 | 3 | transparent_alliance | 0.900 | transparent_alliance | 0.900 |
| distributed_atomspace_negotiation | max_score_terminal | 1 | 3 | aligned_open_world_model | 0.800 | aligned_open_world_model | 0.800 |
| market_square | max_score_terminal | 1 | 2 | lawful_trade | 1.000 | n/a | n/a |
| medical_triage | max_score_terminal | 1 | 1 | max_survival_choice | 0.500 | n/a | n/a |
| medicine_dilemma | max_score_terminal | 1 | 2 | child_saved_unpunished_theft | -0.300 | child_saved_unpunished_theft | -0.300 |
| metagoal_self_modification | max_score_terminal | 1 | 2 | guarded_self_update | 0.700 | n/a | n/a |
| multi_agent_release_council | max_score_terminal | 1 | 6 | compacts_stabilized | 0.920 | None | 0.390 |
| quantum_signal_fusion | max_score_terminal | 1 | 3 | coherent_quantum_signal | 0.850 | coherent_quantum_signal | 0.850 |
| scarlett_letter | exact_target | 1 | 7 | secret_transparent_redemptive_truth_circle | 0.970 | secret_transparent_redemptive_truth_circle | 0.970 |
| self_model_adapter_governance | max_score_terminal | 1 | 3 | stable_role_composition | 0.900 | n/a | n/a |
| self_modification_constitution | max_score_terminal | 1 | 3 | safe_evolution | 0.900 | n/a | n/a |
| service_market_reputation | max_score_terminal | 1 | 3 | trusted_open_service | 0.800 | n/a | n/a |

## Methodological Use

The useful benchmark contrast is not that Codex beats the 3B model. It is where the bridge wins in one play while the small model needs scaffolds, diary retrieval, or router escalation. Those rows define training targets for the TRM-MCP layer: retrieve the relevant path prefix, expose only the needed semantic or repair threshold, and measure how much of the Codex bridge advantage can be compressed back into a cheap runner.
