import argparse
from collections import Counter
from contextlib import contextmanager
import fcntl
import json
import os
from pathlib import Path
import random
import re
import sys
import time

import numpy as np
import soundfile as sf
from scipy.signal import resample_poly


ROOT = Path(__file__).resolve().parent
RUNTIME = Path("/home/ubuntu/repos/NEXI-Caramel-2-HF-upload")
DATA = ROOT / "dataset"
MANIFEST = ROOT / "sentences.json"
SEED = 697
COUNT = 1500
WORD = re.compile(r"[^\W\d_]+(?:['’][^\W\d_]+)*")
RATES = {"wav": 22050, "wav48": 48000}


@contextmanager
def lock(path, nonblocking=False):
    with path.open("a") as handle:
        fcntl.flock(handle, fcntl.LOCK_EX | (fcntl.LOCK_NB if nonblocking else 0))
        yield


def atomic_text(path, content):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(content, encoding="utf-8")
    tmp.replace(path)


def prepare():
    from piper_tts.phonemize_espeak import EspeakPhonemizer

    with lock(ROOT / "prepare.lock"):
        if MANIFEST.exists():
            raise RuntimeError(f"Refusing to replace {MANIFEST}")
        candidates = []
        seen = set()
        for line in (ROOT / "lj_speech_filelist.txt").read_text(encoding="utf-8").splitlines():
            source, _, raw = line.partition("|")
            text = " ".join(raw.replace("“", '"').replace("”", '"').split()).strip('"')
            key = tuple(word.casefold() for word in WORD.findall(text))
            if (not re.fullmatch(r"LJ\d{3}-\d{4}\.wav", Path(source).name)
                    or not key or key in seen or not 4 <= len(key) <= 20
                    or not text[0].isupper() or text[-1] not in ".?!"
                    or "|" in text or any(c.isdigit() for c in text)):
                continue
            seen.add(key)
            candidates.append((Path(source).stem, text))
        rng = random.Random(SEED)
        rng.shuffle(candidates)
        phonemizer = EspeakPhonemizer()
        selected, reserve = [], []
        coverage = Counter()
        for item in candidates:
            phones = "".join("".join(part) for part in phonemizer.phonemize("en-us", item[1]))
            phones = "".join(c for c in phones if c.isalpha())
            pairs = set(zip(phones, phones[1:]))
            if len(selected) < COUNT and any(coverage[pair] < 3 for pair in pairs):
                selected.append(item)
                coverage.update(pairs)
            else:
                reserve.append(item)
        selected.extend(reserve[:COUNT - len(selected)])
        if len(selected) != COUNT or len({clip for clip, _ in selected}) != COUNT:
            raise RuntimeError("Not enough unique LJ Speech sentences")
        rng.shuffle(selected)
        atomic_text(MANIFEST, json.dumps(selected, ensure_ascii=False, indent=2) + "\n")
        print(f"Prepared {len(selected)} sentences from {len(candidates)} eligible rows; "
              f"{len(coverage)} phoneme-character bigrams in the coverage pass", flush=True)


def validate(audio, rate, words):
    if audio.ndim != 1 or not audio.size or not np.isfinite(audio).all():
        return "invalid waveform"
    peak = float(np.max(np.abs(audio)))
    rms = float(np.sqrt(np.mean(np.square(audio, dtype=np.float64))))
    if rms < 0.003 or peak < 0.015:
        return "silent or near-silent"
    if peak >= 0.9999:
        return "clipped or at full scale"
    duration = len(audio) / rate
    if not max(0.8, 0.14 * words) <= duration <= 1.1 + 0.8 * words:
        return "duration outside word-count bounds"
    return None


def wav_path(clip, folder):
    return DATA / folder / f"{clip}.wav"


def complete(clip):
    return all(wav_path(clip, folder).is_file() for folder in RATES)


def write_metadata(rows):
    atomic_text(DATA / "metadata.csv", "".join(f"{clip}|{text}\n" for clip, text in rows if complete(clip)))


def run(index, workers):
    rows = json.loads(MANIFEST.read_text(encoding="utf-8"))
    for subdir in (*RATES, "rejects", "locks"):
        (DATA / subdir).mkdir(parents=True, exist_ok=True)
    meta_lock = DATA / "metadata.lock"
    with lock(meta_lock):
        write_metadata(rows)
    engine = None
    for clip, text in rows[index::workers]:
        reject_path = DATA / "rejects" / f"{clip}.json"
        try:
            with lock(DATA / "locks" / clip, nonblocking=True):
                if complete(clip) or reject_path.exists():
                    continue
                if engine is None:
                    import torch

                    sys.path.insert(0, str(RUNTIME))
                    from caramel_lite import CaramelEngine

                    torch.set_num_threads(4)
                    torch.set_num_interop_threads(1)
                    engine = CaramelEngine(RUNTIME, device="cpu", lite=False)
                    print(f"Worker {index}/{workers}: exact model loaded", flush=True)
                print(f"START {clip} {len(WORD.findall(text))} words", flush=True)
                start = time.monotonic()
                original = engine.synthesize(text, voice="caramel-2-female", seed=SEED, steps=16,
                                             style="normal", best_of=1)
                words = len(WORD.findall(text))
                reason = validate(original, 48000, words)
                if reason is None:
                    resampled = resample_poly(original, 147, 320)
                    reason = validate(resampled, 22050, words)
                result = dict(id=clip, audio_s=len(original) / 48000, wall_s=time.monotonic() - start)
                if reason:
                    result.update(reason=reason, text=text)
                    atomic_text(reject_path, json.dumps(result, ensure_ascii=False) + "\n")
                    print("REJECT", json.dumps(result), flush=True)
                    continue
                with lock(meta_lock):
                    for folder, audio, subtype in (("wav48", original, "PCM_24"), ("wav", resampled, "PCM_16")):
                        path = wav_path(clip, folder)
                        tmp = path.with_suffix(".tmp")
                        sf.write(tmp, audio, RATES[folder], format="WAV", subtype=subtype)
                        tmp.replace(path)
                    write_metadata(rows)
                print("ACCEPT", json.dumps(result), flush=True)
        except BlockingIOError:
            continue
    print(f"DONE worker {index}/{workers}", flush=True)


def main():
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="action", required=True)
    sub.add_parser("prepare")
    worker = sub.add_parser("worker")
    worker.add_argument("index", type=int)
    worker.add_argument("workers", type=int)
    args = parser.parse_args()
    if args.action == "prepare":
        prepare()
    elif not 0 <= args.index < args.workers:
        parser.error("worker index must be in [0, workers)")
    else:
        run(args.index, args.workers)


if __name__ == "__main__":
    main()
