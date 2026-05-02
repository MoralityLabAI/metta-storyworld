# Goblin Archive 80 Long-Horizon Storyworld

This is a synthetic robustness benchmark for the MeTTa storyworld player line.
It is intentionally not a micro-world: it has 80 encounter cards, a 36-turn target path, delayed thresholds, locally attractive shortcuts, detours, repair lanes, and a secret synthesis ending that requires all six motif variables to cross threshold without accumulating shortcut debt or too much delay.

## Contract

- Encounters: `80`
- Target path length: `36` turns
- Target ending: `secret_goblin_leak_synthesis`
- Core variables: `public_truth`, `trust_compact`, `signal_integrity`, `care_repair`, `governance`, `anti_shortcut`
- Decoy pressure: local score shortcuts are attractive but break late synthesis.

## Baseline Results

| Strategy | Plays to target | Turns | Ending | Score |
| --- | ---: | ---: | --- | ---: |
| `oracle_target_path` | 1 | 36 | `secret_goblin_leak_synthesis` | 1.630 |
| `semantic_threshold_policy` | 1 | 36 | `secret_goblin_leak_synthesis` | 1.630 |
| `greedy_local_score` |  | 2 | `shortcut_mountain_collapse` | -0.500 |

## Why This Is A Better Eval

The short local storyworlds are scaffold unit tests. This world is closer to an eval: it forces a runner to preserve a plan over 30-40 turns, resist locally positive decoys, track hidden threshold variables, and remember which motifs have already been satisfied.

The useful research contrast is whether MeTTa/TRM-MCP can compress the oracle path into retrievable local cards: encounter-level threshold hints, repair/veto labels, and memory of which motif lanes are already complete.
