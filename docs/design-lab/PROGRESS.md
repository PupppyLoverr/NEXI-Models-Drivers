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

## Update 2 — T+0.5h

**Elapsed:** 0.5h / 48h
**Completed:**
- juice-v2 audit fully verified (checkpoints, GGUF, eval numbers match report)
- KEY AUDIT FINDING: v2's thin pages are a DATA problem — teacher pages measure
  671-992 tokens; training did not truncate. v3 fix targets the source.
- v3 pipeline built: 40 training briefs across mission categories (8 SaaS,
  5 dashboard, 5 mobile, 6 e-commerce, 5 editorial, 5 portfolio, 6 unconventional),
  10 disjoint held-out eval briefs, richer exemplar (~1800 tok, 4 sections),
  stricter validation (>=120 words copy, >=600 chars CSS, anti-copy ngrams —
  verified both directions), resume-capable incremental writes
- 3-way eval harness (base vs v2 vs v3) with desktop+mobile screenshots,
  functional checks (media queries, viewport meta, external assets, structure),
  per-category breakdowns
- training chain orchestrator written (wait-for-data -> mix -> train 200 steps
  seq 3072 -> merge -> GGUF -> eval), resume-safe at every stage
- teacher generation LAUNCHED: Inkling-IQ2 at 800% CPU, 10GB RSS

**Training status:** teacher data generation in progress, pair 1/40 generating
**Benchmark status:** baseline deferred to post-training 3-way sweep (CPU
contention rule: all heavy jobs strictly serial)
**Resources:** RAM 10.5GB used by generator, disk 32GB free, no GPU
**Blocker:** none — but noting IQ2 cache corruption cost ~10min (false-positive
download completion due to symlinked blob; verified real file by GGUF magic bytes)
**Next 30min:** monitor first teacher pairs for validation-pass rate; decide
seq_len from measured token distribution; commit pipeline docs
