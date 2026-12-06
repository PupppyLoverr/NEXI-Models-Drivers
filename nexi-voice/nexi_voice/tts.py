"""TTS engine adapters. Each engine yields float32 PCM chunks via speak_stream.
"""
from __future__ import annotations

import os as _os


class PocketTTS:
    """Kyutai Pocket TTS (pip: pocket-tts>=4). Streaming chunk API."""
    sample_rate = 24000

    def __init__(self, variant: str = "english_18m_2026-10",
                 voice: str | None = None):
        from pocket_tts import TTSModel
        from pocket_tts.default_parameters import (
            get_default_voice_for_language)
        self._model = TTSModel.load_model(language=variant)
        self.sample_rate = self._model.sample_rate
        self._state = self._model.get_state_for_audio_prompt(
            voice or get_default_voice_for_language("en"))

    def speak_stream(self, text: str):
        for chunk in self._model.generate_audio_stream(
                self._state, text_to_generate=text):
            yield chunk


class KokoroTTS:
    """Kokoro-82M (pip: kokoro) — fallback/reference engine."""
    sample_rate = 24000

    def __init__(self):
        from kokoro import KPipeline
        self._pipe = KPipeline(lang_code="a")

    def speak_stream(self, text: str):
        for _gs, _ps, audio in self._pipe(text, voice="af_heart", speed=1.0):
            yield audio




class KittenTTS2:
    """Kitten TTS 2 Mini (KittenML, apache-2.0): 82M params, 82.7 MB int8 ONNX,
    16 languages, 118 voices. Run in the voice venv (torchaudio-free).
    NOTE: kittenml's frontend uses a torch BART g2p fallback, so peak RSS is
    ~0.86 GB on CPU even though the synthesizer itself is tiny. RTF measured
    0.72-0.91 steady-state (first utterance slower: BART warmup)."""
    sample_rate = 24000

    def __init__(self, voice: str = "Eleanor"):
        from kittenml import KittenTTS as _K
        self._m = _K("KittenML/kitten-tts-2-mini", backend="onnx")
        self._voice = voice

    def speak_stream(self, text: str):
        yield self._m.generate(text, voice=self._voice)



class Ming3TTS:
    """Ming-3.0-tts-0.5B via audio.cpp GGUF (MIT) — the emotion tier.
    Structured emotion / voice-design / paralinguistic control (ElevenLabs-class
    directability), 44.1 kHz mono output, 7 languages, voice cloning.
    Runs the audiocpp_cli binary on the Q8_0 GGUF — no Python torch in the loop.
    Publisher-measured peak CPU RSS ~1 GB (RTX-5090 host, 8 threads); our own
    CPU-only measurements in BENCHMARKS.md. NOT the sub-500MB tier — that tier
    is kitten/pocket; this is the quality/emotion tier, honestly heavier.

    emotion: e.g. "happy", "sad", "angry", "calm" — passed to the emotion template.
    instruct: freeform voice design, e.g. "A warm excited young woman, fast paced".
    """
    sample_rate = 44100

    def __init__(self, gguf: str, cli: str = "audiocpp_cli",
                 voice_ref: str | None = None, instruct: str | None = None,
                 emotion: str | None = None, language: str = "en",
                 threads: int = 7):
        self._gguf = gguf
        self._cli = cli
        self._voice_ref = voice_ref
        self._instruct = instruct
        self._emotion = emotion
        self._lang = language
        self._threads = threads

    def _synthesize(self, text: str, out_wav: str):
        import subprocess, tempfile, os
        cmd = [self._cli, "--family", "ming3_tts", "--backend", "cpu",
               "--model", self._gguf, "--text", text,
               "--out", out_wav, "--threads", str(self._threads),
               "--request-option", f"language={self._lang}"]
        if self._emotion:
            cmd += ["--task", "tts", "--request-option", "template_name=emotion",
                    "--request-option", f"emotion={self._emotion}"]
        elif self._instruct:
            cmd += ["--task", "vdes", "--request-option", f"instruct={self._instruct}"]
        else:
            cmd += ["--task", "tts"]
        if self._voice_ref:
            cmd += ["--voice-ref", self._voice_ref]
        r = subprocess.run(cmd, capture_output=True, timeout=1800)
        if r.returncode != 0:
            raise RuntimeError(f"audiocpp failed: {r.stderr.decode()[-500:]}")
        return out_wav

    def speak_stream(self, text: str):
        import tempfile, os, wave
        import numpy as np
        with tempfile.TemporaryDirectory() as td:
            wav = os.path.join(td, "out.wav")
            self._synthesize(text, wav)
            with wave.open(wav, "rb") as w:
                frames = w.readframes(w.getnframes())
                sw = w.getsampwidth()
            if sw == 2:
                pcm = np.frombuffer(frames, dtype=np.int16).astype(np.float32) / 32768.0
            else:
                pcm = np.frombuffer(frames, dtype=np.float32)
            chunk = self.sample_rate // 4
            for i in range(0, len(pcm), chunk):
                yield pcm[i:i + chunk]


ENGINES = {"pocket": PocketTTS,
           "pocket-2m": lambda: PocketTTS("english_2m_2026-10"),
           "pocket-7m": lambda: PocketTTS("english_7m_2026-10"),
           "pocket-flagship": lambda: PocketTTS("english_2026-10"),
           "kokoro": KokoroTTS,
           "kitten": KittenTTS2,
           "ming3": lambda: Ming3TTS(gguf=_os.environ.get("MING3_GGUF", "models/ming-3.0-tts-0.5b-q8_0.gguf"),
                             instruct=_os.environ.get("MING3_INSTRUCT"),
                             emotion=_os.environ.get("MING3_EMOTION"))}


def load_engine(name: str):
    return ENGINES[name]()
