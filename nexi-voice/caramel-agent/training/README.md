# Training and evaluation artifacts

This directory archives the final reproducibility artifacts used for the published `caramel-female` and `caramel-male` Piper student voices.

## Contents

- `female/`: final augmented female training script/config, corpus build summary, fixed/generalization evaluation summaries, and checkpoint selection.
- `male/`: final augmented male training script/config, corpus build summary, available fixed/generalization evaluation summaries, and checkpoint selection.
- `scripts/`: corpus-building, orchestration, distillation, audit, evaluation, inference-sweep, post-processing, and release scripts used during the final work.

These are archival research artifacts, not a one-click training package. Several scripts contain the absolute paths used on the training machine and expect the separate Caramel-2 teacher checkout/model, a Piper warmstart checkpoint, CUDA-capable PyTorch for final augmented generation/training, faster-whisper, Resemblyzer, and the Piper training/inference environment. Adapt paths before rerunning.

## Data quality controls

The final augmented corpora were generated from Caramel-2 teacher output, audited with faster-whisper, filtered to exact transcript matches, and checked so rows exactly matching the fixed or harder generalization evaluation phrases were excluded before training. The summaries record the accepted/rejected counts:

- female: 1,517 perfect clips, 1,178 rejected or unaudited, 5,070.24 accepted seconds, 35 exact evaluation-text exclusions;
- male: 810 perfect clips, 569 rejected or unaudited, 2,911.84 accepted seconds, 20 exact evaluation-text exclusions.

## Final checkpoint selections

- female round-2 `best016`: fixed WER 0.00%, harder generalization WER 1.47%, speaker cosine 0.9614;
- male `best016`: fixed WER 0.00%, harder generalization WER 2.21%, speaker cosine 0.9741.

The raw multi-hour teacher corpora and large intermediate checkpoints are not included in this repository because of their size. The final distributable student ONNX voices are in `../voices/`.
