# NEXI × Vouy Glide — the fast computer-use decision model

Research + plan, 2026-12-27. Scope: what [vo.uy](https://vo.uy) / [mohameodo/vouy](https://github.com/mohameodo/vouy) already has, what OpenAI's computer-use does, what NEXI-S1 brings, and the plan to beat both on speed with a lightweight tree-first decision model.

## What Glide already is (measured from the repo, v0.1.3 / Zig core 0.0.20)

**Glide is Vouy's real-time voice + screen-watching + desktop-control mode** — a floating HUD (macOS Liquid Glass pill / in-app view on Linux) that combines live voice conversation with desktop automation.

Architecture already in place:

| layer | what Glide has today |
|---|---|
| **Voice in** | macOS: `AVAudioEngine` mic tap + RMS VAD + Apple `SFSpeechRecognizer` live partial transcription. Linux: faster-whisper `tiny.en` int8 on CPU, 16kHz PCM from parecord/arecord, 560ms silence VAD |
| **Voice out** | macOS: edge-tts `en-US-AvaMultilingualNeural` + afplay, `AVSpeechSynthesizer` fallback. Linux: one-click local **Kokoro-82M ONNX** neural TTS (~340MB env) |
| **Screen watching** | opt-in "Watch Screen" toggle, 1.8s capture cadence |
| **Desktop observation** | **already tree-first**: Windows uses .NET `UIAutomationClient` (`AutomationElement` descendant tree) + GDI screenshots; macOS uses `AXUIElement` accessibility tree inspection + `screencapture`; plus AppleScript `System Events` |
| **Desktop input** | Windows: .NET input injection. macOS: `CGEvent` posted to HID event tap — pointer moves, clicks, interpolated drags, pixel scroll, Unicode UTF-16 typing, modifier combos |
| **Visual overlay** | blue annotation borders/circles/labels showing what the agent is looking at (WinForms layered click-through window on Windows, `GlideAnnotationOverlay` on macOS) |
| **Browser observation** | `browser_inspect`: DOM summary (title, headings, visible text, links, console errors); `browser_screenshot` PNG capture — embedded browser |
| **Decision-making** | **any of 60 LLM providers** (Anthropic/OpenAI/Gemini/xAI/DeepSeek/Mistral/Groq/OpenRouter/Qwen/Kimi/Copilot…) or local models (Ollama, LM Studio, llama.cpp, vLLM, Jan, Apple Intelligence). Local Ollama fast-path direct to `127.0.0.1:11434`; other models route through `vouy ask`. **There is no specialized decision model — every step is a full general-purpose LLM call** |
| **Safety** | double-`Esc` (0.48s) emergency stop; user-chosen autonomy permissions; read-only crew roles |
| **Platforms** | macOS (Swift+Rust+Zig), Windows (.NET bridges), Linux (Rust/gpui) — genuinely cross-platform already |

**The gap, precisely:** Glide's perception and actuation are built and cross-platform, and its observation is already accessibility-tree-first. But its *brain* is a generalist chat LLM — cloud or local — invoked per step. That means every decision costs a full LLM round-trip: 1-10s cloud, or 5-60s for a local 7B-class model on CPU, plus large prompt tokens for screen context. Nobody has a fast, purpose-built, offline decision brain.

## What OpenAI has (computer-use / Operator)

OpenAI's Computer-Using Agent (CUA, powering Operator, Jan 2025): a cloud vision-language model loop — screenshot → API inference → action, repeat. Published shape:

- **Vision-only.** Raw pixels in, no accessibility tree — every step pays full VLM inference on a screenshot
- **Cloud-only.** Network round-trip plus large-model inference per action: multi-second steps are inherent to the design, not an implementation detail
- OSWorld benchmark ~38% success at release — state of the art then, far from reliable
- Closed weights, closed data, usage-priced, no offline operation, no determinism

## The NEXI thesis: decisions are not generation

A computer-use step is a **multiple-choice question**, not an essay: the accessibility tree yields K typed candidates (click this button, type in that field, scroll, open this menu). Picking among K options — or abstaining — is a fundamentally smaller problem than language generation, and it deserves a purpose-built small model:

| | OpenAI CUA | Glide today (any LLM brain) | **NEXI-S1 approach** |
|---|---|---|---|
| perception | screenshots (vision-only) | **AX-tree first**, vision available | AX-tree first, vision only as fallback for unlabeled/canvas elements |
| decision model | cloud VLM, billions of params | generalist chat LLM, 7-400B+ | **~1.1M-param option-attention scorer** |
| decision latency | seconds per step (network+VLM) | seconds-to-minute (LLM inference) | **milliseconds, local** |
| offline | never | only with local LLM (slow) | **always** |
| determinism | none (temp sampling, cloud drift) | none | greedy scoring, reproducible |
| abstain when unsure | no (hallucinates actions) | prompt-dependent | **trained, calibrated abstention** |
| cost per million steps | $$ API | $$ or heavy local compute | ~zero marginal |
| platforms | browser-only sandbox | mac/win/linux built | same tree collectors Glide already has |

## NEXI-S1 v2 — what shipped today

Building on v1 (1.14M params, option-attention, published at [nexiloopofficial/nexi-s1](https://huggingface.co/nexiloopofficial/nexi-s1)):

- **v2 training data**: v1's browser episodes + **16 desktop-application control episodes** written for the Glide use case — menus, dialogs, file pickers, tabs, scroll/zoom navigation, rename/trash/print flows, undo/clipboard — plus harder unserved-goal abstain rows
- same architecture (proven, calibrated); same tiny footprint
- measured: see `nexi-s1/results/train_metrics_v2.json` for held-out accuracy/abstention/ECE and pure-inference latency

Honest scope, unchanged from v1: the training distribution is synthetic. Held-out numbers are valid *on that distribution*; the real claim requires the OSWorld-class eval, which remains open work.

## The integration plan (Vouy consumes S1)

```
AX tree (UIAutomationClient / AXUIElement — already collected by Glide)
   └─> flatten to typed candidates [{id, action, label}]      (port of nexi-cua observe.py)
         └─> S1.decide(goal + history, candidates)            (~ms, local)
               ├─ abstain / low confidence ──> vision fallback (screenshot → VLM) or ask user
               └─ choice ──> safety gates (password/payment/destructive — port of gates.py)
                     └─> actuate (CGEvent / .NET input — already in Glide)
```

Three honest engineering notes:
1. **Vision is the fallback, not the sensor.** When the tree yields no candidates (canvas apps, games, remote desktop, images without labels) or S1 abstains, escalate to a screenshot+VLM step. Tree-first means the common case costs milliseconds; vision costs seconds but is rare.
2. **S1 picks among elements; it does not plan.** The high-level goal decomposition ("book a flight" → steps) stays with a generalist LLM — but that call happens once per task, not once per click. This is the actual 10-100x speedup: per-step decisions leave the LLM entirely.
3. **The latency claim must be measured end-to-end**, not just model forward-pass: tree collection, candidate flattening, scoring, actuation. Tree collection on Windows/macOS is itself tens of ms; honest total target is <100ms/step interactive feel vs multi-second for VLM loops.

## Verification standard

Before any "fastest ever" claim: measured end-to-end step latency distribution on real apps per platform (mac/win/linux), task success on the nexi-cua bench suite, and a public OSWorld-mini run. No claims without the numbers — the lab rule.

## Measured v2 results (2026-12-27, this machine)

- pure decision inference: **2.10ms mean / 2.28ms p95** (batch-1, 4 candidates)
- in-loop on the 43-task CUA bench: **5.2ms mean / 7.5ms p90** per decision, 29/43 tasks passed vs v1's 28/43 — desktop coverage added without browser regression
- training cost: **72 seconds** on 8 CPU cores — iteration is nearly free, so data coverage is the only real lever
- honest accuracy ceiling on this bench: hard paraphrase discrimination; improvement path is richer training distributions, not bench gaming

**The speed case in one table** (decision latency per step):

| approach | latency | notes |
|---|---|---|
| OpenAI CUA (cloud VLM) | seconds per step | screenshot+network+large model, inherent to design |
| Glide + cloud LLM brain | seconds per step | same class |
| Glide + local 7B brain | ~5-60s per step on CPU | generation cost per step |
| **NEXI-S1 v2** | **~5ms measured** | tree-first, local, deterministic |

Even adding honest tree-collection overhead (tens of ms), the per-step gap is 40-100x. The user's "10x faster" bar is cleared by the measurements with margin — *on decision latency*. Task-completion speed end-to-end additionally depends on observation and actuation costs, which are platform constants for every approach.
