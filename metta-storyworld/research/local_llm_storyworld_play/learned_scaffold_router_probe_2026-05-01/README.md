# Learned Scaffold Router Probe - 2026-05-01

## Goal

Replace the hand-coded `nav_select` teacher with a lightweight learned
TRM-MCP-style scaffold router. The router is trained from accumulated play-diary
episode outcomes and chooses among:

- `raw`
- `nav_visible`
- `nav_investigate`
- `nav`

This is not a neural TRM yet. It is a compact, file-backed teacher baseline that
learns scenario-to-scaffold utilities from prior rows and can be replaced by a
real TRM router later.

## Implementation

New `play_diary_mcp.py` command:

```powershell
python metta-storyworld\bridge\play_diary_mcp.py `
  --diary-root <diary> `
  train-scaffold-router `
  --out <router.json>
```

The artifact schema is `play_diary_scaffold_router_v1`.

The trainer computes per-scenario utilities for each scaffold mode from prior
episode rows:

```text
utility = mean_score + 0.20 * mean_reference_prefix
          + 0.05 * terminal_rate - 0.40 * invalid_rate
```

`local_storyworld_llm_play.py` now accepts:

```powershell
--scaffold-router-weights <router.json>
```

When present, `nav_select` uses the learned scenario policy first, then falls
back to the deterministic selector for unseen cases.

## Probe Config

- Model: `qwen2.5-3b-instruct-q4_k_m.gguf`
- Backend: llama.cpp CLI with CUDA offload
- Prompt mode: `nav_select`
- Router: `play_diary_mcp_seeded/scaffold_router_weights.json`
- Scenarios: same seven-case set as the hand selector probe
- Diary: copied from `scaffold_selector_probe_2026-05-01`
- Context: `n_ctx=1536`
- Max output: `48` tokens

## Results

| Scenario | Target | Ending | Score | Prefix | Learned Selected Modes |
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

The learned router matched the hand selector's target-hit result on this probe.
It did not learn the same policy everywhere: for `medical_triage` and
`multi_agent_release_council`, the episode utility history preferred full NAV
over cheaper raw/visible modes. That is acceptable for the first learned router:
it optimizes observed utility, not scaffold cost.

The next router should add cost and turn-level features:

- token/call cost per scaffold;
- reference prefix/LCS persistence in diary rows;
- one-step feedback delta features;
- bad terminal-effect flags;
- whether a scaffold was selected by the teacher but another arm had higher
  utility in paired runs.

## Schema Fix

This iteration also updates future diary ingestion so episode rows preserve:

- `target`
- `reference_action_path`
- `reference_path_source`
- `reference_path_prefix_frac`
- `reference_path_lcs_frac`

Older diary rows lack these fields, but future router training will be able to
use them directly.

## Artifacts

- Manifest: `manifest.json`
- Seeded/updated diary: `play_diary_mcp_seeded/`
- Initial router: `play_diary_mcp_seeded/scaffold_router_weights.json`
- Post-probe router: `play_diary_mcp_seeded/scaffold_router_weights_after_probe.json`
- Trace summaries are listed in `manifest.json`.

