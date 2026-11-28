# Inky MeTTa gym

Verifier-backed MeTTa tasks for training and benchmarking Inkling-2-Mini ("Inky"). Every reference answer is
computed by Hyperon 0.2.10. Model-written MeTTa runs only in `sandbox_exec.py`: a separate process with a 512 MiB
Job Object cap and a timeout, after a blocklist rejects Python-bridge and module forms.

| File | Contents |
|---|---|
| `metta_gym.py` | v1 families: eval, query, define. Vanilla Inky scored 46/48 on held-out, so v1 is retired. |
| `metta_gym2.py` | v2 families: sw_sim (simulate this repo's storyworld engine), eval2, define2, repair |
| `tasks_20261128/`, `tasks2_20261128/` | v1 and v2 splits (48 held-out generated first, 24 dev, 96 train) |
| `../../tests/test_inky_metta_gym.py` | reference answers verify, wrong and buggy answers fail, sandbox blocks and timeouts, disjoint splits |

    python metta_gym2.py generate --out DIR --counts train=24 dev=6 heldout=12
    python metta_gym2.py verify < requests.jsonl > results.jsonl

Trainer, receipts and results:
[LoopedTransformers `research/inky-metta-01`, `research_gym/inky_metta_01/REPORT.md`](https://github.com/MoralityLabAI/LoopedTransformers/blob/research/inky-metta-01/research_gym/inky_metta_01/REPORT.md).
On the 48 held-out v2 tasks: vanilla 32/48, cost-sensitive GSPO 33/48, verified SFT 34/48. define2 stayed at 2/12
for all three: Inky does not use equation-head pattern matching on Cons/Nil.

Known engine mismatch: `rules/social.metta` defines `(steal $thief $victim $object)`, but the top-level README
episode calls `(steal Bob Bread Alice)`.
