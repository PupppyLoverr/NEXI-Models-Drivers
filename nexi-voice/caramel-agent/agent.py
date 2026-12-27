import os

for variable in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[variable] = "1"

import argparse
from collections import deque
from dataclasses import dataclass
import json
from math import gcd
from pathlib import Path
from queue import Empty, Full, Queue
import re
import zlib
from threading import Event, Thread
from time import perf_counter

import numpy as np
from num2words import num2words
from scipy.signal import resample_poly

from download_models import ROOT, VOICE


RATE = 16000
BLOCK = 512
TAIL = 8
PROMPT = (
    "You are Caramel, a warm and attentive voice companion. Reply in one or two short "
    "spoken sentences. For a request or question, start with a varied one-word "
    "acknowledgment such as Sure. or Got it.; for a greeting or emotional statement, "
    "respond directly. When asked what you can help with, say you can answer questions, "
    "explain ideas, and help with coding or writing. When asked why a program is slow, "
    "mention inefficient algorithms, high memory use, or slow disk access. When asked "
    "how you are, say you are doing well. Be honest, do not invent experiences, and ask "
    "one short clarifying question if a request is ambiguous. Never end with a generic "
    "offer such as What would you like to discuss next? When asked to remember something, "
    "only acknowledge it briefly. No markdown or lists."
)
ABBREVIATIONS = {"dr": "Doctor", "mr": "Mister", "mrs": "Missus", "ms": "Miz",
                 "prof": "Professor", "etc": "et cetera", "e.g": "for example", "i.e": "that is"}
ABBREVIATION = re.compile(r"\b(" + "|".join(map(re.escape, ABBREVIATIONS)) + r")\.", re.I)
BOUNDARY = re.compile(
    "".join(r"(?<!\b" + re.escape(word) + ")" for word in ABBREVIATIONS)
    + r'[.!?]+(?:["”]+)?(?=\s)', re.I)
FIRST_CLAUSE = re.compile(r'[,;:](?=\s)')
NUMBER = r"(?:\d{1,3}(?:,\d{3})+|\d+)"
SPOKEN_VALUE = re.compile(
    rf"(?<![\w.])(?:"
    rf"(?P<currency>[$£€])(?P<amount>{NUMBER})(?:\.(?P<cents>\d{{1,2}}))?(?!\d)"
    rf"|(?P<hour>[01]?\d|2[0-3]):(?P<minute>[0-5]\d)(?:\s*(?P<meridiem>[ap]\.?m\.?)(?!\w))?"
    rf"|(?P<ordinal>{NUMBER})(?:st|nd|rd|th)"
    rf"|(?P<number>[+-]?{NUMBER})(?:\.(?P<decimal>\d+))?(?P<percent>%)?"
    rf")(?!\w)", re.I)


def normalize_speech(text):
    def speak(value):
        return num2words(int(value.replace(",", "")))

    def replace(match):
        if symbol := match["currency"]:
            unit, fraction = {"$": ("dollar", "cent"), "£": ("pound", "penny"),
                              "€": ("euro", "cent")}[symbol]
            amount = int(match["amount"].replace(",", ""))
            cents = int((match["cents"] or "").ljust(2, "0"))
            result = []
            if amount or not cents:
                result.append(f"{num2words(amount)} {unit}{'' if amount == 1 else 's'}")
            if cents:
                plural = "pence" if symbol == "£" else fraction + "s"
                result.append(f"{num2words(cents)} {fraction if cents == 1 else plural}")
            return " and ".join(result)
        if match["hour"] is not None:
            minute = int(match["minute"])
            result = speak(match["hour"])
            if minute:
                result += (" oh " if minute < 10 else " ") + num2words(minute)
            if match["meridiem"]:
                result += " " + " ".join(match["meridiem"].lower().replace(".", ""))
            elif not minute:
                result += " o'clock"
            return result
        if match["ordinal"]:
            return num2words(int(match["ordinal"].replace(",", "")), to="ordinal")
        number = match["number"]
        sign = "minus " if number.startswith("-") else "plus " if number.startswith("+") else ""
        result = sign + speak(number.lstrip("+-"))
        if decimal := match["decimal"]:
            result += " point " + " ".join(map(speak, decimal))
        return result + (" percent" if match["percent"] else "")

    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", " ", text)
    text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"(?:https?://|www\.)[^\s<>]+", lambda m: m[0][len(m[0].rstrip(".,!?;:")):], text, flags=re.I)
    text = re.sub(r"(?m)^\s*(?:#{1,6}|[-+*]|>)\s+", "", text)
    text = re.sub(r"[*_~\x60]", "", text)
    text = re.sub(r"[\U0001F000-\U0001FAFF\u2600-\u27BF\u200d\ufe0f\u20e3]", "", text)
    text = ABBREVIATION.sub(lambda m: ABBREVIATIONS[m[1].lower()], text)
    text = " ".join(SPOKEN_VALUE.sub(replace, text).split())
    return re.sub(r"\s+([.,!?;:])", r"\1", text)


def resample(samples, rate):
    if rate == RATE:
        return samples
    divisor = gcd(RATE, rate)
    return resample_poly(samples, RATE // divisor, rate // divisor).astype(np.float32)


def blocks(samples):
    for offset in range(0, len(samples), BLOCK):
        part = samples[offset:offset + BLOCK]
        yield np.pad(part, (0, BLOCK - len(part))) if len(part) < BLOCK else part


def session(path, threads=1):
    import onnxruntime as ort

    options = ort.SessionOptions()
    options.intra_op_num_threads = threads
    options.inter_op_num_threads = 1
    options.add_session_config_entry("session.intra_op.allow_spinning", "0")
    return ort.InferenceSession(str(path), sess_options=options, providers=["CPUExecutionProvider"])


class Silero:
    def __init__(self, path):
        self.model = session(path)
        self.state = np.zeros((2, 1, 128), dtype=np.float32)
        self.context = np.zeros((1, 64), dtype=np.float32)
        self.rate = np.asarray(RATE, dtype=np.int64)

    def __call__(self, block):
        inputs = np.concatenate((self.context, block[None, :]), axis=1)
        prob, self.state = self.model.run(None, {"input": inputs, "state": self.state, "sr": self.rate})
        self.context = inputs[:, -64:]
        return prob.item()


class Endpoint:
    def __init__(self, vad):
        self.vad = vad
        self.preroll = deque(maxlen=10)
        self.utterance = []
        self.voiced = self.quiet = 0
        self.endpoint_s = 0

    def feed(self, frame, assistant_active=False):
        prob = self.vad(frame)
        rms = float(np.sqrt(np.mean(frame * frame)))
        if self.utterance:
            self.utterance.append(frame)
            self.quiet = 0 if prob >= 0.28 else self.quiet + 1
            if self.quiet >= TAIL or len(self.utterance) * BLOCK >= 18 * RATE:
                self.endpoint_s = self.quiet * BLOCK / RATE
                speech = np.concatenate(self.utterance)
                self.utterance = []
                self.voiced = self.quiet = 0
                return "end", speech
            return None, None
        self.preroll.append(frame)
        threshold, floor, minimum = (0.82, 0.018, 5) if assistant_active else (0.55, 0.006, 3)
        self.voiced = self.voiced + 1 if prob >= threshold and rms >= floor else 0
        if self.voiced >= minimum:
            self.utterance = list(self.preroll)
            self.preroll.clear()
            return "start", None
        return None, None


@dataclass
class Turn:
    cancelled: Event
    ended: float
    audio: np.ndarray | None = None
    text: str = ""
    endpoint_s: float = 0


class Conversation:
    def __init__(self, endpoint, submit):
        self.endpoint = endpoint
        self.submit = submit
        self.current = None

    def feed(self, frame):
        event, audio = self.endpoint.feed(frame, self.current is not None)
        if event == "start" and self.current is not None:
            self.current.cancelled.set()
            self.current = None
        elif event == "end":
            self.current = Turn(Event(), perf_counter(), audio=audio,
                                endpoint_s=self.endpoint.endpoint_s)
            self.submit(self.current)


def strip_thinking(stream):
    buffer = ""
    unchecked = True
    for text in stream:
        if not unchecked:
            yield text
            continue
        buffer += text
        stripped = buffer.lstrip()
        if stripped.startswith("<think>"):
            if "</think>" in stripped:
                rest = stripped.split("</think>", 1)[1].lstrip()
                unchecked = False
                if rest:
                    yield rest
            continue
        if "<think>".startswith(stripped):
            continue
        unchecked = False
        if buffer:
            yield buffer


def sentences(tokens, cancelled):
    pending = ""
    first = True
    for token in tokens:
        if cancelled.is_set():
            return
        pending += token
        while True:
            matches = [BOUNDARY.search(pending)]
            if first:
                matches.append(FIRST_CLAUSE.search(pending))
            match = min((m for m in matches if m), key=lambda m: m.end(), default=None)
            if match is None:
                break
            sentence = pending[:match.end()].strip()
            pending = pending[match.end():]
            if sentence:
                first = False
                yield sentence
        if len(pending) > 120 and " " in pending:
            cut = pending.rfind(" ", 0, 120)
            if cut > 0:
                yield pending[:cut].strip()
                pending = pending[cut:]
    if pending.strip() and not cancelled.is_set():
        yield pending.strip()


class Agent:
    def __init__(self, llm, voice, threads, stt_model="tiny.en"):
        from faster_whisper import WhisperModel
        from faster_whisper.tokenizer import Tokenizer
        from faster_whisper.transcribe import get_suppressed_tokens
        from llama_cpp import Llama, StoppingCriteriaList
        from piper_tts import PiperVoice
        from piper_tts.config import PiperConfig

        self.stt = WhisperModel(str(ROOT / stt_model), device="cpu", compute_type="int8",
                                cpu_threads=threads, num_workers=1)
        self.stt_tokenizer = Tokenizer(self.stt.hf_tokenizer, False)
        self.stt_suppress = get_suppressed_tokens(self.stt_tokenizer, [-1])
        self.llm = Llama(model_path=str(llm), n_ctx=512, n_batch=128,
                         n_threads=threads, n_threads_batch=threads, verbose=False,
                         n_gpu_layers=0)
        config = PiperConfig.from_dict(json.loads(voice.with_suffix(".onnx.json").read_text(encoding="utf-8")))
        self.voice = PiperVoice(session(voice, threads), config)
        self.history = []
        model_name = Path(llm).name.casefold()
        self.smollm = "smollm" in model_name
        self.no_think = "qwen3" in model_name and "instruct-2507" not in model_name
        self.stopping_criteria = StoppingCriteriaList
        self.system_tokens = self.llm.tokenize(
            f"<|im_start|>system\n{PROMPT}<|im_end|>\n".encode(), add_bos=False, special=True)
        self.llm.eval(self.system_tokens)

    def transcribe(self, samples):
        tokenizer = self.stt_tokenizer
        features = self.stt.feature_extractor(samples)
        frames = features.shape[-1]
        width = max(1200, ((frames + 201) // 2) * 2)
        features = np.pad(features, ((0, 0), (0, width - frames)))
        encoded = self.stt.encode(features)
        result, = self.stt.model.generate(encoded, [[*tokenizer.sot_sequence, tokenizer.no_timestamps]],
                                          beam_size=1, max_length=96, suppress_blank=True,
                                          suppress_tokens=self.stt_suppress, return_no_speech_prob=True)
        text = tokenizer.decode(result.sequences_ids[0]).strip()
        if (not text or result.no_speech_prob > 0.6 or len(result.sequences_ids[0]) >= 94
                or len(text.encode()) > 2.4 * len(zlib.compress(text.encode()))):
            items, _ = self.stt.transcribe(samples, language="en", beam_size=1, temperature=0.0,
                                           condition_on_previous_text=False, without_timestamps=True,
                                           vad_filter=False)
            return " ".join(item.text.strip() for item in items)
        return text

    def tokens(self, text, cancelled):
        current_text = "/no_think\n" + text if self.no_think else text
        system_text = "/no_think\n" + PROMPT if self.smollm else PROMPT

        def token_count(messages):
            total = 8
            for item in messages:
                total += 8 + len(self.llm.tokenize(item["content"].encode(), add_bos=False, special=True))
            return total

        def build_messages():
            return ([{"role": "system", "content": system_text}, *self.history,
                     {"role": "user", "content": current_text}])

        messages = build_messages()
        while token_count(messages) > 400 and self.history:
            self.history = self.history[2:]
            messages = build_messages()
        if token_count(messages) > 400:
            messages = [{"role": "system", "content": system_text},
                        {"role": "user", "content": current_text[-600:]}]
        stream = self.llm.create_chat_completion(messages, max_tokens=64, temperature=0, stream=True)
        try:
            text_stream = (chunk["choices"][0].get("delta", {}).get("content", "") for chunk in stream)
            if self.no_think or self.smollm:
                text_stream = strip_thinking(text_stream)
            for text in text_stream:
                if cancelled.is_set():
                    break
                yield text
        finally:
            stream.close()

    def synthesize(self, sentence):
        sentence = normalize_speech(sentence)
        if not sentence or not any(char.isalnum() for char in sentence):
            return
        for chunk in self.voice.synthesize(sentence):
            yield resample(chunk.audio_float_array, chunk.sample_rate)

    def respond(self, turn, play):
        start = perf_counter()
        if turn.cancelled.is_set():
            return None
        text = turn.text if turn.audio is None else self.transcribe(turn.audio)
        stt_end = perf_counter()
        if not text or turn.cancelled.is_set():
            return None
        spoken = []
        first_sentence = first_audio = None
        token_stream = self.tokens(text, turn.cancelled)
        try:
            for sentence in sentences(token_stream, turn.cancelled):
                if turn.cancelled.is_set():
                    break
                if first_sentence is None:
                    first_sentence = perf_counter()
                for samples in self.synthesize(sentence):
                    if turn.cancelled.is_set():
                        break
                    if first_audio is None:
                        first_audio = perf_counter()
                    play(turn, samples)
                if not turn.cancelled.is_set():
                    spoken.append(sentence)
        finally:
            token_stream.close()
        reply = " ".join(spoken)
        if reply and not turn.cancelled.is_set():
            self.history.extend(({"role": "user", "content": text}, {"role": "assistant", "content": reply}))
        if first_audio is None:
            return None
        return dict(text=text, reply=reply, cancelled=turn.cancelled.is_set(),
                    queue_s=start-turn.ended, stt_s=stt_end-start,
                    llm_s=first_sentence-stt_end, tts_s=first_audio-first_sentence,
                    endpoint_s=turn.endpoint_s,
                    first_audio_s=first_audio-turn.ended+turn.endpoint_s)


def file_turns(agent, endpoint, paths, text, out):
    import soundfile as sf

    out.mkdir(parents=True, exist_ok=True)
    turns = []
    def submit(turn):
        turns.append(turn)
        conversation.current = None

    conversation = Conversation(endpoint, submit)
    for path in paths:
        samples, rate = sf.read(path, dtype="float32", always_2d=True)
        for frame in blocks(resample(samples.mean(axis=1), rate)):
            conversation.feed(frame)
        for _ in range(TAIL + 4):
            conversation.feed(np.zeros(BLOCK, dtype=np.float32))
    if paths and not turns:
        raise ValueError("No speech found in the input WAV files")
    for line in text:
        turns.append(Turn(Event(), 0, text=line))
    for i, turn in enumerate(turns):
        wave = []
        turn.ended = perf_counter()
        result = agent.respond(turn, lambda _, samples: wave.append(samples))
        if result is None:
            print(json.dumps({"turn": i, "error": "No transcribed or generated audio"}), flush=True)
            continue
        sf.write(out / f"reply-{i}.wav", np.concatenate(wave), RATE)
        print(json.dumps({"turn": i, **result}), flush=True)


class Playback:
    def __init__(self):
        self.queue = Queue()
        self.pending = None

    def put(self, turn, audio):
        self.queue.put((turn, audio))

    def render(self, out):
        out.fill(0)
        position = 0
        while position < len(out):
            if self.pending is None:
                try:
                    self.pending = self.queue.get_nowait()
                except Empty:
                    break
            turn, samples = self.pending
            if turn.cancelled.is_set():
                self.pending = None
                continue
            count = min(len(out) - position, len(samples))
            out[position:position + count] = samples[:count]
            position += count
            self.pending = None if count == len(samples) else (turn, samples[count:])


def microphone(agent, endpoint):
    try:
        import sounddevice as sd
    except OSError as exc:
        raise SystemExit(f"Audio backend unavailable: {exc}. Install PortAudio on Linux.") from exc

    capture, requests, errors, done = Queue(64), Queue(), Queue(), Queue()
    playback = Playback()

    def callback(indata, outdata, frames, timing, status):
        try:
            capture.put_nowait(indata[:, 0].copy())
        except Full:
            pass
        playback.render(outdata[:, 0])

    def work():
        try:
            while (turn := requests.get()) is not None:
                result = agent.respond(turn, playback.put)
                if result:
                    print(json.dumps(result), flush=True)
                done.put(turn)
        except Exception as exc:
            errors.put(exc)

    worker = Thread(target=work, daemon=True)
    worker.start()
    dialogue = Conversation(endpoint, requests.put)
    print("Listening. Use headphones to avoid speaker echo. Ctrl+C to exit.", flush=True)
    try:
        with sd.Stream(samplerate=RATE, blocksize=BLOCK, channels=1,
                       dtype="float32", latency="low", callback=callback):
            while True:
                if not errors.empty():
                    raise errors.get()
                if playback.queue.empty() and playback.pending is None:
                    while not done.empty():
                        if done.get_nowait() is dialogue.current:
                            dialogue.current = None
                try:
                    dialogue.feed(capture.get(timeout=0.1))
                except Empty:
                    continue
    except KeyboardInterrupt:
        pass
    finally:
        if dialogue.current:
            dialogue.current.cancelled.set()
        requests.put(None)
        worker.join(timeout=2)


def resolve_voice(value):
    if value.is_file():
        return value
    name = str(value)
    filename = name if name.endswith(".onnx") else f"{name}.onnx"
    candidate = Path(__file__).resolve().parent / "voices" / filename
    return candidate if candidate.is_file() else value


def resolve_llm(value):
    if value.is_file():
        return value
    names = {
        "fast": "Qwen2.5-0.5B-Instruct-Q4_K_M.gguf",
        "balanced": "Qwen2.5-1.5B-Instruct-Q4_K_M.gguf",
        "quality": "Qwen3-1.7B-Q4_K_M.gguf",
        "qwen3": "Qwen3-1.7B-Q4_K_M.gguf",
        "0.5": "Qwen2.5-0.5B-Instruct-Q4_K_M.gguf",
        "1.5": "Qwen2.5-1.5B-Instruct-Q4_K_M.gguf",
        "1.7": "Qwen3-1.7B-Q4_K_M.gguf",
    }
    filename = names.get(str(value), str(value))
    candidate = ROOT / filename
    return candidate


def main():
    parser = argparse.ArgumentParser(description="Local CPU voice agent")
    parser.add_argument("--llm", type=Path, default=Path("quality"),
                        help="GGUF path, or quality/fast/1.5/0.5")
    parser.add_argument("--voice", type=Path, default=Path("caramel-female"),
                        help="Voice ONNX path, or caramel-female/caramel-male")
    parser.add_argument("--stt", choices=("tiny.en", "base.en"), default="tiny.en")
    parser.add_argument("--threads", type=int, choices=(1, 2, 3), default=3,
                        help="Inference threads; one additional thread is reserved for VAD")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--wav", type=Path, nargs="+", default=[])
    mode.add_argument("--text", nargs="+", default=[])
    parser.add_argument("--out", type=Path, default=Path("bench/replies"))
    args = parser.parse_args()
    args.llm = resolve_llm(args.llm)
    args.voice = resolve_voice(args.voice)
    required = (args.llm, args.voice, args.voice.with_suffix(".onnx.json"),
                ROOT / args.stt / "model.bin", ROOT / "silero_vad.onnx")
    if missing := [str(path) for path in required if not path.is_file()]:
        parser.error("Run download_models.py first; missing " + ", ".join(missing))
    agent = Agent(args.llm, args.voice, args.threads, args.stt)
    endpoint = Endpoint(Silero(ROOT / "silero_vad.onnx"))
    if args.wav or args.text:
        file_turns(agent, endpoint, args.wav, args.text, args.out)
    else:
        microphone(agent, endpoint)


if __name__ == "__main__":
    main()
