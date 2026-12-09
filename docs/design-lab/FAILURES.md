# Failures and lessons — design lab

## F1. GPU driver install bricked worker VM (T+0.5h)
nvidia-driver-xxx apt install + reboot on the T4 VM -> VM never reconnected.
Lesson: driver swaps on cloud VMs are boot-critical; timebox GPU provisioning
to 30min and prefer runfile/CUDA-only userland installs that don't touch boot.
Cost: ~40min detour, no impact on main pipeline (CPU teacher gen continued).

## F2. v3 teacher pairs 1-3 discarded — responsive blindness (T+1.2h)
The v3 exemplar (inherited from v2) had no viewport meta / media queries.
First teacher pair scored 96/100 craft but ZERO responsive signals — the
deficiency would have trained directly into the model. Caught at pair 3/40
instead of post-training by dry-running the eval harness on teacher output.
Cost: ~1h regeneration. Lesson: validate training data against EVERY mission
requirement axis before scaling generation, not just craft quality.

## F3. IQ2 cache false-positive (T+0.2h)
hf_hub_download reported DONE on a corrupted symlinked blob. Verified real
file presence by GGUF magic bytes + size before use. Lesson: trust bytes,
not metadata, after any manual cache cleanup.

## F4. Silent generator death + pipeline ambiguity (T+3.6h)
Teacher generator died silently mid-attempt (no crash trace — suspected
llama.cpp segfault). TWO design flaws exposed: (1) no auto-restart — ~40min
of idle CPU before detection; (2) the pipeline watchdog could not distinguish
"generator finished" from "generator crashed" and fired early — correctly
ABORTED by the >=12-pair minimum gate, which validated that gate's existence.
Fixes: supervisor loop auto-restarts generator until 40 pairs or cutoff;
pipeline re-armed. Lesson: every long-running process needs a supervisor,
and completion-detection must be crash-aware.

## F5. Anti-copy instruction ignored under few-shot pressure (T+5.8h, FINDING)
Even with an explicit, correctly-placed "every phrase must be original"
instruction, Inkling-IQ2 at temp 0.7 wholesale-copied the exemplar for
ledger-adjacent briefs (overlap 251/251 ngrams — literally reproducing
bicycle-restoration copy for an invoicing brief). Few-shot imitation
overwhelms instruction-following in this regime; possibly compounded by
IQ2_XXS aggressive quantization. Mitigation that works: the ngram gate +
temperature escalation — retries eventually produce zero-overlap original
pages. Cost: time. Lesson for future pipelines: do not rely on instructions
to prevent copying; rely on validation + domain-locked exemplar copy.

## F6 — Training OOM at seq 2816 (T+11.2h)

First training launch killed by OOM before step 1. Cause: fp32 CPU training
memory is dominated by backward activations scaling with seq len; train_lora's
own header documents seq 1024-2048 as the CPU budget ceiling — 2816 exceeded it
(est. activation peak ~27GB + 8GB fp32 weights > 31GB RAM). Detection: shell
"Killed" (SIGKILL) in pipeline log. Fix: seq 2048 (proven in juice-v2 run).
Cost: 2 of 15 mix examples (2079, 2249 tokens) lose page tails to truncation —
accepted tradeoff vs gradient checkpointing's ~35% step-time penalty; 78/90
mixed examples retain complete pages. Lesson restated: the memory ceiling is
a hard constraint — verify against documented limits before overriding.

## F7 — Round-2 pipeline /tmp mix bug (T+34h)

Round-2 pipeline copied build_mix_v3.py to /tmp to patch duplication via sed;
the script resolves data paths as Path(__file__).parent — so it read a STALE
2-row teacher file in /tmp (leftover debug artifact) and wrote a 6-example
garbage mix, which training then started on. Caught within minutes by reading
the pipeline output (2 rows vs expected 38); killed before any learning
happened. Fix: patch the real script in place, never copy path-dependent
scripts. Lesson: path-dependent scripts are not relocatable; verify data
counts in pipeline output before trusting a chain.
