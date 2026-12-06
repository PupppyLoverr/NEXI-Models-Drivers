# NEXI flagship — Inkling-2-Mini measured (2026-11-24)

Model: `thinkingmachines/Inkling-2-Mini` (26.4B total / 3.4B active,
looped-MoE, Apache-2.0, multimodal) via `unsloth/Inkling-2-Mini-GGUF`
`UD-Q4_K_M` (16.6 GB file), llama-cpp-python 0.3.38, CPU 8 threads.

## Measured on this machine (8 vCPU, 31 GB, CPU only)

| Metric | Value |
|--------|-------|
| GGUF size | 16.6 GB |
| Peak RSS | 13.1 GB (incl. ctx) |
| Cold load | 17.4 s |
| Generation (uncontended) | ~1.0 tok/s |
| Generation (sharing CPU w/ LoRA job) | 0.06 tok/s |
| Sample quality | correct, clean Fibonacci impl + explanation |

## Reading — honest

- **It runs locally on our target hardware** — 13.1 GB peak on a 31 GB box
  clears the 20 GB tier goal with headroom. Your "flagship that fits" thesis
  is real.
- **It is NOT interactive-fast on CPU**: ~1 tok/s clean. Good enough for
  offline/agentic batch reasoning, eval runs, and as a distillation teacher
  — not good enough for a snappy chat UI on CPU-only machines.
- **The quality bar is intact**: the output is visibly stronger than any
  sub-8B model we ran (correct code, correct explanation, zero rambling) —
  consistent with published results putting it above every open <100B model
  on agentic/coding benchmarks.
- **Fine-tuning reality**: 26.4B NVFP4 looped-MoE cannot be LoRA-trained on
  a 31 GB CPU box. Its NEXI roles: (a) shipped flagship GGUF for 20 GB
  installs, (b) distillation teacher for the small tiers, (c) eval judge.

## Open work
- mmproj vision path (multimodal input via GGUF) — files exist in the repo
- small in-house held-out eval vs the published claims
- streaming driver so 1 tok/s is at least incremental UX

## UD-Q3_K_XL — smaller build, measured (2026-11-24)

`unsloth/Inkling-2-Mini-GGUF` `UD-Q3_K_XL` (13.6 GB file), same machine,
clean uncontended run of `scripts/inkling_quant_check.py` (4 fixed prompts).

| Metric | UD-Q4_K_M | UD-Q3_K_XL |
|--------|-----------|------------|
| GGUF size | 16.6 GB | 13.6 GB (-18%) |
| Peak RSS | 13.1-16.9 GB | 14.77 GB |
| Cold load | 17.4 s | 2.6 s |
| Generation (uncontended) | ~1.0 tok/s | **3.3 tok/s** |

Prompt outputs verified by hand: 17*23 = 391 (correct arithmetic shown),
correct two-pointer merge of sorted lists, correct process/thread
explanation, professional rewrite. **No visible quality regression** on
this prompt set.

Honest read: Q3_K_XL measured ~3x faster than Q4's uncontended run —
plausible (less dequant work per token) but the Q4 number came from an
earlier run under some load, so treat 3x as an upper bound, not a settled
ratio. Both quants are publisher builds; local requant from Q4 is not
possible ("requantizing from q8_0 is disabled"). Q3_K_XL is now the
default ship recommendation for the 20 GB tier; Q4_K_M stays the
higher-fidelity option. Distill-trace generation for the small tiers is
the remaining Inkling item.

## UD-Q2_K_XL (8.7 GB) — first measurements 2026-11-26

The 6-8 GB Inkling build people reference exists: `unsloth/Inkling-2-Mini-GGUF`
`UD-Q2_K_XL` = 8.7 GB file (also `IQ2_XXS` = 7.0 GB). Verified in
llama-cpp-python 0.3.38: loads in ~1.4 s, correct outputs (capital/math/code
spot checks pass).

**Honest speed warning:** first measured run — while sharing the box with a
training job — came out at 0.13 tok/s, an order of magnitude below Q3_K_XL's
contended numbers. Either memory-bandwidth contention hits the smaller quant
harder, or the dynamic-quant tensor mix falls onto slow CPU kernel paths in
current llama.cpp builds. Clean uncontended measurement queued for when v4
training finishes; the Q3_K_XL build remains the recommended ship until then.

Update (same day, measured on-process): Q2_K_XL steady RSS **9.6 GB** (2k ctx),
load peak 12.5 GB. The community "6-8 GB RAM" claim is optimistic —
realistically 10-12 GB with context. IQ2_XXS (7.0 GB file) would land ~8 GB
steady. Quality spot-checks pass at temperature 0 (capital + math correct).

## UD-IQ2_XXS measured (2026-12-06, this machine, uncontended)

| metric | IQ2_XXS | Q3_K_XL (prev. recommended) |
|---|---|---|
| file size | 8.49 GB | 13.6 GB |
| peak RSS | **9.01 GB** | 14.77 GB |
| speed | **4.72 tok/s** | 3.3 tok/s |
| correctness spot-checks | 3/3 pass | pass |

IQ2_XXS is now the **recommended build**: faster AND smaller, reasoning behavior intact on spot checks (raw outputs in `bench_iq2_xxs.json`). The "6-8 GB RAM" community claim measures at 9 GB RSS in practice with context — still a 5.8 GB reduction vs Q3_K_XL. Caveat: spot-checks only; full quality-parity eval on the 12-task suite is open.
