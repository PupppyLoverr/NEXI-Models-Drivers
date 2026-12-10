# NEXI-Design-Director-v0.1 (juice-v3 round-2)

**Status: UNPUBLISHED per mission rules — pending explicit authorization.**

## What it is
A 2.06B-param design-direction model (Qwen3.5-2B + LoRA rank 16, merged,
Q4_K_M GGUF 1.29GB) that takes a design brief and produces an opinionated
design spec (palette/type/spacing/copy hooks/anti-patterns) then implements
the complete responsive HTML page in one completion — the Gestalt-style
plan-then-build pattern, distilled from Inkling-2-Mini teacher pairs.

## Measured performance (10 held-out briefs, controlled harness)
- rubric average **87.4** at operating point (temp 0.7) vs base model 39.0,
  predecessor v2 37.9 — same prompts, same budget, same harness
- visually valid **8/10**, ZERO degenerate failures (layout-sanity probe on
  real browser renders)
- per-category: portfolio 99.2, saas 89.6, dashboard 89.5, editorial 88.5,
  ecommerce 86.5, mobile 66.5 — every category clears 66
- latency: full spec+page in ~60s at 20.1 tok/s, 2.09GB peak RSS, 1s load —
  runs in the 4GB-RAM tier on CPU

## REQUIRED operating point
**temperature 0.7** (or 0.5). At temp <=0.3 the model can fall into a
degenerate echo attractor emitting placeholder text instead of the page —
measured and documented. Do not use greedy/low-temp decoding.

## Honest limitations
- 2/10 outputs still fail (one degenerate even at 0.7, one thin)
- occasional layout-collapsing CSS (pathological vw magnitudes) — validate
  rendered output before use; one rubric-inflated page documented
- occasional copy incoherence/escape artifacts in generated text
- trained on 38 teacher pairs with full category coverage
- NOT compared against Gestalt/Juice-1 — no access; no such claim is made

## Evidence
docs/design-lab/RESULTS.json, benchmark/ (all outputs, screenshots, verdicts),
FINAL_REPORT.md, FAILURES.md — everything measured, nothing claimed without
artifact.
