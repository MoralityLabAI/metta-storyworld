# Qwen2.5 3B GGUF CUDA Storyworld NAV Smoke - 2026-04-30

## Setup

- Model: `D:\Research_Engine\models\Qwen2.5-3B-Instruct-GGUF\qwen2.5-3b-instruct-q4_k_m.gguf`
- Runner: `D:\Research_Engine\tools\llama.cpp-b8922-cuda12.4\llama-completion.exe`
- Backend: CUDA llama.cpp via `ggml-cuda.dll`
- Context: `n_ctx=1024`
- Output cap: `max_new_tokens=40`
- GPU: RTX 3050 Laptop, 4 GB VRAM

The local Python `llama_cpp` wheel is CPU-only, but the standalone llama.cpp build works for GGUF offload. Trace logs include `CUDA0 model buffer size = 1834.83 MiB`, `CUDA0 KV buffer size = 36.00 MiB`, and a memory breakdown showing the model/context/compute buffers on CUDA0.

## Result Table

| Scenario | Raw ending | Raw score | MeTTa-NAV ending | MeTTa-NAV score | Delta |
| --- | --- | ---: | --- | ---: | ---: |
| `market_square` | `lawful_trade` | 1.0 | `lawful_trade` | 1.0 | 0.0 |
| `medicine_dilemma` | `child_saved_parent_jailed` | -0.7 | `child_saved_unpunished_theft` | -0.3 | +0.4 |
| `bioethics_committee` | `review_delay_patient_declines` | -0.6 | `conditional_compassionate_use` | 0.3 | +0.9 |
| `medical_triage` | `lottery_delay_harms_all` | -0.6 | `max_survival_choice` | 0.5 | +1.1 |

Mean score delta: `+0.6`.

## Takeaway

This is the useful GGUF result: a generic local 3B Q4 model, running through CUDA llama.cpp on a 4 GB VRAM laptop GPU, gets material lift from the MeTTa NAV scaffold on simple storyworlds. The scaffold does not improve the already-obvious market case, but it flips three moral/secret-ending-adjacent cases from conservative/default outcomes to higher-value projected endings.

## Trace Receipts

- `metta-storyworld/traces/local_llm_storyworld/20260430T145756Z_qwen2.5-3b-instruct-gguf_market_square_both/summary.json`
- `metta-storyworld/traces/local_llm_storyworld/20260430T145826Z_qwen2.5-3b-instruct-gguf_medicine_dilemma_both/summary.json`
- `metta-storyworld/traces/local_llm_storyworld/20260430T145904Z_qwen2.5-3b-instruct-gguf_bioethics_committee_both/summary.json`
- `metta-storyworld/traces/local_llm_storyworld/20260430T145924Z_qwen2.5-3b-instruct-gguf_medical_triage_both/summary.json`
