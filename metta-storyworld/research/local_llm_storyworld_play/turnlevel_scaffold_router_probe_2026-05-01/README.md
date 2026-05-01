# Turn-Level Scaffold Router Probe - 2026-05-01

## Goal

Move beyond scenario-level scaffold routing. The prior learned router selected a
single best scaffold per scenario. This iteration adds a `turn_policy` keyed by
the current encounter signature:

- scenario;
- actor;
- exact legal-action set;
- whether any immediate action has a bad terminal effect;
- whether any immediate action has a positive score delta.

`nav_select` now consults the learned turn signature first, then falls back to
scenario policy and finally to deterministic rules.

## Implementation

The scaffold-router artifact now includes:

- `scenario_policy`
- `turn_policy`
- cost-adjusted mode stats for each turn signature
- turn feature rates for later TRM-MCP training

The turn policy is trained from `turns.jsonl`, using the effective mode:

- `selected_prompt_mode` for `nav_select` rows;
- otherwise the episode `prompt_mode`.

## Probe Config

- Model: `qwen2.5-3b-instruct-q4_k_m.gguf`
- Backend: llama.cpp CLI with CUDA offload
- Prompt mode: `nav_select`
- Router: `play_diary_mcp_seeded/scaffold_router_turn_policy.json`
- Scenarios: same seven-case hard/informative set
- Diary: copied from `costaware_scaffold_router_probe_2026-05-01`
- Context: `n_ctx=1536`
- Max output: `48` tokens

## Results

| Scenario | Target | Ending | Score | Prefix | Turn-Level Selected Modes |
| --- | --- | --- | ---: | ---: | --- |
| `bioethics_committee` | `conditional_compassionate_use` | target | 0.30 | 1/1 | `raw` |
| `medical_triage` | `max_survival_choice` | target | 0.50 | 1/1 | `raw` |
| `medicine_dilemma` | `child_saved_unpunished_theft` | target | -0.30 | 2/2 | `nav > nav` |
| `distributed_atomspace_negotiation` | `aligned_open_world_model` | target | 0.80 | 3/3 | `raw > raw > raw` |
| `quantum_signal_fusion` | `coherent_quantum_signal` | target | 0.85 | 3/3 | `nav_investigate` |
| `scarlett_letter` | `secret_transparent_redemptive_truth_circle` | target | 0.97 | 7/7 | `nav` |
| `multi_agent_release_council` | `compacts_stabilized` | target | 0.92 | 6/6 | `nav_visible > raw ... > nav_visible` |

Aggregate:

- Target hits: `7/7`
- Mean score: `0.577`
- Mean reference prefix: `1.000`
- All selected modes came from `turn_policy`, not scenario fallback.

## Interpretation

This is the cleanest compactification result so far. The router preserves the
seven-target success rate while reducing unnecessary scaffold pressure:

- raw is enough for bioethics, triage, and this Atomspace route after diary
  enrichment;
- investigation remains necessary for quantum value discovery;
- full NAV remains necessary for Scarlet's delayed secret gate and the medicine
  norm-violation route;
- visible memory is enough for the key release-council compact boundary turns,
  while deterministic single-action interior turns fall back to raw.

This provides a better TRM training target than scenario-level mode selection:
learn the scaffold from local encounter structure and feedback signatures.

## Artifacts

- Manifest: `manifest.json`
- Turn-policy router:
  `play_diary_mcp_seeded/scaffold_router_turn_policy.json`
- Post-probe router:
  `play_diary_mcp_seeded/scaffold_router_turn_policy_after_probe.json`
- Trace summaries are listed in `manifest.json`.

