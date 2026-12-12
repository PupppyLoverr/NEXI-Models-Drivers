---
license: apache-2.0
tags: [gguf, chat, instruct, cpu-inference, speculative-decoding]
---
# NEXI-16 (GGUF) — quality tier, 12-16B class

NEXI-16 is the NEXI upper-mid chat model: [Gemma 4 12B IT](https://huggingface.co/google)
- the top-scoring open model that fits a 16 GB memory budget (OpenWeights Bench
overall 98.6, rank range 1-14 of 238 models, December 2026) - packaged as GGUF
with measured CPU performance and a speculative-decoding fast path.

## Files

- `nexi-16-Q4_K_M.gguf` - the model (7.1 GB). Fits in 8-10 GB RAM tight,
  comfortable in 12-16.
- `nexi-16-draft-Q4_K_M.gguf` - Gemma 4 E2B IT draft (1.2 GB) for speculative decoding.

## Measured (8 vCPU Intel Xeon CPU-only, llama.cpp, December 2026)

| Test | Value |
|---|---|
| File size | 7.1 GB |
| Peak RAM (ctx 4096) | 13.3 GB measured |
| Prefill (pp512) | 41.2 tok/s |
| Decode baseline | 5.6 tok/s |
| Decode + E2B draft speculative | 5.4 tok/s - again no gain on 8-core CPU |
| Load time | seconds |

**RAM honesty**: at ctx 4096 this model peaks at 13.3 GB - comfortable in a
16 GB machine, NOT in 8-10 GB at that context. To squeeze into 8-10 GB:
reduce context to 1024-2048 (`-c 2048`) which cuts the KV cache roughly in
half. The name NEXI-16 is the tier it is designed for: 16 GB machines,
fast; 8-10 GB machines, usable with reduced context.

## Honest expectations

Same physics as every CPU tier: decode is memory-bandwidth bound. Numbers above
are what this machine actually does. The 16 in the name is the RAM tier it is
built for - it can squeeze into 8-10 GB with careful settings (lower context).

## Usage

```
llama-cli -m nexi-16-Q4_K_M.gguf -md nexi-16-draft-Q4_K_M.gguf -c 8192
```

## Why no fine-tune

Same honest note as NEXI-8: this is a curated packaging of the best open base
in its class with independent measurements. Fine-tuning a 12B model on CPU is
not viable at any quality bar worth shipping, and the base model's own
post-training is stronger than anything we could add without GPUs.
