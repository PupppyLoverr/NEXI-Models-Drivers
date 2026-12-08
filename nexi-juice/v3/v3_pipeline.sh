#!/bin/bash
# v3 pipeline watchdog: waits for teacher data, trains, merges, exports, evals.
# Resume-safe: skips completed stages. Lives in /home/ubuntu (survives /tmp wipes).
set -x
REPO=/home/ubuntu/repos/NEXI-Models-Drivers
PY=$REPO/.venv/bin/python
PAIRS=$REPO/nexi-juice/v3/teacher_pairs_v3.jsonl
MIN_PAIRS=24
cd $REPO

# Stage 1: wait for enough teacher pairs
while true; do
  n=$(grep -c '"page": "' $PAIRS 2>/dev/null || echo 0)
  nvalid=$($PY -c "
import json
try:
    ok = sum(1 for l in open('$PAIRS') if json.loads(l).get('page'))
    print(ok)
except Exception: print(0)" 2>/dev/null || echo 0)
  # also check if generator still running
  running=$(ps aux | grep gen_teacher_v3 | grep -v grep | wc -l)
  echo "pairs valid: $nvalid, generator running: $running"
  if [ "$running" -eq 0 ]; then break; fi
  sleep 300
done
echo "teacher data ready: $nvalid valid pairs"
if [ "$nvalid" -lt 12 ]; then echo "INSUFFICIENT DATA — aborting"; exit 1; fi

# Stage 2: build mix
$PY nexi-juice/v3/build_mix_v3.py || exit 1

# Stage 3: train — seq len decided by data stats (default 3072)
if [ ! -f nexi-juice/v3/adapter_v3/adapter_model.safetensors ]; then
  $PY -m common.train.train_lora --base Qwen/Qwen3.5-2B \
    --mix nexi-juice/v3/mix_v3/mix.jsonl \
    --out nexi-juice/v3/adapter_v3 --steps 200 --seq-len 3072 --rank 16 --lr 2e-4 \
    > /home/ubuntu/v3_train.log 2>&1 || exit 1
fi
echo "TRAIN DONE"

# Stage 4: merge
if [ ! -d nexi-juice/v3/merged_v3 ]; then
  $PY -m common.train.merge_lora --base Qwen/Qwen3.5-2B \
    --adapter nexi-juice/v3/adapter_v3 --out nexi-juice/v3/merged_v3 || exit 1
fi
echo "MERGE DONE"

# Stage 5: export GGUF
if [ ! -f /home/ubuntu/models/nexi-juice-v3-Q4_K_M.gguf ]; then
  LLAMA_CPP_DIR=/home/ubuntu/llama.cpp PATH="$REPO/.venv/bin:$PATH" \
    bash common/train/export_gguf.sh nexi-juice/v3/merged_v3 /home/ubuntu/models/nexi-juice-v3 || exit 1
fi
echo "EXPORT DONE"

# Stage 6: eval three-way
$PY nexi-juice/v3/eval_design_v3.py \
  /home/ubuntu/models/nexi-4-v4-Q4_K_M.gguf \
  /home/ubuntu/models/nexi-juice-v2-Q4_K_M.gguf \
  /home/ubuntu/models/nexi-juice-v3-Q4_K_M.gguf \
  /home/ubuntu/juice_eval_v3 > /home/ubuntu/v3_eval.log 2>&1
echo "V3 PIPELINE DONE"
