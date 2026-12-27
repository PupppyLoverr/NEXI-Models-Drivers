import argparse
import json
from pathlib import Path
import statistics
import sys
import time

import numpy as np
import soundfile as sf

AGENT = Path('/home/ubuntu/repos/NEXI-Caramel-Agent')
PHRASES = [
    "Hi, I'm Caramel. It's really good to meet you.",
    "That's a great question, and here's the short answer.",
    "I can help you write, debug, and understand your code.",
    "I'm listening, so go ahead whenever you're ready.",
    "Let's take this one step at a time.",
    "I stopped speaking because you interrupted me.",
    "The quick brown fox jumps over the lazy dog.",
    "Today is Saturday, December twenty-sixth.",
]


def words(text):
    import re, unicodedata
    return re.findall(r"[a-z0-9']+", unicodedata.normalize('NFKC', text).casefold().replace('’', "'"))


def edits(reference, hypothesis):
    previous = list(range(len(hypothesis) + 1))
    for i, expected in enumerate(reference, 1):
        current = [i]
        for j, actual in enumerate(hypothesis, 1):
            current.append(min(current[-1] + 1, previous[j] + 1, previous[j - 1] + (expected != actual)))
        previous = current
    return previous[-1]


def synthesize_voice(path, outdir):
    sys.path.insert(0, str(AGENT))
    from agent import session
    from piper_tts import PiperVoice
    from piper_tts.config import PiperConfig

    config = PiperConfig.from_dict(json.loads(path.with_suffix('.onnx.json').read_text()))
    voice = PiperVoice(session(path, 4), config)
    outdir.mkdir(parents=True, exist_ok=True)
    timings = []
    durations = []
    files = []
    for i, text in enumerate(PHRASES):
        start = time.perf_counter()
        audio = np.concatenate([chunk.audio_float_array for chunk in voice.synthesize(text)])
        timings.append(time.perf_counter() - start)
        durations.append(len(audio) / config.sample_rate)
        target = outdir / f'{i+1:02d}.wav'
        sf.write(target, audio, config.sample_rate)
        files.append(target)
    return files, sum(timings) / sum(durations), config.sample_rate


def teacher_embedding(root, encoder, preprocess_wav):
    clips = sorted((root / 'dataset/wav48').glob('*.wav'))[:30]
    embeds = []
    for path in clips:
        audio, rate = sf.read(path, dtype='float32')
        embeds.append(encoder.embed_utterance(preprocess_wav(audio, source_sr=rate)))
    return np.mean(embeds, axis=0)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--voice', nargs='+', required=True,
                        help='label=path')
    parser.add_argument('--teacher', nargs='+', required=True,
                        help='label=workspace')
    args = parser.parse_args()
    from faster_whisper import WhisperModel
    from resemblyzer import VoiceEncoder, preprocess_wav
    from scipy.signal import resample_poly

    asr = WhisperModel(str(AGENT / 'models/base.en'), device='cpu', compute_type='int8', cpu_threads=2)
    encoder = VoiceEncoder(device='cpu', verbose=False)
    teachers = {label: teacher_embedding(Path(root), encoder, preprocess_wav)
                for item in args.teacher for label, root in [item.split('=', 1)]}
    rows = []
    for item in args.voice:
        label, path_s = item.split('=', 1)
        path = Path(path_s)
        files, rtf, sample_rate = synthesize_voice(path, args.out / label)
        row = {'voice': label, 'rtf': rtf, 'clips': len(files)}
        all_edits = all_words = 0
        embeds = []
        transcripts = []
        for file, reference in zip(files, PHRASES):
            audio, rate = sf.read(file, dtype='float32')
            from math import gcd
            divisor = gcd(16000, rate)
            audio16 = resample_poly(audio, 16000 // divisor, rate // divisor)
            segments, _ = asr.transcribe(audio16, language='en', beam_size=5, vad_filter=False,
                                         without_timestamps=True, condition_on_previous_text=False)
            transcript = ' '.join(seg.text for seg in segments)
            expected, actual = words(reference), words(transcript)
            err = edits(expected, actual)
            all_edits += err
            all_words += len(expected)
            transcripts.append({'reference': reference, 'transcript': transcript, 'edits': err})
            embeds.append(encoder.embed_utterance(preprocess_wav(audio, source_sr=rate)))
        row['wer'] = all_edits / all_words
        mean_embed = np.mean(embeds, axis=0)
        for teacher_label, teacher in teachers.items():
            row[teacher_label + '_cosine'] = float(np.dot(mean_embed, teacher) /
                                                   (np.linalg.norm(mean_embed) * np.linalg.norm(teacher)))
        row['items'] = transcripts
        rows.append(row)
        print(json.dumps(row), flush=True)
    summary = {'voices': [{k: v for k, v in row.items() if k != 'items'} for row in rows]}
    (args.out / 'summary.json').write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary), flush=True)


if __name__ == '__main__':
    main()
