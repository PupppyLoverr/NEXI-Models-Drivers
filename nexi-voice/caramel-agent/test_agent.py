import os
from pathlib import Path
from threading import Event
import unittest
from unittest.mock import Mock

from agent import BLOCK, ROOT, Agent, Conversation, Endpoint, Playback, Silero, blocks, normalize_speech, resample, resolve_llm, resolve_voice, sentences, strip_thinking

REPO = Path(__file__).resolve().parent
import numpy as np
import soundfile as sf


class AgentTests(unittest.TestCase):
    def test_normalize_speech(self):
        self.assertEqual(normalize_speech(
            "## **Dr.** Reyes paid $1,204.05 on the 21st at 8:05 p.m., a 12.5% saving. "
            "See [details](https://example.com) 😊."),
            "Doctor Reyes paid one thousand, two hundred and four dollars and five cents on the "
            "twenty-first at eight oh five p m, a twelve point five percent saving. See details.")
        self.assertEqual(normalize_speech("£0.01, €2, -4 and 07:00."),
                         "one penny, two euros, minus four and seven o'clock.")
        self.assertEqual(normalize_speech("Check https://example.com/2."), "Check.")

    def test_abbreviation_does_not_split_tts_chunk(self):
        self.assertEqual(list(sentences(iter(["Ask Dr.", " Reyes. "]), Event())),
                         ["Ask Dr. Reyes."])

    def test_partial_spoken_values_do_not_split_tts_chunk(self):
        tokens = ["At 8:", "05, ", "pay $12.", "50. ", "Thanks."]
        self.assertEqual(list(sentences(iter(tokens), Event())),
                         ["At 8:05,", "pay $12.50.", "Thanks."])

    def test_normalizes_before_piper(self):
        agent = Agent.__new__(Agent)
        agent.voice = Mock()
        agent.voice.synthesize.return_value = []
        list(agent.synthesize("At **4:00**."))
        list(agent.synthesize("https://example.com"))
        agent.voice.synthesize.assert_called_once_with("At four o'clock.")

    def test_named_voice_and_llm_resolution(self):
        self.assertEqual(resolve_voice(Path("caramel-female")), REPO / "voices/caramel-female.onnx")
        self.assertEqual(resolve_voice(Path("caramel-male")), REPO / "voices/caramel-male.onnx")
        self.assertEqual(resolve_llm(Path("quality")), ROOT / "Qwen3-1.7B-Q4_K_M.gguf")
        self.assertEqual(resolve_llm(Path("balanced")), ROOT / "Qwen2.5-1.5B-Instruct-Q4_K_M.gguf")
        self.assertEqual(resolve_llm(Path("fast")), ROOT / "Qwen2.5-0.5B-Instruct-Q4_K_M.gguf")

    def test_strip_thinking(self):
        chunks = ["<thi", "nk>\n\n</think>\n\n", "Why did", " the chicken?"]
        self.assertEqual("".join(strip_thinking(iter(chunks))), "Why did the chicken?")
        self.assertEqual("".join(strip_thinking(iter(["Hello", " there"]))), "Hello there")

    def test_split_and_cancel(self):
        cancelled = Event()
        stream = sentences(iter(["Hello", ". ", "What now", "?"]), cancelled)
        self.assertEqual(next(stream), "Hello.")
        cancelled.set()
        self.assertEqual(list(stream), [])

    def test_first_clause_flush(self):
        cases = [
            (["Sure,", " I can help."], ["Sure,", "I can help."]),
            (["One two three four", " five six."],
             ["One two three four five six."]),
        ]
        for tokens, expected in cases:
            with self.subTest(tokens=tokens):
                self.assertEqual(list(sentences(iter(tokens), Event())), expected)

    def check_interrupt(self, frames, endpoint):
        playback = Playback()
        turns = []
        conversation = Conversation(endpoint, turns.append)
        quiet = np.zeros(BLOCK, dtype=np.float32)
        out = quiet.copy()
        for frame in (*frames, *([quiet] * 20)):
            conversation.feed(frame)
        self.assertEqual(len(turns), 1)
        first = turns[0]
        playback.put(first, np.ones(BLOCK * 100, dtype=np.float32))
        playback.put(first, np.ones(BLOCK * 10, dtype=np.float32))
        playback.render(out)
        self.assertTrue(out.all())
        muted = False
        for frame in (*frames, *([quiet] * 20)):
            conversation.feed(frame)
            playback.render(out)
            if first.cancelled.is_set():
                self.assertFalse(out.any())
                muted = True
        self.assertTrue(muted)
        self.assertEqual(len(turns), 2)
        self.assertFalse(turns[1].cancelled.is_set())
        playback.put(turns[1], np.ones(BLOCK, dtype=np.float32))
        playback.render(out)
        self.assertTrue(out.all())

    def test_interrupt(self):
        frames = [np.full(BLOCK, 0.1, dtype=np.float32)] * 20
        self.check_interrupt(frames, Endpoint(lambda frame: float(bool(frame.any()))))

    @unittest.skipUnless(os.getenv("BARGE_WAV"), "Set BARGE_WAV to a short speech WAV")
    def test_file_interrupt(self):
        audio, rate = sf.read(Path(os.environ["BARGE_WAV"]), dtype="float32", always_2d=True)
        frames = list(blocks(resample(audio.mean(axis=1), rate)))
        self.check_interrupt(frames, Endpoint(Silero(ROOT / "silero_vad.onnx")))


if __name__ == "__main__":
    unittest.main()
