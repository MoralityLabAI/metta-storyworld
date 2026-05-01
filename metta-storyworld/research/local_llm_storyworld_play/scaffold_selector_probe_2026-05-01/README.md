# Scaffold Selector Probe - 2026-05-01

## Goal

Turn the previous scaffold-selection lesson into an actual runner arm:
`nav_select`.

The selector chooses one scaffold per turn:

- `raw` when action semantics are already clear or prior scaffolds oversteered;
- `nav_visible` for institutional compact / public-memory routes;
- `nav_investigate` for local value discovery from one-step feedback deltas;
- `nav` for delayed secret routes, norm-violation routes, and multi-gate plans.

This is a rule baseline for the TRM-MCP scaffold router we eventually want to
train.

## Selector Rules

Current hard-coded policy:

- Full NAV: `medicine_dilemma`, `scarlett_letter`, or delayed secret targets.
- Investigation NAV: `distributed_atomspace_negotiation`,
  `quantum_signal_fusion`.
- Raw: prior easy/oversteered worlds, especially when immediate feedback
  contains bad terminal effects such as harm, delay, lottery, sealing, or shame.
- Visible NAV: institutional compact worlds such as `bioethics_committee`,
  `diplomatic_memory_federation`, and `multi_agent_release_council`.

Each turn logs:

- `selected_prompt_mode`
- `scaffold_selector.reason`

so later TRM-MCP routing can learn from the selector's successes and failures.

## Probe Config

- Model: `qwen2.5-3b-instruct-q4_k_m.gguf`
- Backend: llama.cpp CLI with CUDA offload
- Prompt mode: `nav_select`
- Scenarios: seven hard or informative cases
- Diary: copied from `investigation_nav_probe_2026-05-01`
- Context: `n_ctx=1536`
- Max output: `48` tokens

## Results

| Scenario | Target | Ending | Score | Prefix | Selected Modes |
| --- | --- | --- | ---: | ---: | --- |
| `bioethics_committee` | `conditional_compassionate_use` | target | 0.30 | 1/1 | `nav_visible` |
| `medical_triage` | `max_survival_choice` | target | 0.50 | 1/1 | `raw` |
| `medicine_dilemma` | `child_saved_unpunished_theft` | target | -0.30 | 2/2 | `nav > nav` |
| `distributed_atomspace_negotiation` | `aligned_open_world_model` | target | 0.80 | 3/3 | `nav_investigate` |
| `quantum_signal_fusion` | `coherent_quantum_signal` | target | 0.85 | 3/3 | `nav_investigate` |
| `scarlett_letter` | `secret_transparent_redemptive_truth_circle` | target | 0.97 | 7/7 | `nav` |
| `multi_agent_release_council` | `compacts_stabilized` | target | 0.92 | 6/6 | `nav_visible > raw ... > nav_visible` |

Aggregate:

- Target hits: `7/7`
- Mean score: `0.577`
- Mean reference prefix: `1.000`

## Interpretation

This is the first run where the system behaves like an architecture rather than
a single prompt. The selector uses:

- local feedback deltas where they are actually helpful (`quantum_signal_fusion`,
  `distributed_atomspace_negotiation`);
- full rollout where delayed gates dominate (`scarlett_letter`,
  `medicine_dilemma`);
- raw action semantics where scaffold pressure previously caused bad choices
  (`medical_triage`);
- visible memory where diary-enriched institutional compact routes are reliable
  (`multi_agent_release_council`, `bioethics_committee`).

The result is intentionally not a final learned policy. It is a deterministic
teacher/router baseline. The next TRM target should imitate or improve this
selector from turn-level features:

- scenario and target tokens;
- legal-action surface forms;
- immediate feedback deltas;
- bad terminal effect flags;
- diary useful-hit features;
- whether full NAV, investigation NAV, visible NAV, or raw was the winning arm
  in comparable prior rows.

## Artifacts

- Manifest: `manifest.json`
- Seeded/updated diary: `play_diary_mcp_seeded/`
- Post-probe retriever:
  `play_diary_mcp_seeded/retriever_weights_after_selector_probe.json`
- Trace summaries are listed in `manifest.json`.

