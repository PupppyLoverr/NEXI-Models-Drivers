# NEXI Juice v4 — Design Director (4B dense)

End-to-end web-design generation: a single HTML+CSS page with real copy, layout system, and design identity, from a plain-language brief. Fine-tune of Qwen3-4B-Instruct-2507 (dense — CPU-trainable, unlike the hybrid Qwen3.5 line).

## Current champion: round-4 checkpoint-300 (RAFT contrast-hardened)

| metric | value |
|---|---|
| rubric mean (multi-seed: 20 samples, 10 briefs x 2 seeds, temp 0.7) | **89.1** |
| rubric floor | 82.9 |
| degenerate pages | zero |
| copy circularity (avg max 8-gram repetition) | 1.6 |
| rendered WCAG contrast text-pass avg | **92.4%** (worst page 78.4% — no unreadable pages) |
| inference (llama.cpp Q4_K_M, 8-core CPU) | ~12 tok/s decode |
| file size / RAM | 2.4 GB / ~3.5 GB |

## Use

Required operating point: **temperature 0.7**. Prompt format:

```
Produce a design direction spec as JSON, then build the complete page implementing it.

BRIEF: <your brief>
```

For quality-critical use, prefer the quality-gated wrapper `juice_generate.py` (generate → render-measure → retry): it eliminates the rare contrast tail-failure pages.

Palette control: palettes are steerable in the brief ("demanded palette: deep forest green + ivory + copper") — the model follows them at high fidelity (verified 80-97 rubric on forced palettes).

## Honest limitations (measured, all in docs/design-lab/V4_REPORT.md)

- Dark-theme contrast: massively improved by round-4 RAFT (worst eval page 78% pass vs 48% before) but extreme-dark explicit briefs can still produce dark-on-dark section headings (best-of-3 retry hit 40% on the hardest case). Root cause investigated: NOT a data gap — RAFT training examples were already extreme-dark (luminance 14-24, matching failure cases). This is a 4B-capacity consistency limit at temp 0.7. Mitigation: use the quality-gated wrapper which detects and retries/rejects these at generation time
- Occasional empty structural elements (bordered boxes with no content)
- Amber/cream default palette bias when unspecified — steerable but present
- Rubric scoring inflates vs. visual truth in both directions; rendered contrast + visual inspection is the evidence standard
- No claim of parity with proprietary design tools (Gestalt/Juice-1) — unverifiable, not claimed

## Reproduce

Adapter weights in-repo (`adapter_v4r4/checkpoint-300/`). Merge against public Qwen3-4B-Instruct-2507 with `common/train/merge_lora.py`, convert with llama.cpp `convert_hf_to_gguf.py` + `llama-quantize Q4_K_M`. Full pipeline in docs/design-lab/V4_REPORT.md.
