# NEXI Design v4 — 4B Student Report (Dec 12-13)

## Result

**nexi-juice-v4-ck150** (Qwen3-4B-Instruct-2507 + LoRA on the validated 39-brief design teacher mix):

| model | rubric avg (10 held-out briefs) | floor | degenerate collapses |
|---|---|---|---|
| untrained Qwen3-4B base | 60.1 (erratic: 0.6-78.9) | 0.6 | yes (one near-zero) |
| **v4 ck150 (winner)** | **88.4** | **79.8** | **zero** |
| v4 ck250 | 45.6 | 3.0 | five of ten |
| v4 ck350 | 79.7 | 3.0 | one of ten |
| reference: v3r2 (2B champion) | 87.4 | 66.5 | zero |
| reference: 2B base | 39.0 | — | yes |

Same harness, same briefs, temp 0.7, controlled against the model's own base.

## What improved vs the 2B champion

- **Floor +13.3 points** (79.8 vs 66.5): consistency is the real win — worst page is still a coherent, designed page
- Zero degenerate outputs at the winning checkpoint
- Average roughly level (+1.0, within noise) — but the 2B was at its capacity ceiling; 4B has headroom for more data
- Visually verified on real browser renders: distinct concepts per brief (botanical dark-green for a plant app, cream/amber editorial for a bakery, ink/cream editorial for a sound designer), no layout collapse, working grids, media queries present, 160-192 words of copy per page

## Honest weaknesses (unchanged from v3, some worse)

- Copy is repetitive within pages — small-model artifact ("the credits are the warranty" hammered 5x on one page)
- Palette diversity across briefs narrower than ideal — cream/amber/ink recurs
- ck250 degeneration shows the overfitting cliff is still real: more training made things WORSE before recovering partially at ck350 — early checkpoint selection remains mandatory, not optional
- Rubric-inflation caveat from v3 still applies; visual verification is part of the evidence standard
- One intermittent 3.0 collapse at ck350 even when most pages strong — instability grows with training

## Training improvements discovered this round (apply to ALL future training)

1. **bf16 is catastrophic on this CPU** (no AVX512-bf16): 36s vs 89ms for a 2048³ matmul — 400x slowdown, single-threaded scalar fallback. fp32 is mandatory. (bf16 was silently sabotaging every large-model attempt.)
2. **Threading bug fixed**: `torch.set_num_threads(torch.get_num_threads())` is a no-op; explicit thread count + OMP_NUM_THREADS gets all 8 cores (750% CPU vs 100%).
3. **Qwen3.5-4B/9B are hybrid linear-attention** — the reference fallback is inherently serial, untrainable on CPU at any threading. Dense Qwen3-4B-Instruct-2507 is the CPU-trainable alternative. Check config.json for `linear` keys before choosing a base.
4. Net result: 4B fp32 dense trained at ~85-100s/step (seq 2176) — faster per-step than the original 2B run. 360 steps in 8.7h overnight.

## Perf (measured, llama.cpp, this 8-core box)

- 2.32 GiB Q4_K_M file, **11.9 tok/s decode, 66 tok/s prompt** — above reading speed, fits any machine that runs the 2B

## Evidence

- `v4-evidence/eval_ck{150,250,350}.json` — full per-brief scores, checks, functional probes
- `v4-evidence/demo_*.png` — rendered desktop screenshots of ck150 pages
- artifact: `nexi-juice/v4/juice_v4_ck150_q4km.gguf` (winner), base control `base_4bi_q4km.gguf`
