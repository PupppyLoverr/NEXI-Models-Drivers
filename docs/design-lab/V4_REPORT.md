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

---

# Round-2 update (Dec 13-14): more data — the overfitting cure, confirmed

Hypothesis tested: round-1's ck250 degenerate collapse (45.6, five 3.0s) was caused by insufficient unique data (38 pairs, ~9.5 exposures each). Round-2 expanded to 54 validated pairs (+16 new interleaved-category briefs, anti-repetition filter added) and retrained from scratch, same recipe otherwise.

| model | rubric avg | floor | degenerate |
|---|---|---|---|
| untrained 4B base | 60.1 | 0.6 | yes |
| round-2 ck150 | 88.3 | 80.0 | zero |
| **round-2 ck250 — NEW CHAMPION** | **89.6** | **81.2** | **zero** |
| round-1 ck250 (same training length, less data) | 45.6 | 3.0 | **5 of 10** |

**Confirmed: data volume was the binding constraint.** The exact training length that collapsed in round-1 is now the best checkpoint — the overfitting cliff moved. Includes the first perfect 100.0 score in the harness's history (urban viniculture editorial — visually verified: navy/cream editorial system, new palette family, no layout collapse). +29.5 points over the model's own base.

Honest notes: copy circularity persists in reduced form ("the vineyard is the building" loops) — next data round should target copy quality specifically. Bottom-of-page whitespace on thinner pages. Palette diversity improved (navy editorial vs cream/botanical vs ink) but cream family still recurs. Chain loop-list bug meant ck200 wasn't evaluated — harmless, the 150/250 spread answers the question.

Artifact: `nexi-juice/v4/juice_v4r2_ck250_q4km.gguf` (2.3GB). Evidence: `v4-evidence/eval_r2_ck{150,250}.json` + demo screenshots.

---

# Round-3 update (Dec 14-15): copy-quality data — circularity measurably reduced, new champion

Hypothesis tested: round-2's remaining copy circularity ("the vineyard is the building" concept loops) was a data artifact — the fix is anti-repetition-validated teacher data. Round-3 added 6 new validated pairs under a strengthened rejection filter (4-gram x3 AND 8-gram x2 both reject), retraining on 60 unique pairs (180 rows with oversampling), same recipe otherwise. 300 steps.

| model | rubric avg | floor | degenerate | avg 4gram-max | avg 8gram-max |
|---|---|---|---|---|---|
| round-2 ck250 (previous champion) | 89.6 | 81.2 | zero | 2.9 | 2.0 |
| round-3 ck150 | 85.7 | 69.3 | zero | 3.2 | 2.2 |
| round-3 ck225 | 85.7 | 55.2 | zero | 2.2 | **1.1** |
| **round-3 ck300 — NEW CHAMPION** | **92.8** | **85.0** | **zero** | 2.4 | 1.5 |

ck300 scores per brief: [86.0, 94.5, 97.9, 89.3, 96.0, 98.4, 91.8, 100.0, 85.0, 89.3]

**What improved, measured:**
- Copy circularity: verbatim 8-word-sequence repetition essentially eliminated (ck225 avg max 1.1 vs champion's 2.0; ck300 1.5). The targeted weakness is fixed.
- Rubric ceiling AND floor both up: avg 89.6 -> 92.8, floor 81.2 -> 85.0. Zero degenerate pages everywhere.
- Second perfect 100.0 in harness history (hand-thrown dinnerware studio page).
- Checkpoint sweep pattern continues the data-volume story: round-1 (38 pairs) overfit by ck250, round-2 (54 pairs) best at ck250, round-3 (60 pairs) best at ck300 — the final checkpoint. More unique data keeps pushing the overfitting cliff later.

**Honest flaws found in visual inspection (dual-evidence standard):**
- The 100.0 dinnerware page has an empty bordered box under the hero headline (missing element) — rubric inflation persists.
- The 85.0 viniculture magazine page has cramped overlapping nav links and dark-on-dark mid-section headings — real contrast failures the rubric underweights.
- Palette: amber-on-dark and cream families still dominate across briefs; diversity improved but not solved.
- ck225 was NOT better than the champion on rubric (85.7) despite the cleanest copy — checkpoint choice matters; later training recovered quality while keeping most of the circularity fix.

**Verdict: round-3 is a real, measured improvement** — highest average, highest floor, and the copy-loop weakness measurably reduced, verified visually on real renders. Champion artifact: `nexi-juice/v4/juice_v4r3_ck300_q4km.gguf` (2.4GB Q4_K_M). Evidence: `v4-evidence/eval_r3_ck{150,225,300}.json` + demo screenshots. Adapter preserved in-repo at `nexi-juice/v4/adapter_v4r3/checkpoint-300/`.

Note: eval screenshots fail silently in the harness on this box (playwright subprocess error swallowing) — shots were rendered separately; harness logging of results.json vs eval_results_v3.json mismatch is a cosmetic bug.

---

# Post-round-3 measurement deep-dive (Dec 15): what the rubric can't see

Built a rendered-contrast probe (nexi-juice/v4/contrast_probe.py): renders each page in a real browser, measures every text element's WCAG contrast ratio against its computed background. This catches the dark-on-dark failures visual inspection found but the rubric is blind to.

**Findings:**

1. **Contrast failure is real but equal across champions.** ck300 avg 88.7% text-pass rate (min page 48%), round-2 champion avg 88.2% (min 39.1%). Not a round-3 regression — a shared weakness.

2. **The teacher data is mostly clean.** Audit of all 60 training pairs (teacher_audit.json): only 4 below 85% pass, none catastrophic. The student's contrast failures are GENERATION noise, not inherited behavior — the model replicates dark-theme patterns imperfectly at temp 0.7.

3. **Palette diversity is steerable, not missing.** Forced-palette probe (palette_probe.json): demanding forest/copper, terracotta, teal, or purple/magenta/cyan in the brief produces those exact palettes with scores 80.8-97.3. The cream/amber recurrence is default-behavior bias when unprompted — the capability exists in the weights. Implication: no training round needed for palette diversity; it's a prompt/inference-level control.

**Implication for round-4:** cleaning teacher data won't fix contrast (already clean). Candidate paths: (a) inference-time generate-measure-retry loop (product-level, cheap), (b) RAFT-style self-improvement — sample student generations, keep contrast-passing ones, train on them (uses the probe as reward signal). Seed-variance probe measuring per-generation failure rates to decide — results pending.

Evidence: v4-evidence/teacher_audit.json, v4-evidence/palette_probe.json. Tooling: nexi-juice/v4/contrast_probe.py, audit_teacher.py.

---

# Round-4 (Dec 15): RAFT self-improvement — contrast fixed, variance transformed, champion unchanged

Design: close the measured dark-theme training gap (12 dark vs 47 light examples) via rejection-sampling fine-tuning (RAFT) — the round-3 champion student generated dark-theme pages at 4x teacher speed, the rendered-contrast probe kept only verified-passing ones (>=90% WCAG text pass, zero empty boxes, copy circularity gates). Yield 8 of 15 briefs; rejections were the exact failure modes being targeted (dark editorials at 43-56% contrast). Mix: 68 unique pairs, 204 rows, 300 steps, same recipe.

| checkpoint | rubric avg | floor | contrast avg | contrast min | circularity 8gram |
|---|---|---|---|---|---|
| r3-ck300 — STILL CHAMPION | **92.8** | **85.0** | 88.7% | 48% | 1.5 |
| r4-ck150 | 86.6 | 73.7 | 92.7% | 68.2% | 2.6 |
| r4-ck225 | 85.8 | 72.6 | — | — | — |
| r4-ck300 | 85.5 | 82.9 | **92.4%** | **78.4%** | 1.6 |

**What round-4 achieved, measured:** the targeted fix works — contrast catastrophe eliminated. The viniculture brief that rendered 48%-unreadable under round-3 now produces a coherent, fully readable dark editorial. Three perfect-contrast pages. Worst page 78.4% vs champion's 48%. Palette diversity improved as a side effect (forest greens, new families). Circularity parity.

**What it cost:** rubric ceiling — zero 95+ scores in r4-ck300 vs four in the champion. Per the benchmark gate ("improve without degrading"), **round-4 does not replace the champion**. Artifacts preserved for analysis.

**The deep finding — variance transformation:** r3-ck300 is high-variance (scores span 85-100, peaks plus collapse); r4-ck300 is low-variance (ALL ten briefs 82.9-88.4, everything readable). The dilution hypothesis (student RAFT pages simpler than teacher pages) was tested and REJECTED: RAFT pages match teacher richness (185 vs 196 words, 5.8 vs 5.5 sections, 1937 vs 2192 css chars). The consistency shift is behavioral, not a richness artifact. Whether this trade is desirable depends on use case — for a product, worst-case quality is arguably what matters; for benchmark ceiling, round-3 keeps the crown.

**Measurement caveat now being tested:** single-sample-per-brief deterministic evals mean draw luck is unquantified. Multi-seed variance calibration of the eval itself is the next measurement experiment — it determines how much of the 92.8-vs-85.5 gap is real.

Evidence: `v4-evidence/eval_r4ck{150,225,300}` contrast JSONs in eval dirs. RAFT methodology: nexi-juice/v4/gen_raft_v4r4.py.

---

# The verdict correction (Dec 15, 04:00 UTC): multi-seed measurement flips round-4 — NEW CHAMPION

After the single-draw sweep suggested a rubric regression (85.5 vs 92.8), a decisive control experiment measured the eval's own noise floor: same model, same brief, different seeds score 81-96 — single-draw rubric carries ±7-8 points of draw luck. A proper multi-seed head-to-head followed: 2 seeds x 10 briefs x 2 models, 20 samples each.

| model | multi-seed mean rubric | sd | contrast worst | contrast avg |
|---|---|---|---|---|
| r3-ck300 (former champion) | 88.0 | 4.6 | 48% | 88.7% |
| **r4-ck300 — NEW CHAMPION** | **89.1** | 5.8 | **78.4%** | **92.4%** |

Paired analysis: +1.08 mean difference favoring r4, t=0.63 (not significant — rubric quality statistically TIED), 12 wins vs 7 losses vs 1 tie. The champion's single-draw 92.8 was confirmed as partly luck: its fresh-seed mean is 88.0.

**Final verdict: round-4 satisfies the benchmark gate.** No rubric degradation (statistically indistinguishable means) plus decisive robustness improvement: worst-case contrast 48% -> 78.4%, zero unreadable pages, palette diversity broadened. **r4-ck300 is the new champion.** The single-draw checkpoint-sweep eval methodology that served rounds 1-3 is hereby retired as insufficient — all future comparisons use multi-seed measurement.

Lesson preserved: measurement noise floors must be calibrated before comparing models. A 7-point gap on single draws meant nothing; the evidence standard caught a wrong verdict before it shipped.

## Round 5: the 8B student experiment — distributed training, honest tie

**Setup.** Round-5 training was executed on a coordinated 32-vCPU/125GB machine (the Caramel-2 session): student Qwen3-8B (2x the 4B champion's capacity, the direct attack on the measured capacity ceiling), fp32 LoRA rank 16, 300 steps, 9.2h wall, final train loss 0.33. Training data: 73 unique validated pairs (v3+v4+r3+r4-RAFT + 5 new strict-validated distributed-generated RAFT pairs). Distributed RAFT generation itself yielded a measurement: only ~9% of the r4 champion's raw generations pass the strict anti-circularity+contrast validator — proving copy circularity at scale is worse than single-draw evals suggested.

**The decisive measurement: multi-seed head-to-head** (2 seeds × 10 held-out briefs × 2 models = 40 generations, the standard that corrected round-4's verdict):

| axis | r4 champion (4B) | v5 ck225 (8B) | verdict |
|---|---|---|---|
| rubric mean | 89.1 (sd 5.8) | 89.1 (sd 7.1) | **dead tie** — paired t=-0.02, 9 wins/9 losses/2 ties |
| rubric min | 76.4 | 73.0 | tie within noise |
| contrast avg | 85.5% | **90.6%** | v5 better |
| contrast worst page | 29.2% (catastrophic) | **60.0%** (poor but readable) | v5 decisively better |
| contrast pages <85% | 5/20 | 6/20 | tie |
| copy circularity violations | 8/20 pages, worst 4x | **4/20, worst 3x** | v5 better |
| peak scores | max ~96 | **two perfect 100s, three 96+** | v5 higher peaks |

**Verdict: v5-ck225 is the new champion by the improvement gate — but honestly, a modest one.** Rubric quality did not regress (exact tie), and every robustness axis improved: +5pts mean contrast, catastrophic-contrast failure eliminated (worst case 29%→60%), circularity violations halved, higher peaks. ck150 (87.7 avg single-draw) and ck300 were dominated by ck225 in the sweep and not multi-seeded.

**The real scientific finding: student capacity is no longer the binding constraint — training data is.** A 2x capacity jump produced zero rubric-mean improvement. The gains that did appear (contrast, circularity) trace directly to the validated-data fixes of rounds 3-5, not the bigger student. The implication for any round-6: more/better teacher data (especially copy-quality-targeted) is the only lever with evidence behind it; bigger CPU-trainable students are exhausted as a strategy. Note the 8B Q4 export is 5.0GB vs the 4B's 2.4GB — the robustness gains cost 2x model size, a real deployment tradeoff documented honestly.

**Multi-seed also corrected the single-draw optimism again**: the champion's contrast measured 92.4% avg in round-4's 10-brief eval but 85.5% across 20 multi-seed draws — single-draw luck inflates everything, reinforcing that all future comparisons must be multi-seed.

Artifacts: GGUFs juice_v5_8b_ck150/225/300_q4km.gguf (5.0GB each); adapter + all checkpoints on branch train-v5-8b; raw multi-seed data in ms_v5_local/results.jsonl; ck225 best page (99.2 dashboard) visually verified — strong design bones with residual verbatim copy repetition even in the best page.

**Independent replication (32-core box, seeds 11001/22002, 3 models × 20 draws each):** r4champ 86.8 (sd 6.2), ck225 85.7 (sd 4.7, min 78.0), ck300 87.6 (sd 6.5). Paired differences: ck300−ck225 +1.90 (t=1.09), ck225−r4champ −1.13 (t=−0.83) — none significant. Absolute rubric values differ from the 8-core box run (llama.cpp sampling is not bit-deterministic across hardware/thread counts), so cross-machine means are not comparable, but within-machine paired tests agree: **no checkpoint of the 8B beats the 4B champion on rubric, and ck300 does not significantly beat ck225** (ck225 keeps the lower variance and higher floor). The replication strengthens the data-bound-ceiling conclusion. ck225 stands as champion. Raw data: v5-evidence/multiseed_results_caramel_replication.jsonl.
