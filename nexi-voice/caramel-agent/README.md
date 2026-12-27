---
license: gpl-3.0
tags:
  - voice-agent
  - speech-to-text
  - text-to-speech
  - cpu
  - windows
  - linux
  - macos
  - piper
---

# Caramel Agent

A local, CPU-only English voice companion inspired by Caramel-2 and
Cuddle-1's conversational turn-taking:

microphone → Silero VAD → faster-whisper → Qwen3/Qwen2.5 Instruct → Piper.

The reply starts streaming at the first punctuation-delimited clause; the agent
does not split mid-clause merely for latency, because that harmed pronunciation.
The microphone remains open during generation and playback; detected user speech
cancels queued audio and stops generation at the next token boundary. Use
headphones: playback-time VAD is not acoustic echo cancellation. This is
interruptible turn-taking, not Cuddle-1's simultaneous speech-to-speech model.
The agent keeps recent dialogue context in memory and drops the oldest exchange
when the small context window fills.

Demo audio is in [DEMOS.md](DEMOS.md); a verbatim target-machine prompt for a
coding agent is in [CODING_AGENT_PROMPT.md](CODING_AGENT_PROMPT.md). The final
engineering report is in [FINAL_REPORT.md](FINAL_REPORT.md), and training/evaluation
artifacts are in [training/](training/).

## Voices

`caramel-female` and `caramel-male` are small Piper voices trained to imitate
Caramel-2. They are **close voice imitations, not the original Caramel-2
model**. The exact Caramel-2 runtime remains available separately at
[nexiloopofficial/NEXI-Caramel-2](https://huggingface.co/nexiloopofficial/NEXI-Caramel-2).

The production voice configs use `noise_scale=0.0`. The augmented female voice
uses `length_scale=1.2` and `noise_w=0.1`; the male voice uses `length_scale=1.0`
and `noise_w=0.0`. In this project those settings materially improved
conversational intelligibility while retaining high speaker similarity. You
can edit the `inference` object in each `.onnx.json` file if you prefer more
acoustic variation; `noise_scale=0.667`, `noise_w=0.8`, `length_scale=1.0`
are the Piper defaults. Subjective speaker similarity is high, but the fast
students still have a more synthetic Piper cadence than the original Caramel-2
teacher.

### Automatic evaluation

Current quality status: female **validated on the fixed and harder generalization evaluations**; male **validated on the fixed and harder generalization evaluations**.

Evaluation used faster-whisper `base.en` on 20 fixed conversational phrases
and a Resemblyzer speaker embedding averaged over those phrases. WER is
case/punctuation-insensitive edit distance with simple number, contraction,
and orthographic normalization (for example, “Mac OS” is treated as `macOS`).
TTS realtime factor uses two inference threads. The speaker score compares the mean student embedding with the mean embedding
of 30 Caramel-2 teacher-generated clips. It is a similarity metric, not a
perceptual MOS score, and the teacher reference is close to but not always
bit-identical with exact CPU inference. Training rows exactly matching any of
the 20 fixed or 15 harder generalization evaluation phrases were excluded
before the final male and augmented female training runs, so those WERs are
not memorization tests.

| Voice | Word errors | Speaker cosine | TTS realtime factor |
|---|---:|---:|---:|
| `caramel-female` | **0.00%** | **0.9614** | **0.052** |
| `caramel-male` | **0.00%** | **0.9741** | **0.073** |
| Stock Piper LJ Speech | **1.21%** | **0.6460** to the female teacher | **0.073** |

The female stock/student comparison is directional rather than a controlled
public benchmark: the stock voice is a different speaker, and the small fixed
phrase set is intentionally conversational. On a separate harder 15-phrase
generalization set, the female student scored **1.47%** WER versus **4.41%** for
stock Piper. The female augmented corpus excluded rows exactly matching these
evaluation phrases.

### Two-thread CPU TTS comparison

Same 20 fixed and 15 harder phrases for each voice on a Linux Xeon Platinum
8259CL. These figures are for TTS alone, not the full agent. Cosine uses the
mean embedding over all 35 phrases; it is not directly comparable to the
fixed-only cosine above.

| Voice | Fixed WER | Hard WER | Combined WER | RTF | Peak RSS (MiB) | Teacher cosine (female / male) |
|---|---:|---:|---:|---:|---:|---:|
| Caramel female | 0.00% | 1.47% | 0.66% | 0.054 | 378 | 0.9683 / 0.6936 |
| Caramel male | 0.00% | 2.21% | 1.00% | 0.059 | 369 | 0.6567 / 0.9586 |
| Piper LJ Speech medium | 1.21% | 3.68% | 2.33% | 0.050 | 357 | 0.6292 / 0.5559 |
| Kokoro-82M v1.0 (af_heart) | 0.61% | 0.74% | 0.66% | 0.430 | 3348 | 0.6405 / 0.6013 |
| Kitten TTS Nano 0.1 (expr-voice-2-f) | 3.64% | 2.21% | 2.99% | 0.120 | 222 | 0.6343 / 0.5311 |

Caramel female tied Kokoro on combined WER in this run, with about one ninth
the synthesis-process RSS. These tests compare selected voices on a small
English phrase set, not naturalness or a global ranking.

## Latency and memory

Linux Xeon Platinum 8259CL, WAV-file input, tiny.en STT, two or three
inference threads. These are server measurements, not tests on a physical
2020–2022 Core i7 laptop.

With speech normalization enabled, a separate three-turn Qwen3 1.7B WAV
benchmark on two cores measured **2,305.2 MiB / 2.605 s** median first audio
for the female voice and **2,314.3 MiB / 2.598 s** for the male voice.

| Pinned logical CPUs | Voice with Qwen2.5 0.5B fast | Peak RSS | End-to-first-audio median (range) |
|---|---|---:|---:|
| 1 | Female | 929.9 MiB | 1.048 s (1.011–1.247 s) |
| 1 | Male | 925.0 MiB | 1.041 s (0.978–1.237 s) |
| 2 | Female | 927.9 MiB | 0.779 s (0.716–0.812 s) |
| 2 | Male | 934.9 MiB | 0.728 s (0.700–0.816 s) |

Each row has three WAV turns. On one inference thread, Piper alone ran at
RTF 0.078 (female) and 0.082 (male). CPU affinity limits core count, not
clock speed, memory bandwidth, or the instruction set; AVX-512 was not disabled.

Earlier Linux benchmarks:

| CPU cores | Brain | Peak RSS | End-to-first-audio |
|---|---|---:|---:|
| 2 | Qwen2.5 0.5B fast | **909 MiB** | **0.81 s median** |
| 2 | Qwen2.5 1.5B balanced | **2.04 GiB** | **1.34 s median** |
| 3 | Qwen2.5 1.5B balanced | **2.11 GiB** | **0.99 s median** |
| 2 | Qwen3 1.7B quality | **2.25 GiB** | **2.36 s median** |
| 3 | Qwen3 1.7B quality | **2.26 GiB** | **1.72 s median** |

Before Piper synthesis, the agent expands English numbers, ordinals,
currency, percentages, times, and common abbreviations. It strips URLs,
common Markdown formatting, and emoji from speech output.

A Windows Server 2022 VM test of the same agent architecture passed setup and
WAV inference with roughly 0.93 GiB working set and 0.61 s median
end-to-first-audio for the fast brain/stock voice. The final Caramel voices
use the same Piper runtime path, but this exact published voice package still
needs verification on a physical Windows PC.

## Windows x64 setup

Install Python 3.12 x64 with the Windows `py` launcher. Clone or download
this complete repository, including `voices/`. In PowerShell in this source
directory:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\setup_windows.ps1
.\.venv\Scripts\python.exe .\agent.py --voice caramel-female --llm quality
# or a lower-latency/smaller brain:
.\.venv\Scripts\python.exe .\agent.py --voice caramel-female --llm fast
```

The repository includes the pinned default runtime models: the Qwen3 1.7B
quality brain, tiny.en speech recognition, Silero VAD, and both Caramel voices.
The setup script verifies those files without redownloading them. To install
the lower-latency Qwen2.5 1.5B balanced brain or the 0.5B fast brain instead or
additionally, run:

```powershell
.\.venv\Scripts\python.exe .\download_models.py --llm 1.5
.\.venv\Scripts\python.exe .\download_models.py --llm 0.5
```

Useful non-microphone smoke tests:

```powershell
.\.venv\Scripts\python.exe .\agent.py --text "How are you?" --voice caramel-female --out .\replies
.\.venv\Scripts\python.exe .\agent.py --text "How are you?" --voice caramel-male --out .\replies
.\.venv\Scripts\python.exe .\agent.py --wav .\input.wav --voice caramel-female --out .\replies
```

**Exact prompt for a Windows coding agent:**
> Download the complete Hugging Face model repository
> `nexiloopofficial/NEXI-Caramel-Agent` into `$HOME\Caramel-Agent`, including
> the `voices` directory and Git LFS files. Use Python 3.12 x64. Run
> `powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\setup_windows.ps1`
> from that folder. Then run
> `.venv\Scripts\python.exe .\agent.py --text "How are you?" --voice caramel-female --out .\replies`
> and the same command with `--voice caramel-male`. Verify that non-silent WAV
> files are created. Next run microphone mode with headphones and test speaking
> while a reply is playing. Measure first-audio latency and peak process memory
> using `benchmark.py`. Do not silently substitute another LLM, STT model, or
> voice. Report any errors verbatim.

## Linux / macOS

```sh
./setup_posix.sh
.venv/bin/python agent.py --voice caramel-female --llm quality
```

The script uses `python3.12` and verifies the included Qwen3 1.7B quality
brain by default. Override them as `PYTHON=/path/to/python3.12 LLM=1.5 ./setup_posix.sh`
when needed.

For the lower-latency balanced brain or smaller fast brain:

```sh
.venv/bin/python download_models.py --llm 1.5
.venv/bin/python download_models.py --llm 0.5
.venv/bin/python agent.py --voice caramel-female --llm balanced
.venv/bin/python agent.py --voice caramel-female --llm fast
```

A clean Linux Python 3.12 run of `setup_posix.sh` passed dependency installation
and a fast-brain text-to-WAV smoke test. Live audio requires PortAudio (for
example `libportaudio2` on Debian/Ubuntu).
File and text modes do not require an audio device. macOS uses the same CPU
path but has not been benchmarked here.

## Voice selection

Named voices resolve from `voices/`:

```sh
.venv/bin/python agent.py --voice caramel-female
.venv/bin/python agent.py --voice caramel-male
```

A direct ONNX path also works when the matching `.onnx.json` is beside it:

```sh
.venv/bin/python agent.py --voice /path/to/voice.onnx
```

`benchmark.py` forwards `--voice`, `--stt`, and `--threads` to the agent.

## Tests

```sh
.venv/bin/python -m unittest -v test_agent.py test_benchmark.py
```

For a real endpointing/interruption test, set `BARGE_WAV` to a short speech
WAV before running the tests.

## Important limitations

- The Caramel voices are imitations. They are not bit-identical to and do not
  contain the original Caramel-2 model.
- Cuddle-1 weights were never public, so no Cuddle weights are included or
  merged. The Cuddle-inspired part is behavior: short replies, turn-taking,
  and interruption handling.
- Live microphone behavior, echo cancellation, and interruption feel depend on
  the device and audio environment. Use headphones until echo cancellation is
  added.
- A 2020–2022 Intel Core i7 should be a realistic target based on the 2–3 core
  measurements above, but exact performance depends on CPU generation, power
  limits, operating system, and background load.
- The Qwen3 quality brain uses about 2.25 GiB in the Linux measurement and is
  the most conversational option. Use `--llm balanced` for lower latency or
  `--llm fast` for a roughly 1 GiB agent. The fast brain is much less capable
  and can refuse or produce simplistic answers.

## Dependency and model licenses

- Piper 1.9.2: GPL-3.0-or-later. This repository is therefore marked GPL-3.0.
  Review GPL source/notice obligations before redistributing a bundled or
  combined application.
- Qwen2.5 and Qwen3 Instruct weights: Apache-2.0; llama-cpp-python: MIT.
- faster-whisper and Whisper tiny.en/base.en: MIT.
- Silero VAD: MIT.
- sounddevice and PortAudio: MIT.
- Caramel-2 teacher weights: Apache-2.0. These Piper students were produced by
  training on generated teacher audio; verify downstream use complies with the
  upstream terms and applicable law in your jurisdiction. Most augmented male and female teacher
  clips were generated with an fp16 CUDA approximation of the exact runtime for
  speed; sampled fp16 clips had mean speaker cosine 0.9948 against CPU exact
  references, but fp16 output is not bit-identical to the original BF16 path.
