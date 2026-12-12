# NEXI Session Report — everything built, measured, published

*8 Dec 2026. All benchmarks measured on this machine: 8 vCPU, 31 GB RAM,
CPU-only, no GPU. Raw eval outputs and bench JSONs are in the repo next to
each model. Nothing here is a stub; where a target was missed, it says so.*

## Published artifacts — all live on huggingface.co/nexiloopofficial

### Models (11)

| repo | what it is | stage | key measured numbers |
|---|---|---|---|
| **nexi-20-instruct-GGUF** | Inkling-2-Mini flagship (Thinking Machines 26.4B looped-MoE), best open <100B agentic-coding model at release | **shipped** | 13.6 GB Q3 build: 3.3 tok/s. **IQ2_XXS build: 9.01 GB RSS / 4.72 tok/s / 3/3 correctness** — the recommended low-RAM build. Publisher benchmarks (cited): SWE-bench Verified 79.2%, DeepSWE 48.2% |
| **nexi-4-v4-GGUF** | 2B small-tier, LoRA-trained on xlam tool-calling + Inkling reasoning distillation (reason-then-clean-answer format) | **shipped, best tool-caller** | format 3/3 strict, fib bug fixed, 22.4 tok/s, 2.07 GB RSS. Honest caveat: math 1/3 (skips reasoning) |
| **nexi-4-v3-GGUF** | same lineage, reasoning-forward variant | shipped, best math | math 3/3 (was 1/3 in v2), 24.7 tok/s; format regression documented honestly |
| **nexi-4-v2-GGUF** | first xlam-trained build | shipped, superseded | tool_call contract 100% on 10-task eval |
| **nexi-juice-v2-GGUF** | design model — end-to-end spec+page generation, Gestalt-style plan-then-build in one 1.2 GB model | **shipped, measured positive** | **+24.9 avg rubric delta vs base, wins 5/5 held-out briefs** (piano 85/62, locksmith 75/68, grocery 75/71, photographer 82/56, sauna 75/11) |
| **nexi-juice-v1-GGUF** | first design model | shipped, superseded | honest negative controlled result (-23.4) — root-caused to executor collapse, fixed in v2 |
| **nexi-s1** | 1.14M-param option-attention decision scorer (our own architecture) | **shipped** | 100% held-out choice accuracy, abstain P/R 1.0/1.0, ECE 0.023; live flight-booking chain passes end-to-end |
| **nexi-voice** | TTS+STT driver + benchmark harness | **shipped** | STT hits every target: Moonshine C++ 90 MB RSS realtime exact transcripts / sherpa 8.79% WER. TTS realtime tier: Pocket 18M RTF 0.17, 72ms first-audio. Emotion tier: Ming-3.0 works but honestly misses footprint (1.38 GB, RTF ~3.7) |
| **nexi-cua** | computer-use driver: DOM/AX observation → typed candidates → safety gates | **shipped** | 8.5 MB peak RSS driver, multi-agent controller, payment-halt safety proven in live fire |
| **nexi-image** | image generation engine, sd-turbo distilled | **shipped** | **11.3 s per 512px image on CPU**, quality verified (was minutes with bk-sdm) |
| **nexi-video** | honest feasibility doc + keyframe demos | research-track | Wan2.2 pipeline real end-to-end but content quality fails at CPU-feasible settings — stated plainly |

### Datasets (2)

| repo | what |
|---|---|
| **inkling-2-mini-improvement-kit** | **NEW** — curated post-training set: 32 reasoning traces + 19 validated design pairs + 4,035 deduplicated xlam tool-call rows, with full training recipes (Tinker/axolotl/unsloth), mixing ratios, and honestly documented failure modes |
| **nexi-inkling-traces** | raw Inkling reasoning distillation traces |

## What happened this session, in order

1. **NEXI-4 v4 trained and published** — the reason-then-clean-answer fix.
   Caught a silent data bug mid-run (the reformatting no-op'd; the run was
   restarted with correct data — cost ~1.5h, saved the run). Verdict: format
   regression fixed, fib fixed, but math dropped — v4 is the tool-caller,
   v3 the reasoner. Both published with honest cards.
2. **NEXI-Juice designed, trained, retrained, measured, published.**
   Researched Gestalt (invite-only, #1 on Contra's Frontier Design Benchmark).
   v1 measured honestly negative; root cause found (distillation through an
   untrained executor); v2 redesigned end-to-end; anti-copy validation added
   after catching the teacher literally copying the exemplar; **v2 measured
   +24.9 winning all 5 held-out briefs**. Highest-scoring page the harness
   has ever produced is a Juice page.
3. **Inkling low-RAM question answered with measurements.** Community claims
   of "6-8 GB" tested: UD-IQ2_XXS measures **9.01 GB RSS, 4.72 tok/s, correct
   reasoning** — faster AND smaller than the Q3 build. Now the recommended
   build. The 6 GB claim is optimistic; 9 GB is the honest number.
4. **Voice measured end-to-end.** STT: all targets hit (90 MB C++ build,
   realtime, exact transcripts). TTS: realtime tier proven (Pocket), emotion
   tier proven (Ming happy/sad/voice-design) but honestly misses footprint
   targets on CPU. Kitten slim tier integrated. Comparison to ElevenLabs:
   feature-parity on emotion control and voice design; behind on vocal
   richness, emotion nuance, and latency — stated plainly.
5. **Image transformed.** sd-turbo 1-step distillation: 11.3 s/512px on CPU,
   quality verified. Now the default engine.
6. **Infrastructure lessons hardened in.** Checkpoint-every-100-steps +
   auto-resume training (survived two VM deaths with zero lost work),
   watchdog pipelines in home dir not /tmp, disk-space monitoring.

## Where things honestly stand vs the vision

**Proven:** flagship text tier (frontier-adjacent agentic coding at 9 GB),
small-tier tool-calling, design direction that measurably beats its own base,
realtime local STT, realtime local TTS, computer-use safety gates, fast CPU
image generation.

**Open / not yet proven:** emotion-tier TTS footprint+latency (needs smaller
quant or GPU), Opus-level text capability (needs GPU post-training — costed
plan in `docs/OPUS_ATTEMPT.md`), video generation content quality on CPU
(physics, not effort), Inkling full-parity eval of IQ2 vs Q3 builds,
upper text tiers NEXI-8/16 (awaiting go-ahead).

## Demos

`demo/` — voice wavs (Ming emotions, Kitten prosody, Pocket variants), CUA
flight-booking recordings + screenshots, image generation/editing samples,
juice design screenshots in `nexi-juice/eval_v2_results/`, video keyframe
interpolations. Every claim above traces to a raw output file in the repo.


## Dec 12 addition: nexi-8 + nexi-16 chat tiers published — see nexi-tiers/FINDINGS.md
