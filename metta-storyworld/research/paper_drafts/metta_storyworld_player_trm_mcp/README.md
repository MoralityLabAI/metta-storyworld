# MeTTa Storyworld Player + TRM-MCP Paper Pack

This folder starts the next paper after the MeTTa/TRM skills work.

## Paper Thesis

A small local model can become a better storyworld runner when it is not asked to
hold the whole world in context. MeTTa supplies the turn-N symbolic NAV packet,
the storyworld engine supplies exact legal actions and outcomes, and a
file-backed play diary supplies MCP-style memory across repeated playthroughs.
TRM-trained retrieval roles then learn which prior episodes, turn rows, and
repair/secret-gate hints should be injected into play `N+1`.

## Evidence Already Available

- 14-scenario Qwen2.5-3B Q4 GGUF CUDA sweep.
- Raw legal-action prompt vs MeTTa-NAV prompt.
- Mean score lift: about `+0.791` for MeTTa-NAV over raw.
- Runner operated with `n_ctx=1024`, short output caps, and CUDA GGUF offload on a
  4 GB VRAM laptop GPU.
- Scarlet Letter-style 7-turn secret-ending case study.
- Initial 10-play run found the secret on play 1 under MeTTa-NAV, then exposed an
  action-channel parser regression.
- After parser repair, a 3-play confirmation reached the secret ending on all
  MeTTa-NAV + diary plays while raw + diary missed the route.
- A visible-NAV ablation shows that non-oracle symbolic memory improves Scarlet
  Letter secret-path proximity from `2/7` to `4/7`, while full rollout NAV reaches
  `7/7`.
- A four-scenario transfer run shows the gate pattern is partly general:
  visible memory solves diplomacy ratification, is unnecessary or harmful on two
  easier governance cases, and full rollout remains necessary for multi-compact
  coalition stabilization.
- A 21-entry online diary sweep over all local storyworlds plus pressure repeats
  shows mixed but useful scaffold selection boundaries: full NAV has the best
  mean score, raw has the most target hits on easy worlds, and enriched diary
  memory can make a formerly rollout-only release-council route visible-memory
  solvable.
- An investigation-NAV probe adds one-step action feedback deltas as a
  non-oracle scaffold. It solves `quantum_signal_fusion` where other arms miss,
  but fails on delayed or deceptive gates, motivating a scaffold selector plus
  TRM-MCP veto layer.
- A first `nav_select` scaffold-router baseline chooses among raw, visible,
  investigation, and full NAV per turn. On seven hard/informative cases it hit
  all seven targets, giving a teacher policy for a future learned TRM-MCP router.
- A learned file-backed scaffold router trained from play-diary episode utility
  also hit all seven targets on the same probe, demonstrating the first
  replacement of hand routing with TRM-MCP-style learned routing.
- A cost-aware router keeps the seven-target result while adding scaffold costs
  and turn-feature stats, showing that cost optimization must be constrained by
  route reliability.
- A turn-level router keyed by scenario, actor, legal-action set, and immediate
  feedback flags preserves the seven-target result while replacing several
  scenario-level full-NAV choices with raw or visible scaffolds.
- A semantic-NAV probe adds variables, character/entity relationships,
  themes/motifs, risk flags, and threshold hypotheses as a fifth scaffold arm.
  It solves Scarlet after risk tightening and cleanly solves the quantum,
  distributed Atomspace, and diplomatic memory worlds, while still failing or
  only partially repairing medicine and release-council cases that need stronger
  repair policy or full routing.
- A Codex bridge benchmark now enumerates bounded storyworld transitions and
  solves all 15 local scenarios in one acted play after search. This is an
  upper-bound teacher contrast: it shows how much of exact world-model reasoning
  the MeTTa/TRM-MCP stack should try to compress back into cheap runner context.
- A long-horizon synthetic benchmark, `goblin_archive_80`, now separates
  scaffold unit tests from robust evals: 80 encounter cards, a 36-turn secret
  route, delayed motif thresholds, local-score shortcuts, detours, and repair
  lanes. Greedy local scoring collapses in 2 turns; threshold-aware symbolic
  reasoning reaches the secret ending in 36 turns.
- An ALife seed bridge now converts Goblin Leak Mountain simulation/story rows
  from `C:\projects\ALife` into model-readable source cards, MeTTa facts, and a
  160-encounter seeded long-horizon storyworld with an 80-card critical path
  surface and 36-turn target route.
- The GPTStoryworld private eval pack was profiled as the true "extreme" tier:
  five worlds ranging from 30 to 1000 encounters and oracle horizons from 10 to
  300 turns. A safe dry runner follows real `consequence_id` transitions on Tier
  1; the attempted llama.cpp model run was aborted during startup, so the runner
  now refuses llama unless explicitly enabled.
- A sanitized visible-text baseline now runs across all five extreme tiers
  without llama.cpp. It strips oracle/branch annotations and ignores hidden
  score contracts. It nearly solves Tier 2 by oracle prefix (`31/32`) but loses
  the route early on Tiers 3-5 (`5/80`, `3/135`, `3/300`), defining the memory
  and retrieval gap.
- A Codex/player-bridge teacher run solves all five extreme tiers under the dry
  oracle policy without model loading: 10, 32, 80, 135, and 300 turns with macro
  scores `0.9569`, `0.9612`, `0.9600`, `0.9619`, and `0.9625`. This is an upper
  bound for symbolic transition use, not a small-model result.

## Next Experiment

Evaluate four arms:

- raw small LLM legal-action prompt
- MeTTa-NAV one-shot scaffold
- MeTTa-NAV plus play-diary MCP lookup
- MeTTa-NAV plus TRM-trained MCP retrieval/verify roles

Primary endpoint: secret or high-value ending found within `N` bounded
playthroughs.

Secondary endpoints: plays-to-secret, score slope over plays, exact-action
validity, diary useful-hit rate, shortcut-bias reduction, repair-lane
preservation, and token/call cost.

## Key Local Inputs

- `skills/storyworld-player/SKILL.md`
- `skills/storyworld-player/references/nav-contract.md`
- `skills/storyworld-player/references/play-diary-mcp.md`
- `metta-storyworld/bridge/storyworld_player.py`
- `metta-storyworld/bridge/local_storyworld_llm_play.py`
- `metta-storyworld/bridge/play_diary_mcp.py`
- `metta-storyworld/research/local_llm_storyworld_play/qwen25_3b_gguf_cuda_nav_smoke_2026-04-30.md`
- `metta-storyworld/research/local_llm_storyworld_play/qwen25_3b_gguf_cuda_expanded_nav_sweep_2026-04-30.md`
- `metta-storyworld/research/local_llm_storyworld_play/scarlett_letter_nplay_2026-05-01/README.md`
- `metta-storyworld/research/local_llm_storyworld_play/scarlett_letter_visible_nav_ablation_2026-05-01/README.md`
- `metta-storyworld/research/local_llm_storyworld_play/multi_storyworld_visible_nav_transfer_2026-05-01/README.md`
- `metta-storyworld/research/local_llm_storyworld_play/twenty_storyworld_visible_nav_sweep_2026-05-01/README.md`
- `metta-storyworld/research/local_llm_storyworld_play/investigation_nav_probe_2026-05-01/README.md`
- `metta-storyworld/research/local_llm_storyworld_play/scaffold_selector_probe_2026-05-01/README.md`
- `metta-storyworld/research/local_llm_storyworld_play/learned_scaffold_router_probe_2026-05-01/README.md`
- `metta-storyworld/research/local_llm_storyworld_play/costaware_scaffold_router_probe_2026-05-01/README.md`
- `metta-storyworld/research/local_llm_storyworld_play/turnlevel_scaffold_router_probe_2026-05-01/README.md`
- `metta-storyworld/research/local_llm_storyworld_play/semantic_nav_probe_2026-05-01/README.md`
- `metta-storyworld/research/local_llm_storyworld_play/codex_bridge_reasoning_2026-05-01/README.md`
- `metta-storyworld/research/long_horizon_storyworlds/goblin_archive_80_2026-05-01/README.md`
- `metta-storyworld/research/long_horizon_storyworlds/alife_seed_bridge_2026-05-01/README.md`
- `metta-storyworld/research/extreme_storyworld_evals/gptstoryworld_private_eval_pack_2026-05-01/README.md`
- `metta-storyworld/research/extreme_storyworld_evals/local_qwen_probe_2026-05-01/README.md`

## Files

- `paper.tex`: working manuscript draft.
- `figs/metta_storyworld_player_architecture.png`: architecture diagram.
- `figs/n_play_evaluation_arms.png`: evaluation-arm diagram.
