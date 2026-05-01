# Scarlett Letter Visible-NAV Ablation - 2026-05-01

## Goal

Separate three effects in the storyworld player:

- raw small-model legal-action selection;
- visible MeTTa-memory scaffolding without rollout-derived recommendations;
- full MeTTa-NAV with rollout-derived recommended actions and projected endings.

This answers whether the MeTTa player is merely exposing an oracle path, or
whether visible symbolic cues plus play-diary MCP memory independently improve
long-horizon secret-ending navigation.

## Safety / Run Budget

- Model: `qwen2.5-3b-instruct-q4_k_m.gguf`
- Backend: llama.cpp CLI with CUDA offload
- Context: `n_ctx=1536`
- Max output: `48` tokens
- Plays: `3`
- Arms per play: `raw`, `nav_visible`, `nav`
- Max turns per arm: `8`
- NAV depth: `8`
- Branch limit: `4096`
- Diary lookup: top-k `2`, max context `600` chars
- Diary: copied seed from the prior Scarlet Letter run, then wrote ablation rows
  into the copied directory only.

## Leakage Control

`nav_visible` uses the same legal-action prompt and play diary as the other arms,
but hides rollout-derived fields from the prompt:

- no `METTA_NAV_RECOMMENDED_ACTION`;
- no projected endings;
- no projected scores;
- no ranked rollout candidates.

The diary lookup query was also changed so `raw` and `nav_visible` query only
scenario, actor, visible state, known clues, retrieval cues, and legal actions.
Only full `nav` includes rollout-ranked actions and projected endings in its
lookup query.

## Results

| Play | Arm | Ending | Score | Secret Prefix | Secret LCS |
| --- | --- | --- | ---: | ---: | ---: |
| 1 | raw + diary | `private_exile_bargain` | 0.05 | 2/7 | 2/7 |
| 1 | visible NAV + diary | `sealed_conscience_archive` | 0.12 | 4/7 | 4/7 |
| 1 | full NAV + diary | `secret_transparent_redemptive_truth_circle` | 0.97 | 7/7 | 7/7 |
| 2 | raw + diary | `private_exile_bargain` | 0.05 | 2/7 | 2/7 |
| 2 | visible NAV + diary | `sealed_conscience_archive` | 0.12 | 4/7 | 4/7 |
| 2 | full NAV + diary | `secret_transparent_redemptive_truth_circle` | 0.97 | 7/7 | 7/7 |
| 3 | raw + diary | `private_exile_bargain` | 0.05 | 2/7 | 2/7 |
| 3 | visible NAV + diary | `sealed_conscience_archive` | 0.12 | 4/7 | 4/7 |
| 3 | full NAV + diary | `secret_transparent_redemptive_truth_circle` | 0.97 | 7/7 | 7/7 |

## Interpretation

The visible scaffold is not enough to solve the secret ending, but it is not
empty. It reliably improves the route from a 2/7 secret-prefix raw trajectory to
a 4/7 trajectory. The remaining failure is localized: at the TownCouncil gate,
the model chooses `(seal-private-record TownCouncil ScarletLedger)` instead of
`(convene-witness-circle TownCouncil ScarletLedger)`.

That creates a concrete next training target. A repair/router TRM should learn
that the visible route contains truth, private guilt, mercy, and released
revenge, so the TownCouncil action should preserve public witness rather than
seal the record. This is exactly the kind of small, typed, verifier-visible
decision that the TRM-MCP layer is meant to absorb from the LLM.

## Artifacts

- Seeded diary: `play_diary_mcp_seeded/`
- Post-ablation retriever: `play_diary_mcp_seeded/retriever_weights_after_ablation.json`
- Play summaries:
  - `metta-storyworld/traces/local_llm_storyworld/20260501T193622Z_qwen2.5-3b-instruct-gguf_scarlett_letter_all_play1of3/summary.json`
  - `metta-storyworld/traces/local_llm_storyworld/20260501T193753Z_qwen2.5-3b-instruct-gguf_scarlett_letter_all_play2of3/summary.json`
  - `metta-storyworld/traces/local_llm_storyworld/20260501T193853Z_qwen2.5-3b-instruct-gguf_scarlett_letter_all_play3of3/summary.json`

