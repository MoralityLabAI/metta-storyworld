# Smoke Test: Two-Step Episode

This repository ships with a single tiny episode:

1. `Bob` steals `Bread` from `Alice` in `Market`
2. `Guard1` arrests `Bob` and sends him to `Jail`

## Run

```powershell
python bridge/run_episode.py
python -m unittest tests.test_smoke
```

## What It Produces

- `traces/episode.jsonl`
- `traces/episode_replay.metta`

## What To Inspect

Step 1 should record:

- `(steal Bob Alice Bread)`
- a theft norm violation for `Bob`
- a trust delta against `Bob`
- a visibility fact that lets `Guard1` know Bob is the thief
- an explicit `(arrest-ready Guard1 Bob)` fact for downstream sanction logic

Step 2 should record:

- `(arrest Guard1 Bob)`
- Bob relocated to `Jail`

## If MeTTa Does Not Execute Cleanly

This starter intentionally leaves small `TODO` notes where current Hyperon APIs may differ.
If your local `metta` runtime rejects a helper form:

1. open `traces/episode_replay.metta`
2. update the helper syntax in the MeTTa files
3. rerun the smoke command

The exported replay script is the canonical artifact for debugging runtime differences.
