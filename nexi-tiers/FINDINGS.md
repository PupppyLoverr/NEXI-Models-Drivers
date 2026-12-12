# NEXI-8 / NEXI-16 — research + measurement findings (Dec 2026)

## Model selection (researched, not guessed)
- NEXI-8 = Qwen3.5-9B (Apache-2.0): consensus best open 8-9B class chat model
  (GPUwerk Dec 2026 pick, promptquorum real-time-chat pick, BFCL-V4 66.1 /
  TAU2 79.1 vendor numbers for the 9B).
- NEXI-16 = Gemma 4 12B IT: top-scoring open model that fits a 16GB budget on
  OpenWeights Bench — overall 98.6, rank range 1-14 of 238 ranked models.
  Alternatives considered: Qwen3-14B (overall 93.7 — lower), Gemma4 E4B
  (95.5 but smaller tier).

## Measured here (8 vCPU Xeon, CPU-only, llama.cpp a48159c, no GPU)
| | NEXI-8 (9B Q4_K_M) | NEXI-16 (12B Q4_K_M) |
|---|---|---|
| file | 5.7 GB | 7.1 GB |
| peak RAM ctx4096 | 8.6 GB | 13.3 GB |
| prefill pp512 | 68.1 tok/s | 41.2 tok/s |
| decode tg128 | 7.25 tok/s | 5.61 tok/s |
| decode + draft speculative | 7.5 tok/s (no gain) | 5.4 tok/s (no gain) |

## Honest negative: speculative decoding on few-core CPU
Draft-model speculative decoding is the current lossless-speedup SOTA and
shows 1.8-2.4x on high-bandwidth consumer hardware (malkin measurements,
Ryzen 9800X3D). On this 8-core cloud VM it yields zero or negative gain on
BOTH tiers — decode is memory-bandwidth saturated, the draft's extra reads
cancel the win. Shipped anyway: user machines differ; measure with/without -md.

## The 400 tok/s claim — physics, honestly
400 tok/s DECODE does not exist for 8-16B dense models on CPU — decode reads
all weights once per token: 5.7GB x 400 tok/s = 2.3 TB/s memory bandwidth,
40x beyond the fastest desktop memory (50-100 GB/s). Even GPUs: a 4090
(1 TB/s) theoretically caps ~175 tok/s for this size. The 400 figure exists
only for PROMPT PREFILL on small models on high-end CPUs (malkin: 513 tok/s
prefill on 4B). Marketing conflates the two. What this machine actually does
is in the table.

## Thinking mode
Both base models reason by default. For chat, disable with
--chat-template-kwargs '{"enable_thinking":false}' — verified: clean direct
answers, quality demos in this directory.

## Data integrity incident
First E2B draft copy silently truncated (1.18GB vs real 3.1GB) — load failure
"tensor data not within file bounds" diagnosed to a bad cache-mediated copy;
direct re-download fixed it. Lesson: verify GGUF by loading, not file size.
