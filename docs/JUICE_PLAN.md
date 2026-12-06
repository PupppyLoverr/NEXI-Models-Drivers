# NEXI-Juice — the design model (research + plan)

## What Gestalt is (researched 2026-12-06)

Gestalt is a stealth design model by Ben South / The Creativity Company
(announced Dec 2, 2026, invite-only, no public API). Key architectural fact
from the maker: it is **"a design model built around creativity rather than
coding" — it plans a design and then directs coding models to build it**.
That separation is the whole trick: taste and code are different problems.

Standing on Contra's Frontier Design Benchmark (33 real client briefs, blind
pairwise votes by professional designers, Bradley-Terry Elo):

| model | Elo | rubric (/100ish) | slop (lower=better) |
|---|---|---|---|
| Gestalt | 1941 (#1) | 83 | ~1-5 (2nd best) |
| GPT-6.2 Astra | 1757 | 87 | high (23rd) |
| Human designers | 1746 | 74 | 0.9 (best) |
| Claude Fable 5.2 | 1713 | 84 | mid |
| Claude Opus 5.5 | 1691 | 84 | mid |
| Gemini 4 Neon | low | 71 | high |

Crucial insight: **Gestalt is NOT the best on the 35-item checklist rubric**
(GPT-6.2 beats it 87-83) — it wins blind taste tests. "Taste beats the
checklist." So Juice must optimize for taste (coherent creative direction),
not just rubric compliance.

## Honest constraints

- Gestalt is invite-only: we can never run a head-to-head. Claims will be
  measured against our own baselines and the published rubric/slop dimensions.
- No public design-planning dataset exists. We distill: Inkling (our flagship)
  generates brief → design-plan pairs; Juice learns them.

## NEXI-Juice architecture

```
brief --> Juice (small planner, 2B LoRA) --> design spec JSON
        (type scale, spacing system, palette+roles, layout structure,
         copy direction, section order, anti-slop constraints)
spec  --> coding model (NEXI-4/Inkling) --> HTML/CSS page
```

Juice never writes final code — it *directs*, exactly the separation Gestalt
uses. That is what makes a 2B design model plausible at all.

## Eval harness (nexi-juice/eval)

Programmatic replication of the measurable parts of Contra's 35 rubrics on
rendered HTML+CSS:
1. font families count ≤ 2 (plus weights) — "too many fonts" rubric
2. spacing values snap to a consistent scale (8pt-ish grid adherence ratio)
3. type hierarchy: h1/h2/h3/body sizes monotonic, modular ratio 1.2-1.67
4. text contrast WCAG AA pass rate
5. palette cohesion: distinct hues ≤ 3 + neutrals; saturation discipline
6. radius/shadow consistency across repeated components
7. anti-slop: no lorem/placeholder, no generic gradient-purple hero clichés,
   real copy length, CTA presence, nav presence, section order sanity
Plus screenshots for human eyeball comparison, base-model vs juice-model.

## Training plan

- base: Qwen3.5-2B (the "normal model"), LoRA r=16, same pipeline as nexi-4
- data v1: ~24 brief→spec teacher traces (Inkling-generated, varied sectors:
  SaaS, portfolio, restaurant, fintech, agency, ecommerce...) + rubric-principle
  QA pairs + critique-fix pairs
- eval: juice-spec pages vs base-spec pages vs no-spec pages on the harness

## Status

- [x] research
- [ ] eval harness built
- [ ] teacher data generated (queued behind v4 training — one heavy job at a time)
- [ ] juice v1 trained
- [ ] measured results
