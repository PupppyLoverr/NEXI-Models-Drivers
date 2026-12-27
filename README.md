# NEXI

NEXI is an open, fully-local model ecosystem: small frontier-quality models that
run on ordinary hardware — no cloud, no API key, no GPU required for inference.

Goal: the best open local model in every modality we ship. Each model is named
NEXI, trained or adapted on the latest open data and techniques, and published
with measured — not claimed — benchmarks.


## Flagship result — the Juice design line

**[nexi-juice-v5-8b](https://huggingface.co/nexiloopofficial/nexi-juice-v5-8b-GGUF): a Qwen3-8B fine-tune that generates complete, self-contained designed web pages from one-line briefs — entirely on CPU.** Trained across five iterations of validated-data refinement; crowned by multi-seed statistical evaluation replicated on two independent machines.

**[Live gallery → real unedited outputs in your browser](https://huggingface.co/spaces/nexiloopofficial/nexi-design-gallery)**

| axis | v4r4 champion (4B, 2.5GB) | v5 ck225 (8B, 5GB) |
|---|---|---|
| design rubric mean (multi-seed) | 89.1 | 89.1 — exact tie |
| rendered WCAG contrast | 85.5% | **90.6%** |
| worst-page contrast | 29% | **60%** |
| copy-loop violations | 8/20 pages | **4/20** |
| vs untrained base | — | **89 vs 60 rubric, floor 73-80 vs 0.6, zero degenerate collapses** |

Honest limitations documented and measured: copy circularity residual (the #1 weakness), rubric inflation ~5-8pts, and the key scientific finding — student capacity no longer binds quality, training data does. Full evidence: [docs/design-lab/V4_REPORT.md](docs/design-lab/V4_REPORT.md).

## Published models

All Apache-2.0 at [huggingface.co/nexiloopofficial](https://huggingface.co/nexiloopofficial) — design (juice v5/v4/v3r2), generalist text (nexi-4/8/16/20/35), voice (NEXI-Caramel-2 + agent), computer-use (nexi-cua, nexi-s1), media drivers (image/video/voice). Full index: [docs/MODEL_CATALOG.md](docs/MODEL_CATALOG.md).

## The ecosystem

| Model | Job | RAM target |
|---|---|---|
| NEXI-4 | text + code + tools | 4 GB |
| NEXI-8 | text + code + tools + vision | 8 GB |
| NEXI-16 | text + code + tools + vision | 16 GB |
| NEXI-20 | text + code + tools + vision | 20 GB |
| NEXI-28 | text + code + tools + vision | 28 GB |
| NEXI-32 | flagship text + code + tools + vision | ≤32 GB, targeting ~21 GB |
| NEXI-Voice-TTS | real-time text-to-speech | <1 GB |
| NEXI-Voice-STT | real-time streaming speech-to-text | <2 GB |
| NEXI-S1 | typed decision model (no text generation) | <1 GB |
| NEXI-CUA | computer-use + browser-use agent system | desktop |
| NEXI-Image | image generation and editing | 1–6 GB |
| NEXI-Video | video generation and editing | research track |

Everything above ships local weights, a local driver, a reproducible benchmark,
and an honest ledger of what is and is not verified.

## Docs

- [docs/RESEARCH.md](docs/RESEARCH.md) — the open-source landscape this is built
  on, dated November 2026.
- [docs/MASTER_PLAN.md](docs/MASTER_PLAN.md) — model-by-model plan, bases,
  training budgets, phases and quality gates.

## Working rules

1. **Measured, not claimed.** Every advertised number comes from a run on this
   repository's hardware, recorded with input, revision and settings. Published
   third-party numbers go in a separate table.
2. **Smallest that wins.** Pick the smallest base that beats the target
   benchmark; shrink it further with quantization before shipping.
3. **Honest scope.** A driver around an upstream model says so. A smoke test is
   not a quality result. A subset eval says its n.
4. **Local after setup.** Downloads are explicit, pinned and hashed. Inference
   needs no account, network or GPU.
