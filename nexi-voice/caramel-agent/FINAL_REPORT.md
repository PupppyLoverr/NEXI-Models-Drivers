# Caramel realtime voice agent — final report

## Final release

- Repository: https://huggingface.co/nexiloopofficial/NEXI-Caramel-Agent
- Use the repository's current head for the latest files. This report and the training/evaluation artifacts were first published in revision `d3863dd63fe0044b6e9908e88a54d8d5d831ee70`.
- Code/model validation revision: `37eccf4617a0c3d3e94d6cb69a5d57a3f65a7286`
- The original Linux release download contained 50 files, real LFS voice binaries, and passed all 9 unit tests. The follow-up changes below postdate that validation.

## Follow-up: speech normalization and comparison

The agent now expands common spoken forms such as currencies, times, and
abbreviations and removes URLs, common Markdown, and emoji before TTS. See
[the README](README.md#two-thread-cpu-tts-comparison) for the common-prompt
comparison against stock Piper, Kokoro, and Kitten TTS. On the same three WAV
inputs, the updated quality brain measured 2.605 s median first audio and
2,305.2 MiB peak RSS (female), and 2.598 s and 2,314.3 MiB (male), on two
Linux cores. The Windows figures below describe the earlier published revision.

### GPU continuation checkpoint selection

Both published best-016 ONNX voices remain unchanged. The continuation
checkpoints were evaluated with the same 35 prompts, inference settings,
and matching-teacher speaker cosine as the two-thread TTS comparison.

| Voice / checkpoint | Combined WER | Matching-teacher cosine | Decision |
|---|---:|---:|---|
| Female best-016 (baseline) | 0.66% (2/301) | 0.9683 | Keep |
| Female epoch 17 | 1.33% (4/301) | 0.9734 | Reject |
| Female epoch 24 | 2.99% (9/301) | 0.9737 | Reject |
| Male best-016 (baseline) | 1.00% (3/301) | 0.9586 | Keep |
| Male epoch 18 | 4.65% (14/301) | 0.9588 | Reject |

All three candidates worsened WER. Better validation loss or speaker
similarity alone was not enough to replace either voice. The female
continuation was stopped at the release deadline and the queued second male
run was canceled; the completed male pilot is reported above.

## What happened

The long delay was infrastructure, not a training crash. The exact Caramel-2 teacher is extremely slow on CPU, and male/female teacher-audio generation workers were repeatedly stopped when this Devin VM suspended. The male corpus therefore had to be recovered from partial audited output rather than completed in one continuous run.

After the VM was approved for GPU use, an NVIDIA T4 driver was installed safely. The fp16 CUDA teacher path made high-quality data generation practical. Teacher generations were audited with faster-whisper, exact evaluation phrases were removed from training rows, and augmented female/male Piper students were trained and evaluated.

One important late bug was found and fixed: the expanded conversational prompt plus the old 232-token history budget caused the first memory exchange to be dropped, so the agent asked the user for the project name instead of recalling it. The history budget was raised within the 512-token context, and the final memory test correctly answered: “Your project is called Solyra.”

A second important optimization was restoring a system-prompt cache warmup. This reduced first-response latency substantially. The conversational prompt was also revised with explicit response patterns because the small quality brain otherwise answered capability questions with generic filler.

SmolLM3-3B IQ4 was tested as an Apache-2.0 higher-quality brain. Its text quality was better in some cases, but in the tested quantized CPU configuration it was not realtime: the first benchmark turn took about 11 seconds to first audio and the three-turn median was 3.63 seconds on two cores. It was therefore not made the default. Qwen3-1.7B remains the quality default because it is smaller to download and met the realtime target much more closely.

## Final voice quality

Automatic evaluation used faster-whisper `base.en` and Resemblyzer speaker embeddings. WER is not a human perceptual/MOS score.

| Voice | Fixed 20-phrase WER | Harder 15-phrase generalization WER | Speaker cosine | TTS realtime factor |
|---|---:|---:|---:|---:|
| `caramel-female` | **0.00%** | **1.47%** | **0.9614** | **0.052** |
| `caramel-male` | **0.00%** | **2.21%** | **0.9741** | **0.073** |
| Stock Piper comparison | **1.21%** fixed | **4.41%** harder | **0.6460** to female teacher | **0.073** |

The selected female checkpoint is round-2 `best016`; the male checkpoint is also `best016` from its own run. Female inference uses `length_scale=1.2`, `noise_scale=0.0`, `noise_w=0.1`; male uses `length_scale=1.0`, `noise_scale=0.0`, `noise_w=0.0`.

Subjective audio checks confirm that both voices are intelligible and gender-appropriate, and the difficult sentence “Artificial voices often struggle with emotion, emphasis, and timing” is pronounced correctly. They still have a more synthetic Piper cadence than the original Caramel-2 teacher. They are close imitations, not the exact Caramel-2 model.

## Final realtime and memory measurements

### Linux Xeon Platinum 8259CL, WAV input, quality brain

| Cores | Voice | Peak RSS | Median end-of-speech → first audio |
|---|---|---:|---:|
| 2 | female | **2.25 GiB** | **2.36 s** |
| 2 | male | **2.26 GiB** | **2.30 s** |
| 3 | female | **2.26 GiB** | **1.72 s** |

### Windows Server 2022 VM validation, exact published code revision

Machine: Windows Server 2022, Xeon Platinum 8559C VM, 8 logical CPUs, 32 GiB RAM, Python 3.12.10 x64, PowerShell 5.1.

- `setup_windows.ps1`: passed, exit 0.
- Unit tests: 9/9 passed, including the interruption test.
- LFS: all 50 pinned files matched; both ONNX voices are real 63,516,051-byte binaries.
- All 14 smoke/benchmark replies were non-silent.

| Voice | Peak working set | Median end-of-speech → first audio | Range |
|---|---:|---:|---:|
| female | **2,263.5 MiB** | **1.702 s** | 0.946–2.100 s |
| male | **2,258.0 MiB** | **1.736 s** | 0.956–2.156 s |

These are strong realtime-conversational results for 3 CPU threads on the tested VM. They are not measurements on a physical 2020–2022 Core i7 laptop.

Lower-resource brains were previously measured on the same Linux runtime path: Qwen2.5-0.5B fast used about 909 MiB with 0.81 s median first audio on 2 cores; Qwen2.5-1.5B balanced used about 2.04 GiB with 1.34 s median on 2 cores and 0.99 s on 3 cores. Those rows were not rerun after the final conversational-prompt update.

## Conversation behavior

Implemented Cuddle-inspired behavior:

- microphone stays open during playback;
- user speech cancels queued audio and generation;
- streaming begins at the first punctuation-delimited clause;
- short conversational replies;
- recent dialogue context is retained in memory;
- oldest exchange is dropped when the context budget fills.

This is not Cuddle-1 itself. Cuddle-1 official weights were unavailable, no Cuddle weights were merged, and the system is not simultaneous speech-to-speech.

The final memory demonstration correctly recalls “Solyra” in both voices. The small local brain is still much weaker than a cloud LLM and can produce generic or imperfect follow-up questions.

## Demos

The release includes individual teacher, student, stock-voice, hard-sentence,
agent-reply, and memory-recall WAVs. See [DEMOS.md](DEMOS.md); no ZIP is needed.

## Setup prompt for a coding agent

The verbatim Windows coding-agent prompt is published in:

https://huggingface.co/nexiloopofficial/NEXI-Caramel-Agent/blob/main/CODING_AGENT_PROMPT.md

Current text:

```text
Download the complete Hugging Face model repository
`nexiloopofficial/NEXI-Caramel-Agent` into `$HOME\Caramel-Agent`, including
the `voices` directory and Git LFS files. Use Python 3.12 x64. Run
`powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\setup_windows.ps1`
from that folder. Then run
`.venv\Scripts\python.exe .\agent.py --text "How are you?" --voice caramel-female --out .\replies`
and the same command with `--voice caramel-male`. Verify that non-silent WAV
files are created. Next run microphone mode with headphones and test speaking
while a reply is playing. Measure first-audio latency and peak process memory
using `benchmark.py`. Do not silently substitute another LLM, STT model, or
voice. Report any errors verbatim.
```

## Honest limitations

- Not the exact Caramel-2 voice model; these are fast Piper student imitations.
- More synthetic cadence than the Caramel-2 teacher despite high speaker similarity.
- No human MOS/perceptual evaluation.
- No physical 2020–2022 Intel laptop measurement yet.
- No live microphone test on a real user machine.
- Playback-time VAD is not acoustic echo cancellation; headphones are required.
- Quality brain peaks around 2.2–2.3 GiB in measured use, so total system memory use on an 8 GB laptop depends on the OS and other applications.
- The exact Caramel-2 runtime remains separate at https://huggingface.co/nexiloopofficial/NEXI-Caramel-2 and is not realtime on CPU.
