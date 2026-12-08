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

## 4. Training (PENDING — updates as it completes)

## 5. Evaluation (PENDING)

## 6. Honest limitations (updated continuously)

- CPU-only environment: no GPU available in this platform's VMs; the T4
  worker VM bricked on driver install (FAILURES.md F1) and the mission
  continued CPU-only per user decision.
- Single sample per cell in evals (cost); rubric measures craft-compliance,
  taste is evidenced by screenshots not numbers.
- No Gestalt/Juice-1 head-to-head: invite-only access; reported as unresolved
  external comparison per mission rules.
