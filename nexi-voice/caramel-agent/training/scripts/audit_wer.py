import argparse
import json
import random
import unicodedata

from faster_whisper import WhisperModel
from scipy.signal import resample_poly
import soundfile as sf

from generate import DATA, MANIFEST, ROOT, RATES, WORD, atomic_text, complete, lock, wav_path, write_metadata


def words(text):
    return WORD.findall(unicodedata.normalize("NFKC", text).casefold().replace("’", "'"))


def edits(reference, hypothesis):
    previous = list(range(len(hypothesis) + 1))
    for i, expected in enumerate(reference, 1):
        current = [i]
        for j, actual in enumerate(hypothesis, 1):
            current.append(min(current[-1] + 1, previous[j] + 1, previous[j - 1] + (expected != actual)))
        previous = current
    return previous[-1]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--all-new", action="store_true")
    args = parser.parse_args()
    rows = json.loads(MANIFEST.read_text(encoding="utf-8"))
    metadata = DATA / "metadata.csv"
    metadata_lock = DATA / "metadata.lock"
    accepted = [line.split("|", 1) for line in metadata.read_text(encoding="utf-8").splitlines()]
    if args.all_new:
        audited = set()
        for report in (ROOT / "logs").glob("*whisper-audit*.jsonl"):
            for line in report.read_text(encoding="utf-8").splitlines():
                try:
                    row = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if "id" in row and "wer" in row:
                    audited.add(row["id"])
        sample = [(clip, text) for clip, text in accepted if clip not in audited]
    else:
        sample = random.Random(697).sample(accepted, 20)
    if not sample:
        print('{"clips": 0}', flush=True)
        return
    model_path = ROOT.parent / "repos/NEXI-Caramel-Agent/models/base.en"
    model = WhisperModel(str(model_path), device="cpu", compute_type="int8", cpu_threads=1)
    results = []
    for clip, reference in sample:
        with lock(DATA / "locks" / clip):
            reject_path = DATA / "rejects" / f"{clip}.json"
            if not complete(clip) or reject_path.exists():
                raise RuntimeError(f"{clip} is no longer an accepted clip")
            audio, rate = sf.read(wav_path(clip, "wav"), dtype="float32")
            if rate != RATES["wav"] or audio.ndim != 1:
                raise RuntimeError(f"{clip} is not a 22.05 kHz mono clip")
            segments, _ = model.transcribe(resample_poly(audio, 320, 441), language="en",
                                           beam_size=5, temperature=0, vad_filter=False,
                                           without_timestamps=True, condition_on_previous_text=False)
            hypothesis = " ".join(segment.text.strip() for segment in segments)
            expected, actual = words(reference), words(hypothesis)
            errors = edits(expected, actual)
            result = dict(id=clip, text=reference, transcript=hypothesis,
                          edits=errors, reference_words=len(expected), wer=errors / len(expected))
            if result["wer"] > 0.3:
                with lock(metadata_lock):
                    quarantine = reject_path.with_suffix("")
                    quarantine.mkdir(exist_ok=True)
                    result["reason"] = "Whisper base.en WER > 0.3"
                    atomic_text(reject_path, json.dumps(result, ensure_ascii=False) + "\n")
                    for folder in RATES:
                        wav_path(clip, folder).replace(quarantine / f"{folder}.wav")
                    write_metadata(rows)
            results.append(result)
            print(json.dumps(result, ensure_ascii=False), flush=True)
    total_errors = sum(row["edits"] for row in results)
    total_words = sum(row["reference_words"] for row in results)
    print(json.dumps(dict(clips=len(results), edits=total_errors, reference_words=total_words,
                          wer=total_errors / total_words,
                          quarantined=[row["id"] for row in results if "reason" in row])), flush=True)


if __name__ == "__main__":
    main()
