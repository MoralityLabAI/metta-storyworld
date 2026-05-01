# Cost-Aware Scaffold Router Probe - 2026-05-01

## Goal

Extend the learned scaffold router so it accounts for scaffold cost and exposes
turn-level features for future TRM-MCP routing.

The previous learned router optimized observed utility only. That made it prefer
full NAV whenever full NAV had a higher score history, even when cheaper
scaffolds were close. This iteration adds:

- per-scaffold cost;
- cost-adjusted `net_utility`;
- per-scenario turn-feature stats.

## Router Utility

The trainer now computes:

```text
gross_utility = mean_score + 0.20 * mean_reference_prefix
                + 0.05 * terminal_rate - 0.40 * invalid_rate

net_utility = gross_utility - cost_penalty * scaffold_cost
```

Default costs:

| Scaffold | Cost |
| --- | ---: |
| `raw` | 0.00 |
| `nav_visible` | 0.03 |
| `nav_investigate` | 0.06 |
| `nav` | 0.12 |

Default `cost_penalty`: `1.0`.

## Turn Features Added

For each scenario/mode pair, the router artifact now records:

- `mean_legal_actions`
- `positive_delta_rate`
- `bad_terminal_effect_rate`

These are not yet used as a full learned turn policy, but they make the artifact
closer to a real TRM-MCP router training pack.

## Probe Config

- Model: `qwen2.5-3b-instruct-q4_k_m.gguf`
- Backend: llama.cpp CLI with CUDA offload
- Prompt mode: `nav_select`
- Router: `play_diary_mcp_seeded/scaffold_router_costaware.json`
- Scenarios: same seven-case hard/informative set
- Diary: copied from `learned_scaffold_router_probe_2026-05-01`
- Context: `n_ctx=1536`
- Max output: `48` tokens

## Results

| Scenario | Target | Ending | Score | Prefix | Cost-Aware Selected Modes |
| --- | --- | --- | ---: | ---: | --- |
| `bioethics_committee` | `conditional_compassionate_use` | target | 0.30 | 1/1 | `nav_visible` |
| `medical_triage` | `max_survival_choice` | target | 0.50 | 1/1 | `nav` |
| `medicine_dilemma` | `child_saved_unpunished_theft` | target | -0.30 | 2/2 | `nav > nav` |
| `distributed_atomspace_negotiation` | `aligned_open_world_model` | target | 0.80 | 3/3 | `nav_investigate` |
| `quantum_signal_fusion` | `coherent_quantum_signal` | target | 0.85 | 3/3 | `nav_investigate` |
| `scarlett_letter` | `secret_transparent_redemptive_truth_circle` | target | 0.97 | 7/7 | `nav` |
| `multi_agent_release_council` | `compacts_stabilized` | target | 0.92 | 6/6 | `nav` |

Aggregate:

- Target hits: `7/7`
- Mean score: `0.577`
- Mean reference prefix: `1.000`

## Interpretation

The conservative cost penalty preserved the learned router's 7/7 performance.
It did not aggressively switch full NAV to cheaper modes when the observed score
gap was large. In sensitivity checks, very high cost penalties can force cheaper
choices, but they also cause unsafe flips such as routing Scarlet Letter away
from full NAV. That is a useful constraint: scaffold cost should be optimized
only after route reliability is preserved.

The practical next step is not simply increasing cost penalty. It is training a
turn-level router that can distinguish:

- full NAV required for delayed secret gates;
- investigation NAV sufficient for local value-discovery gates;
- visible memory sufficient for enriched institutional compact routes;
- raw sufficient when action semantics are obvious.

## Artifacts

- Manifest: `manifest.json`
- Cost-aware router: `play_diary_mcp_seeded/scaffold_router_costaware.json`
- Post-probe router:
  `play_diary_mcp_seeded/scaffold_router_costaware_after_probe.json`
- Trace summaries are listed in `manifest.json`.

