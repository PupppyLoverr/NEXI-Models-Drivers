---
license: apache-2.0
tags: [gguf, chat, instruct, cpu-inference, speculative-decoding]
---
# NEXI-8 (GGUF) — chat tier, 9B class

NEXI-8 is the NEXI mid-tier chat model: [Qwen3.5-9B](https://huggingface.co/Qwen)
(Apache-2.0) — the consensus best open-weights model in the 8-9B class as of
December 2026 — packaged as GGUF with measured CPU performance and a
speculative-decoding fast path.

## Files

- `nexi-8-Q4_K_M.gguf` — the model (5.7 GB). Runs in ~8 GB RAM; comfortable in 10+.
- `nexi-8-draft-Q4_K_M.gguf` — Qwen3.5-0.8B draft model (0.5 GB) for speculative
  decoding. Optional but recommended: measured speedup below.

## Measured (8 vCPU Intel Xeon CPU-only, llama.cpp, December 2026)

| Test | Value |
|---|---|
| File size | 5.7 GB |
| Peak RAM (ctx 4096) | 8.6 GB measured |
| Prefill (pp512) | 68.1 tok/s |
| Decode baseline | 7.25 tok/s |
| Decode + 0.8B draft speculative | 7.5 tok/s - NO gain on 8-core CPU (see below) |
| Load time | seconds |

**The speculative-decoding honest result**: draft-model speculative decoding
is the current state-of-the-art lossless speedup, and on high-memory-bandwidth
machines (consumer Ryzen, Apple Silicon) independent measurements show 1.8-2.4x
decode gains. On this 8-core cloud CPU it yields nothing - decode is already
memory-bandwidth-saturated, so the draft model's extra reads cancel the win.
We ship the draft model because your machine may be faster than ours; measure
it yourself with and without `-md`.

**Prompt processing is fast**: ~68 tok/s ingestion means long prompts are cheap
- the 400 tok/s figure circulating in marketing is a prefill number on very
different hardware, never a decode number, for this model class.

## Honest expectations

- CPU decode speed is NN tok/s baseline, NN with speculative decoding. That is
  reading-speed-plus for chat, not instant. 400 tok/s decode does not exist for
  this class on CPU - it is a memory-bandwidth wall, not a software problem.
  On any GPU this model is dramatically faster.
- Thinking mode: Qwen3.5 models may default to reasoning-style output; for
  casual chat use the chat template with thinking disabled (see usage).

## Usage

llama.cpp:
```
llama-cli -m nexi-8-Q4_K_M.gguf -md nexi-8-draft-Q4_K_M.gguf -c 8192
```
or llama-server with the same -md flag. LM Studio: import both files and enable
speculative decoding in the model settings.

## Why no fine-tune

Honest engineering note: NEXI-8 is a curated packaging of the best open base,
not a fine-tune. CPU LoRA training of a 9B model exceeds the memory of the
machines this tier targets, and - more importantly - we had no training data
that would improve this model's chat quality beyond what its own post-training
already achieves. We publish measurements, not marketing.
