# Training — NEXI-Design-Director v3 (reproducible)

## Environment (this machine)
- 8 vCPU Intel Xeon, 31 GB RAM, NO GPU — all training is CPU fp32 LoRA
- python venv: `/home/ubuntu/repos/NEXI-Models-Drivers/.venv`
  (torch 2.15.0+cpu, transformers 5.24.0, peft, datasets, llama-cpp-python 0.3.38)

## Data preparation
1. Teacher generation (Inkling-2-Mini UD-IQ2_XXS as teacher):
   ```
   .venv/bin/python nexi-juice/v3/gen_teacher_v3.py <inkling_iq2_gguf_path>
   ```
   - 40 briefs (nexi-juice/v3/briefs_train.py), resume-capable, incremental writes
   - validation gates: spec JSON >=4 keys + >=3 hex colors; page complete,
     >=120 words copy, >=600 chars CSS, >=4 sections, viewport meta + media
     query REQUIRED, no external assets, anti-copy 6-gram rejection vs exemplar
   - output: nexi-juice/v3/teacher_pairs_v3.jsonl
2. Mix build:
   ```
   .venv/bin/python nexi-juice/v3/build_mix_v3.py
   ```
   (prints token-length stats; writes mix_v3/mix.jsonl)
   - ROUND 1: rows x6 (overtrained — see FAILURES); ROUND 2 (final): rows x3,
     38 valid pairs x3 = 114 examples, token len p50 1852

## Training
```
.venv/bin/python -m common.train.train_lora \
  --base Qwen/Qwen3.5-2B --mix nexi-juice/v3/mix_v3/mix.jsonl \
  --out nexi-juice/v3/adapter_r2 --steps 75 --seq-len 2048 --rank 16 --lr 2e-4
```
- ROUND 2 (final recipe): 75 steps, seq 2048, gradient_checkpointing=True
  REQUIRED (real activation memory kills without it — see FAILURES F6),
  save_steps 25, auto-resume from checkpoint-*
- actual wall measured: 6.7h for 75 steps, loss 0.992 -> 0.459
- LESSON baked in: fewer steps generalize better with small data
  (round-1 ckpt75/loss0.211 beat ckpt150/loss0.045 on held-out eval)

## Merge + export
```
.venv/bin/python -m common.train.merge_lora --base Qwen/Qwen3.5-2B \
  --adapter nexi-juice/v3/adapter_r2 --out nexi-juice/v3/merged_r2
LLAMA_CPP_DIR=/home/ubuntu/llama.cpp bash common/train/export_gguf.sh \
  nexi-juice/v3/merged_r2 /home/ubuntu/models/nexi-juice-v3r2
```

## Evaluation
```
.venv/bin/python nexi-juice/v3/eval_design_v3.py \
  /home/ubuntu/models/nexi-4-v4-Q4_K_M.gguf \
  /home/ubuntu/models/nexi-juice-v2-Q4_K_M.gguf \
  /home/ubuntu/models/nexi-juice-v3-Q4_K_M.gguf \
  /home/ubuntu/juice_eval_v3
```
- 10 held-out briefs (nexi-juice/v3/briefs_eval.py) NEVER in training data
- desktop (1280px) + mobile (390px) screenshots, rubric + functional checks
- three-way: base v4 vs juice-v2 vs juice-v3

## Automation
`/home/ubuntu/v3_pipeline.sh` runs stages 2-5 automatically once teacher
generation completes (waits on process exit, requires >=12 valid pairs).

## v3 run (final, T+11h-T+22h)

Config: 150 steps, seq 2048, rank 16, lr 2e-4 cosine, grad-accum 6,
gradient checkpointing ON (required — see FAILURES.md F6), CPU fp32.
Data: 15 rich teacher pairs x6 = 90 examples, zero truncation for 13/15
(2 examples lose small page tails; max len 2249 vs cap 2048).

Loss curve (trainer_state, per 10 steps):
0.975 0.775 0.571 0.44 0.35 0.274 0.211 0.161 0.118 0.085 0.067 0.055 0.05 0.045 0.045
Monotone decrease, no divergence. Wall time 10.4h (~250s/step avg).
