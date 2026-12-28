import argparse
import json
from pathlib import Path
import resource
import statistics
import sys
import time

import numpy as np
import soundfile as sf
from generate import DATA, ROOT


AGENT = ROOT.parent / "repos/NEXI-Caramel-Agent"
TEST = ROOT / "piper-finetune/corpus/test.csv"


def synthesize(voice_path, out):
    sys.path.insert(0, str(AGENT))
    from agent import session
    from piper_tts import PiperVoice
    from piper_tts.config import PiperConfig

    config = PiperConfig.from_dict(json.loads(voice_path.with_suffix(".onnx.json").read_text()))
    voice = PiperVoice(session(voice_path, 4), config)
    out.mkdir(parents=True, exist_ok=True)
    durations, timings = [], []
    for line in TEST.read_text().splitlines():
        clip, text = line.split("|", 1)
        start = time.perf_counter()
        audio = np.concatenate([chunk.audio_float_array for chunk in voice.synthesize(text)])
        timings.append(time.perf_counter() - start)
        durations.append(len(audio) / config.sample_rate)
        sf.write(out / f"{clip}.wav", audio, config.sample_rate)
    print(json.dumps(dict(clips=len(timings), rtf=sum(timings) / sum(durations),
                          peak_rss_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024)))


def score(out):
    from faster_whisper import WhisperModel
    from resemblyzer import VoiceEncoder, preprocess_wav
    from scipy.signal import resample_poly
    from math import gcd

    from audit_wer import edits, words

    model = WhisperModel(str(AGENT / "models/base.en"), device="cpu", compute_type="int8", cpu_threads=4)
    encoder = VoiceEncoder(device="cpu", verbose=False)
    rows = []
    for line in TEST.read_text().splitlines():
        clip, text = line.split("|", 1)
        expected = words(text)
        row = dict(id=clip, text=text, reference_words=len(expected))
        embeddings = {}
        for label, folder in (("teacher", DATA / "wav48"), ("stock", out / "stock"), ("student", out / "student")):
            audio, rate = sf.read(folder / f"{clip}.wav", dtype="float32")
            vad_audio = preprocess_wav(audio, source_sr=rate)
            divisor = gcd(16000, rate)
            audio_16k = resample_poly(audio, 16000 // divisor, rate // divisor)
            segments, _ = model.transcribe(audio_16k, language="en", beam_size=5, vad_filter=False,
                                           without_timestamps=True, condition_on_previous_text=False)
            row[label + "_edits"] = edits(expected, words(" ".join(seg.text for seg in segments)))
            embeddings[label] = encoder.embed_utterance(vad_audio)
            if label != "teacher":
                row[label + "_cosine"] = float(np.dot(embeddings["teacher"], embeddings[label]))
        rows.append(row)
        print(json.dumps(row), flush=True)
    total = sum(row["reference_words"] for row in rows)
    result = dict(clips=len(rows), reference_words=total)
    for label in ("teacher", "stock", "student"):
        result[label + "_wer"] = sum(row[label + "_edits"] for row in rows) / total
        if label != "teacher":
            result[label + "_cosine"] = statistics.mean(row[label + "_cosine"] for row in rows)
    print(json.dumps(result), flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("out", type=Path)
    parser.add_argument("--voice", type=Path)
    args = parser.parse_args()
    if args.voice:
        synthesize(args.voice, args.out)
    else:
        score(args.out)


if __name__ == "__main__":
    main()
