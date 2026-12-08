# Design Lab progress log

## Update 1 — T+0.0h (mission start)

**Elapsed:** 0h / 48h
**Completed:** mission parsed; environment probed; juice-v2 audit PASSED
**Training status:** not started
**Benchmark status:** none yet
**Resources:** 8 vCPU, 31GB RAM, NO GPU (torch cpu-only), 32GB disk free
**Blocker:** none
**Next 30min:** richer teacher pipeline, eval v3 harness, Inkling IQ2 download

### Audit findings (verified against files, not reports)

- juice-v2 claims VERIFIED: adapter checkpoints (100/200), merged model, GGUF
  (1.29GB), eval_results.json all present; 5/5 brief deltas match the report
  exactly (base avg 53.5, juice 78.4).
- v2 training data REAL but THIN: teacher pages measure 671-992 tokens —
  the "pages end mid-viewport" failure mode is in the DATA, not the training.
  Fix: v3 teacher generation requires richer pages (>=120 words copy,
  >=600 chars CSS, >=4 sections).
- v2 training config: seq_len 2048, rank 16, lr 2e-4, 200 steps, 9.6h wall.
  No truncation occurred in v2 training (data fit budget) — but data being
  thin is the root quality constraint.
- Inkling teacher quality-gate pipeline is sound: anti-copy ngram validation
  verified in both directions (accepts original rich pages, rejects exemplar
  copies).
- IQ2_XXS cache corrupted from prior disk cleanup — re-downloading 7GB.
