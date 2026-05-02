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

## Next Safe Step

Do not retry llama.cpp directly on this pack until we add a smaller prompt
profile and a separate VRAM smoke. The useful next benchmark is a dry
`nav_semantic`/TRM-MCP policy that chooses from visible option text without
loading a local GGUF model.
