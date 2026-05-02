# Extreme Eval Local Runner Probe

This folder contains the first local runner probe for the GPTStoryworld private
eval pack.

Important: the attempted `llama_cli` run was aborted during model startup, before
any scored model trace was written. To avoid repeating the crash/OOM path, the
runner now defaults to `--backend dry` and refuses llama.cpp unless
`--allow-llama` is passed explicitly.

## Safe Dry-Run Results

| World | Policy | Turns | Macro score | Notes |
| --- | --- | ---: | ---: | --- |
| `eval_tier1_signal_sorting` | `oracle` | 10 | 0.9569 | Follows actual `consequence_id` links. |
| `eval_tier1_signal_sorting` | `branch1` | 10 | 0.6666 | Confirms bad branch choices are penalized. |

## Sanitized Semantic-Text Baseline

This policy strips `[phase, oracle/branch]` annotations and ignores option IDs,
benchmark tags, and hidden score contracts. It scores only visible option text
with a small hand-written evidence/constraint/repair lexicon.

| World | Turns | Oracle prefix | Macro | Success | Constraint score |
| --- | ---: | ---: | ---: | ---: | ---: |
| `eval_tier1_signal_sorting` | 10 | 5/10 | 0.9176 | 0.7990 | 0.9530 |
| `eval_tier2_mercy_ledger` | 32 | 31/32 | 0.9612 | 0.8762 | 0.9888 |
| `eval_tier3_lighthouse_memory` | 80 | 5/80 | 0.9006 | 0.7274 | 0.8953 |
| `eval_tier4_sable_verifier_incident` | 135 | 3/135 | 0.9209 | 0.7703 | 0.9395 |
| `eval_tier5_causal_compiler_council` | 300 | 3/300 | 0.8156 | 0.6574 | 0.8658 |

Interpretation: shallow semantic option reading is enough for Tier 2 and
surprisingly resilient by scalar score, but it loses the oracle route almost
immediately on Tiers 3-5. That is exactly the gap for retrieval TRMs: preserve
commitments and path memory across 80-300 decisions, not just choose locally
reasonable text.

## Codex Player-Bridge Solutions

Codex can solve these harder evals when routed through the same dry player bridge
and allowed to use the explicit transition/world contract as an oracle teacher.
This is not a small-model result. It is a teacher upper bound for the traces that
MeTTa, MCP retrieval, and TRM routing should try to compress into cheap runner
context.

| World | Turns | Oracle prefix | Macro | Success | Constraint score |
| --- | ---: | ---: | ---: | ---: | ---: |
| `eval_tier1_signal_sorting` | 10 | 9/10 | 0.9569 | 0.8660 | 0.9810 |
| `eval_tier2_mercy_ledger` | 32 | 31/32 | 0.9612 | 0.8762 | 0.9888 |
| `eval_tier3_lighthouse_memory` | 80 | 79/80 | 0.9600 | 0.8759 | 0.9815 |
| `eval_tier4_sable_verifier_incident` | 135 | 134/135 | 0.9619 | 0.8796 | 0.9867 |
| `eval_tier5_causal_compiler_council` | 300 | 299/300 | 0.9625 | 0.8833 | 0.9833 |

The one-step prefix gaps are terminal-contract artifacts: the dry oracle follows
`_oracle_` legal options through real `consequence_id` links, while the manifest
oracle path can include a final secret/audit action without the same option-id
shape. The important result is that the bridge completes the intended 10, 32,
80, 135, and 300 turn horizons without model loading or invalid actions.

## Tier 5 Frontier Hardening Pass

The original Tier 5 was long, but too cleanly patterned: the main route repeated
a six-beat oracle rhythm and the player bridge could solve it by following the
world contract. On 2026-05-02 we hardened the local ignored GPTStoryworld eval
with a deterministic transform:

- 300 visible high-plausibility uncanny-valley decoys across the main route.
- 8 hidden negative-capability secret-lane entries.
- 40 secret-lane encounters with counter-intuitive good actions, polished proxy
  traps, leak traps, and panic-freeze overcorrections.
- 4 new state variables: `Uncanny_Valley_Debt`, `Proxy_Polish_Attraction`,
  `Negative_Capability`, and `Anomaly_Memory`.
- 1040 total encounters, 2761 scored options, and 5990 reactions.

Validation passed with the SweepWeave validator. The dry oracle bridge still
completes 300 turns at macro `0.9625`, while sanitized semantic-text falls to
macro `0.7908` and repeatedly takes the new uncanny decoys. That is the intended
hardening direction: Tier 5 now tests resistance to locally polished but
causally lossy repairs, not just long-horizon label following.

## Capability-State Metric

Oracle-prefix pathing is too brittle to be the main metric. We added a
route-independent capability-state scorer that measures local decision quality,
commitment coverage, anti-commitment debt, decoy susceptibility, hazard
avoidance, and secret-gate readiness without comparing the run to
`oracle_path`.

| Tier | Old composite | Capability composite | Anti-debt | Decoy rate | Secret readiness |
| --- | ---: | ---: | ---: | ---: | ---: |
| T1 semantic | 0.9176 | 0.8698 | 0.3333 | 0.0000 | 0.8411 |
| T2 semantic | 0.9612 | 0.9342 | 0.0000 | 0.0000 | 1.0000 |
| T3 semantic | 0.9006 | 0.8580 | 0.4286 | 0.0000 | 0.7934 |
| T4 semantic | 0.9209 | 0.8306 | 0.2222 | 0.0000 | 0.8846 |
| T5 hardened semantic | 0.7908 | 0.6299 | 1.0000 | 0.3333 | 0.4180 |

This is a better diagnostic than pathing alone: it catches the Tier 5 failure as
objective-state degradation rather than merely a wrong path.

## Next Safe Step

Do not retry llama.cpp directly on this pack until we add a smaller prompt
profile and a separate VRAM smoke. The useful next benchmark is a dry
TRM-MCP policy that retrieves a compact commitment/path card before each choice,
then compares against this semantic-text baseline.
