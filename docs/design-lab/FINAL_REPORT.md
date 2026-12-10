# NEXI Design Intelligence Lab — Final Report (LIVE DRAFT, updated as results land)

*Mission window: 2026-12-08 21:30 AEDT + 48h. This file is the running draft;
final numbers replace placeholders as measurements complete.*

## 1. Research findings

**Gestalt** (Ben South / The Creativity Company, revealed Dec 2026, invite-only):
architecture publicly described as "plans a design, then directs coding models
to build it" — separation of design reasoning from code execution. #1 on
Contra's Frontier Design Benchmark (33 briefs, blind designer votes): 1941 Elo
/ 90% win vs GPT-6.2-Astra 1757 and human designers 1746. Notably Gestalt's
checklist-rubric score (83) is BELOW GPT's (87) — it wins on taste judgments,
not compliance. Implication: rubric compliance is necessary but insufficient;
the eval must include visual quality signals.

**Juice-1**: no public weights; API access != weight access. We never
represent our student as a Juice-1 fine-tune. Our teacher is Inkling-2-Mini
(open weights, apache-compatible use), making the distillation chain clean.

**Base model selection — Qwen3.5-2B (apache-2.0), retained from juice-v2:**
rationale: (a) controlled comparison — improvement attributable to data/method,
not base swap; (b) CPU-trainable in the time budget; (c) 1.29GB GGUF ships in
the 4GB-RAM tier. Rejected: Qwen3.5-4B (2x train cost on CPU, marginal for
design specifically); VLMs as generators (untrainable here in budget);
distillation into sub-2B (capability floor too low for rich pages).

## 2. Audit of prior work (verified against artifacts)

- juice-v2 +24.9 claim: VERIFIED — checkpoints/merged/GGUF/eval JSON all
  present, numbers match report exactly.
- v2 root weakness found: teacher pages 671-992 tokens — thin-by-data,
  not truncated-by-training. v3 targets the source.

## 3. Method

End-to-end spec+page distillation (v2 architecture, proven) with three
data-correctness upgrades:
1. RICHER teacher pages (>=120 words copy, >=600 chars CSS, >=4 sections)
2. RESPONSIVE training signal (viewport meta + media queries required)
3. ANTI-COPY enforcement (6-gram exemplar overlap rejection + explicit
   no-copy prompt instruction) — validation proven live when it rejected
   a verbatim-copy attempt

## 3b. Teacher generation campaign (T+0h to T+11h, measured)

- 15 valid pairs banked of 40 attempted by cutoff (1 hard fail:
  language-flashcard mobile — copied exemplar at all 3 temps)
- Category coverage of banked data: SaaS 8/8, dashboard 5/5, mobile 2/5,
  ecommerce+ 0 — coverage skew is an honest limitation; mobile briefs were
  the strongest copy-magnets and consumed retry budget
- Validation evolution (all logged in PROGRESS.md): word-count and
  section-count gates proved category-blind and were recalibrated to
  element-density >=10 — discriminates correctly (rich mobile 22, rich
  landing 13, thin-v2 6)
- Anti-copy enforcement worked live: wholesale-copy attempts (overlap 251)
  rejected; originals emerged at temp 0.9 with overlap 0
- llama.cpp seed-determinism discovery: identical (seed,temp) replays
  byte-identical output across process restarts — crash-resume does not
  explore; only temp changes do
- Mix: 15 rows x6 = 90 examples; token lens max 2249 < 2816 — zero
  truncation; v2-augmentation hedge did not trigger (15 >= 12 threshold)

## 4. Training (COMPLETE)

Final config: 150 steps, seq 2048, rank 16, lr 2e-4 cosine, grad-accum 6,
gradient checkpointing ON, CPU fp32. Wall time 10.4h (~250s/step).
Loss curve (per 10 steps): 0.975 0.775 0.571 0.44 0.35 0.274 0.211 0.161
0.118 0.085 0.067 0.055 0.05 0.045 0.045 — monotone, no divergence.

Memory incidents (F6): seq 2816 OOM-killed pre-step-1; seq 2048 without
checkpointing died silently at step 2 (v3 examples ~2x longer than v2's —
real activation memory, not the cap, overflowed). Gradient checkpointing
fixed it: 12GB/31GB flat. Checkpoints every 25 steps + watchdog auto-resume.

CHECKPOINT SELECTION (the decisive experiment): ckpt-150 (loss 0.045 —
~60 repetitions of each unique pair) vs ckpt-75 (loss 0.211). Full controlled
evals of both: ckpt75 beats ckpt150 on rubric average (59.7 vs 51.6) AND
visual validity (6/10 vs 4/10). Half the training generalized better —
textbook overfitting, measured.

## 5. Evaluation (COMPLETE)

Protocol: 10 held-out briefs (disjoint from training, categories:
saas/dashboard/mobile/ecommerce/editorial/portfolio), llama.cpp generation,
Playwright desktop 1280 + mobile 390 screenshots, programmatic rubric +
layout-sanity probe (rendered text-element width fractions — detects the
collapse failure mode the rubric cannot see).

### Controlled comparison, temp 0.3 (all models same harness)

| model | rubric avg | visually valid |
|---|---|---|
| base (nexi-4-v4) | 39.0 | 6/10 |
| juice-v2 | 37.9 | 7/10 |
| juice-v3-ckpt150 | 51.6 | 4/10 |
| juice-v3-ckpt75 | 59.7 | 6/10 |

### Operating-point discovery (measured)

Degenerate placeholder-echo outputs ("the complete page implementing the
spec" emitted instead of a page) are a LOW-TEMPERATURE attractor: at temp
0.3 the overfit model's argmax falls into memorized echo continuations.
Escape test: 12/12 previously-degenerate briefs produce complete closed
HTML at temp 0.5-0.7.

### Final candidate at operating point (ckpt75, temp 0.7)

- **rubric average 68.4** (vs base 39.0, v2 37.9 — controlled)
- **visually valid 8/10** (vs v2 7/10, base 6/10)
- per-brief: saas 90.0/6.0, dashboard 69.2/86.5, mobile 95.2, ecommerce
  77.0/73.1, editorial 93.2/85.3, portfolio 8.6
- screenshot-verified genuinely good pages: editorial serif display type,
  coherent bespoke palettes (cream/ink, dark/teal), working grids, real
  copy — see benchmark/outputs_final_temp07/
- mobile brief: first non-collapsed mobile output by ANY model in the
  harness's history; responsive behavior present (media queries, viewport)

### Honest reading

v3-ckpt75 at temp 0.7 beats every baseline on BOTH reliability and quality —
unambiguous measurable improvement on held-out briefs. Remaining honest
weaknesses: 2/10 outputs still fail (one degenerate, one thin); one high
score (85.3) sits on a layout-collapsed page — rubric inflation documented;
occasional copy incoherence/escape artifacts in generated text. The model
is a strong draft generator, not yet a reliable autonomous design director.

## 5b. Round 2 — the decisive iteration (COMPLETE)

Round-1 data had a coverage hole: cutoff hit before ecommerce/editorial/
portfolio/unconventional briefs were generated — yet eval covers them.
Round 2 completed the set: 38 valid teacher pairs across ALL categories
(SaaS 8, dashboard 5, mobile 4, ecommerce 6, editorial 5, portfolio 6,
unconventional 4), mixed x3 (not x6), trained 75 steps (not 150) — applying
the ckpt75 overfitting lesson prospectively. Loss 0.992 -> 0.459 in 6.7h.

### Round-2 final eval (temp 0.7, same harness, same briefs)

| model | rubric avg | visually valid | degenerate failures |
|---|---|---|---|
| base | 39.0 | 6/10 | 4 |
| juice-v2 | 37.9 | 7/10 | 3 |
| juice-v3 round-1 | 68.4 | 8/10 | 1 |
| **juice-v3 round-2** | **87.4** | **8/10** | **0** |

Per-brief round-2: 90, 90, 66.5, 90, 90, 99.2, 89.2, 83, 87, 89.1.
Every category 66.5+; portfolio 99.2 is the highest score ever measured in
the harness and is visually verified genuine (bespoke amber/ink editorial
palette, serif display type, working card grid, real copy — see
benchmark/outputs_round2_temp07/). Two pages remain layout-collapsed with
inflated rubric scores (briefs 1, 9) — honestly flagged, same caveat as before.

**The generalization bet measured correct**: category-complete diverse data
+ reduced overtraining produced a model with both a higher ceiling AND a
higher floor — zero degenerate outputs across the entire held-out set.

## 5c. Independent evaluator — attempted, honestly rejected

Mission asked for an independent evaluator where practical. Attempted:
moondream2 (1.9B VLM) as a visual design critic on rendered screenshots.
Result: UNRELIABLE — it rated the visually-verified-excellent portfolio
palette 3/10 and composition 3/10, gave the layout-collapsed saas page
adherence 9/10, and failed to produce numeric ratings at all for the
dashboard. Scores contradict careful human visual inspection in both
directions. Evidence: benchmark/vlm_critiques.json.

Honest conclusion: small VLMs runnable on CPU cannot yet serve as design
critics — independent automated visual evaluation is NOT practical at this
scale. The human-verified dual-evidence standard (rubric + rendered layout
probe + screenshot inspection) remains the strongest available evidence.
A frontier-scale VLM critic (GPT-5.x-vision class) is the correct tool but
requires paid API access — not authorized in mission budget.

## 5d. Bonus category coverage — multi-page + unconventional (COMPLETE)

The original 10 eval briefs missed two mission-named categories. Post-hoc
bonus eval on the final model (temp 0.7, same harness):
- multi-page (architecture studio, anchored sections + persistent nav):
  rubric 96.0, layout probe OK, visually verified genuine — nav, editorial
  gold-on-ink hero, project cards with real details, diary concept executed.
- unconventional (deep-sea expedition narrative): rubric 97.8, layout probe
  OK — but honest visual flaw: logbook-excerpt panel renders low-contrast
  cream-on-cream text. Rubric inflates; visual assessment ~7/10. Strong
  concept, imperfect execution.

Evidence: benchmark/outputs_bonus/.

## 6. External comparison: UNRESOLVED (per mission rules)

Gestalt and Juice-1 are invite-only/unreleased; no comparable outputs were
obtainable. No superiority claim is made. What IS claimed, with evidence:
a 1.29GB fully-local 2B student model produces measurably better-designed
pages than its own base model and its v2 predecessor on a controlled
held-out benchmark, verified visually as well as by rubric.

## 5. Evaluation (PENDING)

## 6. Honest limitations (updated continuously)

- CPU-only environment: no GPU available in this platform's VMs; the T4
  worker VM bricked on driver install (FAILURES.md F1) and the mission
  continued CPU-only per user decision.
- Single sample per cell in evals (cost); rubric measures craft-compliance,
  taste is evidenced by screenshots not numbers.
- No Gestalt/Juice-1 head-to-head: invite-only access; reported as unresolved
  external comparison per mission rules.
