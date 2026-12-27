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
    "We can work through this together.",
    "Tell me what you need, and I'll help.",
    "Could you say that another way?",
    "What would you like to work on first?",
    "The good news is that the fix is simple.",
    "If something breaks, I'll help you fix it.",
    "Please interrupt me if I get something wrong.",
    "This version should use less memory.",
    "Let's verify it before we publish anything.",
    "The system should work on Windows, macOS, and Linux.",
    "A natural voice has rhythm, tone, and emotion.",
    "The quick brown fox jumps over the lazy dog.",
    "Today is Saturday, December twenty-sixth.",
    "I can slow down if that helps.",
]


ONES = {
    "zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
    "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
    "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14, "fifteen": 15,
    "sixteen": 16, "seventeen": 17, "eighteen": 18, "nineteen": 19,
}
TENS = {"twenty": 20, "thirty": 30, "forty": 40, "fifty": 50,
        "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90}
ORDINALS = {
    "first": 1, "second": 2, "third": 3, "fourth": 4, "fifth": 5,
    "sixth": 6, "seventh": 7, "eighth": 8, "ninth": 9, "tenth": 10,
    "eleventh": 11, "twelfth": 12, "thirteenth": 13, "fourteenth": 14,
    "fifteenth": 15, "sixteenth": 16, "seventeenth": 17, "eighteenth": 18,
    "nineteenth": 19, "twentieth": 20, "thirtieth": 30,
}


def number_tokens(token):
    import re
    ordinal = re.fullmatch(r"(\d+)(?:st|nd|rd|th)", token)
    if ordinal:
        return [ordinal.group(1)]
    if token in ONES:
        return [str(ONES[token])]
    if token in ORDINALS:
        return [str(ORDINALS[token])]
    if "-" in token:
        left, right = token.split("-", 1)
        if left in TENS and right in ONES:
            return [str(TENS[left] + ONES[right])]
        if left in TENS and right in ORDINALS:
            return [str(TENS[left] + ORDINALS[right])]
    if token in TENS:
        return [str(TENS[token])]
    return [token]


CONTRACTIONS = {
    "i'm": ["i", "am"], "it's": ["it", "is"], "that's": ["that", "is"],
    "here's": ["here", "is"], "i'll": ["i", "will"], "you're": ["you", "are"],
    "we're": ["we", "are"], "we'll": ["we", "will"], "let's": ["let", "us"],
    "don't": ["do", "not"], "can't": ["can", "not"], "won't": ["will", "not"],
}


def words(text):
    import re, unicodedata
    tokens = re.findall(r"[a-z0-9']+(?:-[a-z0-9']+)?", unicodedata.normalize('NFKC', text).casefold().replace('’', "'"))
    expanded = []
    for token in tokens:
        for part in CONTRACTIONS.get(token, number_tokens(token)):
            expanded.extend(part.split('-') if '-' in part and not part.isdigit() else [part])
    normalized = []
    skip = False
    for index, token in enumerate(expanded):
        if skip:
            skip = False
            continue
        if token == "mac" and index + 1 < len(expanded) and expanded[index + 1] == "os":
            normalized.append("macos")
            skip = True
        else:
            normalized.append(token)
    return normalized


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
    voice = PiperVoice(session(path, 2), config)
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
