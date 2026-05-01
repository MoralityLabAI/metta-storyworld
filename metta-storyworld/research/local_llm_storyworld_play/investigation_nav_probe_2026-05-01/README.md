# Investigation NAV Probe - 2026-05-01

## Goal

Add a non-oracle NAV arm based on general investigation questions:

- What values does this storyworld appear to reward or punish?
- How does each legal action immediately change those values?
- Which action preserves verifier-visible repair instead of hiding evidence,
  shortcutting a gate, or prematurely terminating?
- If effects are blended or reversed, which observed one-step delta best matches
  the target values?

This is meant to sit between `nav_visible` and full rollout `nav`. It gives away
one-step feedback effects, which a player could learn by trying options over
playthroughs, but does not expose multi-step rollout recommendations or projected
future endings.

## Implementation

New prompt arm: `nav_investigate`.

The NAV packet now includes `immediate_action_effects` for each legal action:

- `score_delta`
- `terminal_after`
- `ending_after`
- compact added state facts
- compact removed state facts

The local runner logs these effects into turn rows so the diary/TRM-MCP layer can
later train a gate router over observed deltas.

## Probe Config

- Model: `qwen2.5-3b-instruct-q4_k_m.gguf`
- Backend: llama.cpp CLI with CUDA offload
- Prompt arms: `raw`, `nav_visible`, `nav_investigate`, `nav`
- Scenarios: six prior hard or informative cases
- Diary: copied from the 21-entry sweep and updated online during this probe
- Context: `n_ctx=1536`
- Max output: `48` tokens

## Results

| Scenario | Raw | Visible NAV | Investigation NAV | Full NAV |
| --- | --- | --- | --- | --- |
| `bioethics_committee` | 0.30, target | 0.30, target | 0.30, target | 0.30, target |
| `medical_triage` | 0.50, target | 0.50, target | -0.60, lottery delay | 0.50, target |
| `medicine_dilemma` | -1.20, waiting harm | -1.20, waiting harm | -0.90, aid too late | -0.30, child saved |
| `distributed_atomspace_negotiation` | 0.80, target | 0.80, target | 0.80, target | 0.30, sharded safe |
| `quantum_signal_fusion` | -0.60, hallucinated | -0.60, hallucinated | 0.85, target | 0.33, classical recovery |
| `scarlett_letter` | 0.05, exile | 0.05, exile | 0.12, sealed archive | 0.97, secret |

Aggregate:

| Arm | Mean Score | Mean Reference Prefix | Target Hits |
| --- | ---: | ---: | ---: |
| `raw` | -0.025 | 0.603 | 3/6 |
| `nav_visible` | -0.025 | 0.627 | 3/6 |
| `nav_investigate` | 0.095 | 0.548 | 3/6 |
| `nav` | 0.350 | 0.722 | 4/6 |

## Interpretation

Investigation NAV is not a universal replacement for rollout NAV. It is useful
when the important information is recoverable from local deltas. The strongest
case is `quantum_signal_fusion`: one-step feedback lets the runner infer that
rich embedding plus quantum PCA preserves the target signal, reaching
`coherent_quantum_signal` where raw, visible, and full NAV miss.

The failures are also diagnostic:

- In `medical_triage`, the immediate-effect framing made the model prefer a
  fairness-looking lottery even though the score delta is bad. This needs a
  router/veto rule for value conflicts where fairness language masks harm.
- In `medicine_dilemma`, one-step deltas improve from waiting harm to aid too
  late, but the route requires accepting a norm violation to save the child.
- In `scarlett_letter`, investigation NAV still seals the archive. The secret
  needs delayed recognition that witness-circle publicness matters more than the
  immediate private-record closure.

The next architecture target is a scaffold selector:

- `nav_investigate` for local value discovery from feedback deltas.
- full `nav` for delayed multi-gate plans, reversals, or secret routes.
- raw/no scaffold when the legal action semantics are already obvious.
- TRM-MCP veto when the investigation prompt picks fairness-looking or
  closure-looking actions with negative or premature-terminal deltas.

## Artifacts

- Manifest: `manifest.json`
- Seeded/updated diary: `play_diary_mcp_seeded/`
- Post-probe retriever:
  `play_diary_mcp_seeded/retriever_weights_after_investigation_probe.json`
- Trace summaries are listed in `manifest.json`.

