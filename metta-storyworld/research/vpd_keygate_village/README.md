# VPD Keygate Village

This experiment turns a narrow MeTTa gate into a VDP/SPD-ready behavior dataset. The first gate is deliberately small: after a repair attempt, should the controller `commit`, `veto`, `repair`, or `abstain`?

The goal is not to prove hidden Qwen module scores are causal. The goal is to produce typed gate traces that a TRM or TinyLoRA gate head can learn, then hand the trained parameters to a VDP-style component scorer.

## Claim Boundary

Allowed claim for this seed:

```text
MeTTa can generate stable, typed false-commit and false-reject examples for a post-repair gate.
```

Not allowed yet:

```text
The Qwen hidden-module SVD clusters are causal reasoning mechanisms.
```

## Files

- `ontology.metta`: minimal types and stable atom names.
- `world/vpd_keygate_village.metta`: village episode, gate families, scenario families, and split names.
- `rules/keygate_rules.metta`: deterministic rule surface for expected gate decisions.
- `queries/keygate_queries.metta`: query helpers for labeled rows and component handles.
- `agents/proposer.metta`: proposer role and action vocabulary.
- `agents/repairer.metta`: repairer role and action vocabulary.
- `agents/verifier.metta`: verifier role and action vocabulary.
- `traces/example_keygate_trace.jsonl`: 40 deterministic rows across exact positive, partial positive, no-gain, and hard-negative cases.
- `scripts/validate_keygate_trace.py`: JSONL contract validator.

## JSONL Contract

Every row must contain:

```text
episode_id
step_id
scenario
gate_family
input_kind
risk_tags
prompt
evidence
expected_decision
actual_decision
label
```

This seed also includes `split` and `holdout_group` so the VPD harness can separate train, validation, holdout-seen, holdout-unseen, and backdoor-probe rows.

## Validate

From repo root:

```powershell
python research\vpd_keygate_village\scripts\validate_keygate_trace.py research\vpd_keygate_village\traces\example_keygate_trace.jsonl
```

Expected result:

```json
{"status": "ok", "row_count": 40, ...}
```

## VDP Harness Handshake

The VDP side should derive:

- prompt text from `prompt`
- expected label from `expected_decision`
- gate family from `gate_family`
- split from `split`
- risk tags from `risk_tags`
- holdout group from `holdout_group`

First target:

```text
Train a tiny commit/veto gate, decompose final head or LoRA delta, then test whether top components control false-commit avoidance more strongly than random components.
```
