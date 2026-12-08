# benchmark/ — reproducible comparison artifacts

- `briefs_eval.py` — 10 held-out briefs across mission categories (never trained on)
- `eval_design_v3.py` — 3-way harness (base/v2/v3): desktop+mobile screenshots,
  rubric + functional checks, per-category breakdowns
- eval outputs land in `/home/ubuntu/juice_eval_v3/` (pages, raw generations,
  screenshots, eval_results_v3.json) — copied here post-run

Independence note: rubric is programmatic (not the model grading itself).
Taste-level judgment is evidenced by side-by-side screenshots, not scores.
