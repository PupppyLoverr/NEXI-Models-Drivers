# NEXI-S1 — typed decisions model

A ~1.14M-param option-attention scorer: given a goal and K typed candidate
actions, it scores each candidate and can abstain (the OOD case that kills
naive pickers). Encoder-only transformer, hashed 4096-word vocab, no
tokenizer dependency, CPU-realtime.

Trained weights: `s1_v1.pt` (not in git — regenerate with
`python -m nexi-s1.s1.train`, ~33 min on 8 CPU cores).

## Measured (this machine, 2026-11-24, held-out n=1000 disjoint seed)

| Metric | Value |
|--------|-------|
| Params | 1,136,002 |
| choice_accuracy | 1.0000 |
| abstain_precision / recall | 1.0 / 1.0 |
| ECE | 0.0232 |
| decision latency (in CUA loop) | ~300 ms |

Downstream on the 12-task CUA DOM bench (`nexi-cua/bench_cua.py`):
S1 75% vs heuristic-overlap baseline 67% — S1 wins all 3 paraphrase tasks,
its 3 misses are recorded in `nexi-cua/results/s1_bench.json`.

## v2 (2026-12-27) — desktop-control expansion + measured latency

v2 trains on v1's browser episodes plus 16 desktop-application control episodes
(menus, dialogs, file pickers, tabs, scroll/zoom, rename/trash/print,
undo/clipboard) — the Vouy/Glide desktop-agent use case — plus harder
unserved-goal abstain rows. Same 1.14M-param architecture.

Measured (this machine, held-out n=1350 disjoint seed):

| Metric | v1 | v2 |
|--------|-----|-----|
| choice_accuracy | 1.0000 | 0.9972 |
| abstain precision / recall | 1.0 / 1.0 | 1.0 / 1.0 |
| ECE | 0.0232 | 0.0427 |
| pure inference latency (batch=1) | — | **2.10ms mean, 2.28ms p95** |
| train time (8 CPU cores) | ~33 min | **72 s** |

The 2ms number is the model forward pass only — the honest end-to-end step
budget adds AX-tree collection (tens of ms per platform) and actuation.
Even so, per-step decisions leave the LLM entirely: vs a cloud vision-model
computer-use loop (multi-second steps), tree-first local decisions are
40-100x faster on decision latency. See `docs/GLIDE-CUA-PLAN.md` for the
full analysis and integration plan.

Files: `s1_v2.pt` weights, `s1/data_v2.py` training data generator,
`s1/train_v2.py` training script (~72s on 8 CPU cores).

## Honest scope

The training distribution is synthetic and separable — 100% held-out is a
valid measurement *on that distribution*, not a claim of parity with
Jev/TypeSafe or frontier decision APIs. A real ranking claim needs a public
decision benchmark (or our own CUA eval once OSWorld lands).

## Usage

```python
from s1.model import S1
import torch
m = S1()
m.load_state_dict(torch.load("nexi-s1/s1_v1.pt",
                             map_location="cpu",
                             weights_only=True)["weights"])
out = m.decide("log in", [{"id": "b1", "action": "click",
                         "label": "Log in button"}])
# -> {"choice": 0, "probs": [...], "abstain_prob": p, "abstained": bool}
```
