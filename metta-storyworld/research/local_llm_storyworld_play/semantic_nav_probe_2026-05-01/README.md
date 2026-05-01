# Semantic NAV Probe, 2026-05-01

This experiment adds a fifth scaffold arm, `nav_semantic`, for storyworld play.
The arm exposes a MeTTa-derived narrative-semantic frame rather than a full
rollout oracle: entity/character mentions, action relationship edges,
theme/motif hits, one-step action deltas, risk flags, and threshold hypotheses.

The intent is to test whether a 3B local model can reason over storyworld
variables such as trust, public truth, verification, care/harm, governance, and
signal integrity without carrying the whole world model in context.

## Implementation

- `storyworld_player.py` now emits `semantic_frame` inside each NAV packet.
- `local_storyworld_llm_play.py` adds `--prompt-mode nav_semantic`.
- `play_diary_mcp.py` persists `semantic_frame` rows and treats `nav_semantic`
  as a scaffold-router mode with intermediate cost.
- The semantic prompt names a top semantic candidate derived from observed
  deltas and semantic risks, but does not expose future rollout paths or
  projected endings.

## Local Run Contract

- Model: Qwen2.5-3B-Instruct GGUF `Q4_K_M`
- Backend: llama.cpp CUDA CLI
- Context: `n_ctx=1536`
- Output cap: `max_new_tokens=48`
- Diary source: seeded turn-level play diary from the prior router probe
- Parallel GPU calls: none

## Results

| Scenario | Ending | Score | Prefix | Notes |
| --- | --- | ---: | ---: | --- |
| `scarlett_letter`, first semantic pass | `private_exile_bargain` | 0.05 | 0.429 | Correct first three turns; failed on private closure. |
| `medicine_dilemma`, first semantic pass | `aid_too_late` | -0.90 | 0.000 | Surface moral action beat environment threshold evidence. |
| `diplomatic_memory_federation`, first semantic pass | `transparent_alliance` | 0.90 | 1.000 | Solved trust/compact route before risk tightening. |
| `scarlett_letter`, tightened semantic pass | `secret_transparent_redemptive_truth_circle` | 0.97 | 1.000 | Solved after `release-revenge` stopped being treated as a risk and private exile stayed risky. |
| `medicine_dilemma`, tightened semantic pass | `child_saved_unpunished_theft` | -0.30 | 1.000 | Improved from late-aid failure to reparable theft prefix, but still not high-value. |
| `quantum_signal_fusion`, tightened semantic pass | `coherent_quantum_signal` | 0.85 | 1.000 | Solved signal-integrity/calibration path. |
| `distributed_atomspace_negotiation`, tightened semantic pass | `aligned_open_world_model` | 0.80 | 1.000 | Solved reciprocal world-model sharing path. |
| `diplomatic_memory_federation`, tightened semantic pass | `transparent_alliance` | 0.90 | 1.000 | Solved after narrowing private-disclosure risk. |
| `multi_agent_release_council`, tightened semantic pass | nonterminal | 0.39 | 0.000 | Fails multi-compact release council; needs router/full NAV or longer policy memory. |

## Interpretation

Semantic scaffolding is useful when the hidden gate is a motif-aligned threshold:
public witness, reciprocal disclosure, calibration-before-fusion, or high-fidelity
world-model sharing. It is weaker when the environment rewards an apparently
transgressive repair path or requires multi-compact sequencing beyond one-step
semantic estimates.

The key methodological point is that MeTTa can host a modular world-model
feature extractor: not just "what action scored best", but "what variables,
relationships, and thresholds are probably being tracked". That gives the
TRM-MCP layer another training signal: route to semantic NAV for motif/threshold
worlds, route to full NAV or repair TRMs for deceptive repair-policy worlds.

## Artifacts

- `manifest.json`: run paths and episode-level metrics.
- `play_diary_mcp_seeded/`: prior diary plus semantic probe rows.
- `semantic_scaffold_router.json`: router artifact retrained with `nav_semantic`
  included as a scaffold mode.
