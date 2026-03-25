# Two-step smoke episode

1. Load all `.metta` files.
2. Run Bob action:
   - `(steal Bob Alice Bread)`
3. Run Guard1 action:
   - `(arrest Guard1 Bob)`

Verify:
- Bread ownership changes
- a theft event is emitted
- a norm violation is present
- Bob is moved to Jail after arrest

## Command
```bash
python bridge/run_episode.py
```
