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

## Update 3 — T+0.5h (GPU development)

**Elapsed:** 0.5h / 48h
**Completed:**
- GPU probe on this VM: honestly negative (no nvidia-smi, no /dev/nvidia*,
  cpu-only torch) — reported to user immediately
- GPU path opened: user started a second session (devin-0bef93416895477da25084cc8a119d02)
  whose VM HAS a Tesla T4 (driver not installed). Coordination message sent:
  driver install -> CUDA torch -> verification -> standby for training handoff
- GPU training script written + pushed (nexi-juice/v3/gpu/train_gpu.py):
  CUDA fp16 LoRA, same config as CPU path, optional 4-bit for larger bases
- All work verified pushed: git clean, 11 models + 2 datasets on HF
**Training status:** teacher pair 1/40 generating (~15min in — long exemplar
prompt + up to 4500 max tokens; first output expected imminently)
**Benchmark status:** unchanged (post-training sweep)
**Resources:** this VM 10.7GB RSS teacher gen; GPU VM provisioning in progress
**Blocker:** first-pair latency higher than v2's (richer exemplar cost) —
if per-pair time exceeds ~15min consistently, will trim max_tokens to 3500
at the cost of some page length, or cut to 30 briefs
**Next 30min:** first validation results; GPU driver status from worker session;
seq_len decision

## Update 4 — T+1h

**Elapsed:** 1h / 48h
**Completed:**
- Teacher pairs 1-2/40 VALIDATED on first attempts (spec+page pass all
  richer gates). Pair 1: 234 words copy, 1983 chars CSS, 4 sections —
  vs v2's typical ~80 words. Richer-data fix is working at the source.
- Concept diversity check: pair 1 echoed exemplar's "ledger" framing,
  pair 2 distinct ("invoice as physical artifact") — monitoring continues
- GPU detour closed: driver install bricked the worker VM's boot, user
  elected CPU-only autonomous path. Logged as failure lesson.
- Pipeline watchdog armed: fires mix->train->merge->export->eval chain
  automatically when teacher generation completes
**Training status:** teacher gen 2/40, pace ~18min/pair (ETA ~11h for all
40; cutoff decision at pair 30 if pace degrades)
**Benchmark status:** unchanged
**Resources:** 10.2GB RSS generator at 680% CPU, disk 32GB free
**Blocker:** none
**Next 30min:** pairs 3-4 validation; watch for retry rate changes across
categories (mobile/dashboard briefs may challenge the exemplar's landscape
layout bias)
