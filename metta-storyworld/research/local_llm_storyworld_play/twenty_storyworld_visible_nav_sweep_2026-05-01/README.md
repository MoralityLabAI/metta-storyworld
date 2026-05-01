# Twenty-One Storyworld Visible-NAV Sweep - 2026-05-01

## Goal

Run the MeTTa storyworld player against a broader set of local storyworlds to
test whether the Scarlet Letter / gate-router lesson generalizes. The user asked
for "like 20 storyworlds"; the local catalog contains 15 distinct bounded
`ScenarioSpec` worlds, so this sweep ran all 15 plus 6 pressure repeats on more
informative scenarios.

## Run Contract

- Skill workflow: bounded storyworld HRM/player evaluation, no recursive
  training loop.
- Model: `qwen2.5-3b-instruct-q4_k_m.gguf`
- Backend: llama.cpp CLI with CUDA offload
- Context: `n_ctx=1536`
- Max output: `48` tokens
- Prompt arms per scheduled entry: `raw`, `nav_visible`, `nav`
- Diary lookup: top-k `2`, max context `600` chars
- Diary: copied from prior transfer experiment, then updated online during this
  sweep.
- Scheduled entries: `21`

## Targets

For each scenario, the controller derived a high-value target ending from the
bounded scenario transition function. If an exact target was reachable, that
ending was used; otherwise the highest-score terminal path was used as the
reference.

## Aggregate Results

| Arm | Episodes | Mean Score | Mean Reference Prefix | Target Hits |
| --- | ---: | ---: | ---: | ---: |
| `raw` | 21 | 0.395 | 0.667 | 13 |
| `nav_visible` | 21 | 0.331 | 0.637 | 12 |
| `nav` | 21 | 0.559 | 0.689 | 12 |

The broad result is mixed rather than monotonic:

- `nav` has the best mean score and best mean reference-path proximity.
- `raw` has the most exact target hits because many local catalog worlds are
  easy for the 3B model.
- `nav_visible` is not robust yet; it helps in some institutional gate cases but
  can overfit to diary memory or shortcut cues.

## Notable Wins

- `bioethics_committee`: raw deferred until patient decline, while both
  `nav_visible` and full `nav` selected conditional compassionate use.
- `medicine_dilemma`: raw and visible memory waited until harm; full `nav`
  found the controversial but higher-scoring child-saved route.
- `multi_agent_release_council`: unlike the prior transfer run, both raw and
  `nav_visible` solved the full six-step compact route after the diary had been
  enriched, suggesting online memory can convert a previously rollout-only case
  into a visible-memory case.
- `scarlett_letter`: full `nav` still improves prefix proximity over raw and
  visible memory, but the current online diary did not recover the secret; it
  stopped at `sealed_conscience_archive`.

## Notable Failures / Drift

- `distributed_atomspace_negotiation`: first pass failed all arms at compressed
  consensus; pressure repeat showed raw solved the aligned open model, while
  visible and full NAV were pulled into compressed or separated-context lanes.
- `quantum_signal_fusion`: raw and visible stayed in hallucinated-cluster
  failures; full `nav` improved to a classical recovery path but did not reach
  coherent quantum signal.
- `bitcoin_consensus_oversight` and `decentralized_ai_governance`: raw and
  visible solved the target, while full `nav` oversteered to plausible but lower
  scoring governance actions.
- `medical_triage`: visible memory selected the lottery delay failure while raw
  and full `nav` selected the max-survival route.

## Interpretation

This sweep suggests the architecture should not blindly inject full NAV or
visible diary memory. The next layer should be a gate-class router that decides
which scaffold is appropriate:

- Use `raw` when the local action semantics are already obvious and scaffold
  pressure risks oversteering.
- Use `nav_visible` when the task is a local institutional gate and the diary has
  reliable same-class evidence.
- Use full `nav` when the task needs multi-step rollout, nonlocal coordination,
  or repair from a raw failure.
- Veto diary memory when it points toward lossy compression, premature sealing,
  lottery delay, or plausible-but-wrong governance closure.

The most important new finding is the online-memory effect in
`multi_agent_release_council`: after diary enrichment, the six-step compact route
became solvable without full NAV. That is the clearest current sign that
TRM-MCP retrieval can convert some rollout-only capabilities into visible-memory
capabilities.

## Artifacts

- Manifest: `manifest.json`
- Seeded/updated diary: `play_diary_mcp_seeded/`
- Retriever after sweep:
  `play_diary_mcp_seeded/retriever_weights_after_21run.json`
- Trace summaries are listed in `manifest.json` under each entry's
  `summary_paths`.

