# Juice v2 — measured results (controlled, honest positive)

**delta +24.9 vs base — wins 5/5 held-out briefs.** Same harness, rubric, briefs as the v1.2 controlled
eval where v1 scored -23.4. Base scores reproduced identically (deterministic baseline), so the
comparison is clean.

| brief | base | juice-v2 |
|---|---|---|
| piano app | 62.3 | 85.0 |
| locksmith | 68.4 | 75.0 |
| grocery | 70.6 | 75.0 |
| photographer | 55.8 | 82.0 |
| sauna | 10.6 | 75.0 |
| AVG | 53.5 | 78.4 |

## What fixed it

v1 architecture: juice wrote specs, vanilla nexi-4-v4 executed them — executor collapsed with lazy
CSS placeholders (never trained on spec-following). v2: single model trained end-to-end on 19 validated
Inkling teacher (spec, page) pairs — it both plans and builds. Zero catastrophic failures in eval.

## Honest limitations

- 2B short-form output: pages often end mid-viewport; no frontier-model comparison claimed.
- Single sample per cell; rubric measures craft-compliance (type/spacing/contrast/palette/anti-slop),
  not taste. Screenshots in eval_v2_results/ are the raw evidence.
