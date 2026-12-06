# Juice v1.2 — controlled re-eval with level measurement (honest negative result)

After fixing measurement artifacts (spec retries, inline-font enforcement so the rubric can measure all pages fairly, doubled budget):

| brief | base | juice |
|---|---|---|
| piano app | 62.3 | 0.6 |
| locksmith | 68.4 | 67.1 |
| grocery | 70.6 | 76.5 |
| photographer | 55.8 | 0.6 |
| sauna | 10.6 | 6.0 |
| **AVG** | **53.5** | **30.2** |

**delta -23.4: juice-v1-directed pages are honestly WORSE than the base model** once both are measured fairly.

## What this means (honest)

1. The v1.1 "wins" (91.0 grocery) were partly measurement artifacts: base pages used external fonts the rubric couldn't measure, so base was under-scored. Once the prompt enforced inline styles, base jumped 44.2→53.5 avg and juice collapsed.
2. Root cause hypothesis (verified by inspection): the executor (vanilla nexi-4-v4) was never trained on spec-conditioned generation. Given a design spec in context, the 2B model sometimes pattern-matches to lazy output — literal `/* CSS goes here */` placeholders — producing structurally fine but unstyled pages (scores 0.6). When it cooperates, results are parity-to-modest-win (locksmith 67.1 vs 68.4, grocery 76.5 vs 70.6).
3. Juice v1's specs themselves are good (valid, diverse, retry-fixed) — the bottleneck is the executor pathway, not the design directions.

## The v2 fix this implies

Train end-to-end spec-following: teacher data must be (spec, page) pairs where Inkling generates BOTH the design direction AND the implementing page, so the model learns "given spec → write real CSS implementing it" — the exact behavior that collapses today. Alternative/complement: train juice itself to emit spec-then-page in one completion (Gestalt-style: plan then build, single model).

Cost estimate: ~20 teacher spec+page pairs with Inkling-IQ2 at 4.7 tok/s ≈ 4-5h generation + ~1.5h training. Launched autonomously per user directive.

Single-sample-per-cell noise remains a measurement limitation; v2 eval should use n=2-3 samples per cell.
