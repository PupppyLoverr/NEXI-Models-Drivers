# NEXI-Design-27 — GPU training plan (ready to execute on approval)

## Why
Juice-1 is 27B. Our current design model is 2B. Qwen3.8-27B (Apache-2.0, dense,
Aug 2026) is the same parameter class as Juice-1 and the correct base for parity.
CPU training of 27B is physically impossible here (bf16 weights alone = 54GB > 31GB RAM).

## What is already done (zero cost)
- Teacher dataset validated and in repo: nexi-juice/v3/teacher_pairs_v3.jsonl
  (38 category-complete pairs, anti-copy validated, the exact data that produced
  the measured 87.4 avg on the 2B student)
- Mix builder, eval harness, layout probe, dual-evidence standard — all in repo
- Training lessons codified: 75 steps not 150, x3 duplication not x6, temp 0.7,
  gradient checkpointing, checkpoint every 25 steps

## What the GPU job looks like
- Hardware: 1x GPU with 48GB (A6000/A40/L40) — vast.ai/RunPod ~$0.4-0.8/hr
  (24GB card possible with QLoRA but riskier; 48GB LoRA fp16 is the safe path)
- Steps: 75-100 at seq 2048, batch 1, grad-ckpt on — est 20-35s/step -> 25-60min training
- Merge + GGUF export on the same box: +20-30min
- Total wall ~1.5h, total cost roughly $1-2.50
- Then: download GGUF here, run the same dual-evidence eval (10 held-out briefs
  + bonus categories), compare against the 2B's 87.4 honestly

## Inference footprint of the result
27B Q4_K_M ~15.6GB file. Chat-tier speed on CPU ~3-4 tok/s (dense model) —
but design generation is a batch task not chat, so speed is acceptable.
Fits a 16GB machine tightly, 24GB comfortably.

## Decision needed from user
Approve ~$3 max GPU spend + provide vast.ai/RunPod API key or spin up a box
and hand me SSH access. Everything else is ready.
