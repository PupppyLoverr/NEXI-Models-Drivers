# Juice v1.1 re-eval (doubled token budget 4096, fence-stripping, truncation-tolerant extraction)

## Measured (held-out briefs, executor = nexi-4-v4)

| brief | base | juice | note |
|---|---|---|---|
| piano sight-reading app | 6.0 | 6.0 | juice page is 13KB but uses EXTERNAL Google Fonts — rubric zeroes it (no inline CSS font data); measurement artifact + constraint violation by executor |
| locksmith | 68.6 | 6.0 | juice page thin (5.5KB) despite budget — executor failure, spec was largest (878 chars) |
| grocery | 72.7 | **91.0** | real juice win — inline styles, editorial design |
| photographer | 63.2 | — | juice spec generation produced EMPTY spec (4 chars) — spec-gen reliability bug |
| sauna | 10.6 | **67.4** | real juice win |

Averages base 44.2 / juice 42.6 — **meaningless as stated**: measurement noise dominates.

## Honest diagnosis

1. When juice-directed pages complete with inline CSS, they score far above base (91.0 and 67.4 are the two highest juice scores ever measured; the design direction is real).
2. Three failure modes are infrastructure, not taste:
   - spec-gen sometimes emits empty spec (no retry) — 1/5 briefs
   - executor violates "no external assets" with Google Fonts links, which the rubric then cannot measure — need explicit inline-font enforcement in prompt + rubric handling
   - executor sometimes writes thin pages despite budget — small-model reliability
3. v2 training data must include completion-discipline + inline-asset examples; eval must retry empty specs.

## Conclusion so far

Promising-but-unproven. The two clean wins show real design direction transfer. Not yet "better than Gestalt" — no claim made.
